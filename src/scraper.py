"""NotaryCafe directory collection orchestration."""

from __future__ import annotations

import logging
import re
import time
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urlparse

from .browser_client import BrowserError
from .dedupe import LeadIndex
from .parser import (
    PROFILE_EXTRACT_JS,
    collect_profile_urls,
    is_valid_lead,
    merge_evaluate_result,
    normalize_lead,
    parse_profile_from_snapshot,
)

log = logging.getLogger(__name__)


@dataclass
class ScrapeConfig:
    base_url: str = "https://notarycafe.com"
    states: list[str] = field(default_factory=lambda: ["arizona"])
    delay_seconds: float = 2.5
    page_wait_seconds: float = 3.0
    max_profiles_per_run: int = 20
    require_phone: bool = True
    exclude_substrings: list[str] = field(
        default_factory=lambda: [
            "/find-a-notary",
            "/contact",
            "/about",
            "/login",
            "/signup",
            "/blog",
            "/terms",
            "/privacy",
            "/images",
            "/css",
            "/js",
        ]
    )


@dataclass
class ScrapeResult:
    new_leads: list[dict[str, Any]]
    skipped_duplicates: int
    skipped_invalid: int
    states_scraped: list[str]
    profile_urls_found: int
    errors: list[str]


def _looks_like_access_challenge(snapshot: str, nav: dict | None = None) -> bool:
    text = (snapshot or "").lower()
    if "performing security verification" in text or "just a moment" in text:
        return True
    if "verify you are human" in text:
        return True
    if isinstance(nav, dict) and nav.get("httpStatus") in {403, 503}:
        if "notarycafe" in text or "cloudflare" in text or "security verification" in text:
            return True
    return False


class NotaryCafeScraper:
    def __init__(self, client: Any, config: ScrapeConfig) -> None:
        self.client = client
        self.config = config

    def _sleep(self) -> None:
        time.sleep(max(0.0, self.config.delay_seconds))

    def _wait_page(self, tab_id: str) -> None:
        wait_ms = int(self.config.page_wait_seconds * 1000)
        try:
            self.client.wait(tab_id, timeout_ms=wait_ms)
        except Exception:  # noqa: BLE001
            time.sleep(self.config.page_wait_seconds)

    def discover_profile_urls(self, tab_id: str, state: str) -> list[str]:
        listing_url = f"{self.config.base_url.rstrip('/')}/find-a-notary/{state}"
        log.info("Listing: %s", listing_url)
        nav = self.client.navigate(tab_id, listing_url)
        self._wait_page(tab_id)
        self._sleep()

        snap = self.client.snapshot(tab_id)
        if _looks_like_access_challenge(snap, nav):
            raise BrowserError(
                "NotaryCafe returned an access challenge from this network. "
                "Run the collector on a machine/IP that can open notarycafe.com "
                "in a normal browser (usually a US-reachable VPS). "
                "Offline parser check: python scripts/smoke_local.py "
                "(see docs/LOCAL_TESTING.md)."
            )

        links = self.client.links(tab_id)
        urls = collect_profile_urls(
            links,
            base_url=self.config.base_url,
            exclude_substrings=self.config.exclude_substrings,
        )

        if not urls:
            candidates = re.findall(
                r"https?://(?:www\.)?notarycafe\.com/[A-Za-z0-9._%-]+",
                snap,
            )
            urls = collect_profile_urls(
                candidates,
                base_url=self.config.base_url,
                exclude_substrings=self.config.exclude_substrings,
            )

        log.info("State=%s profile candidates=%s", state, len(urls))
        return urls

    def scrape_profile(self, tab_id: str, profile_url: str) -> dict[str, Any]:
        log.info("Profile: %s", profile_url)
        self.client.navigate(tab_id, profile_url)
        self._wait_page(tab_id)

        snap = self.client.snapshot(tab_id)
        lead = parse_profile_from_snapshot(snap, profile_url)

        try:
            evaluated = self.client.evaluate(tab_id, PROFILE_EXTRACT_JS)
            if isinstance(evaluated, dict):
                lead = merge_evaluate_result(lead, evaluated)
        except BrowserError as exc:
            log.debug("evaluate skipped: %s", exc)
        except Exception as exc:  # noqa: BLE001
            log.warning("evaluate failed for %s: %s", profile_url, exc)

        slug = urlparse(profile_url).path.strip("/")
        lead["slug"] = slug
        lead.setdefault("source", "notarycafe")
        return normalize_lead(lead)

    def run(
        self,
        *,
        index: LeadIndex,
        already_seen_urls: set[str],
    ) -> ScrapeResult:
        self.client.ensure_ready()
        tab_id = self.client.create_tab(
            f"{self.config.base_url.rstrip('/')}/find-a-notary",
            session_key="notarycafe-collect",
        )

        new_leads: list[dict[str, Any]] = []
        skipped_dup = 0
        skipped_invalid = 0
        errors: list[str] = []
        all_found = 0
        states_done: list[str] = []

        try:
            pending_urls: list[tuple[str, str]] = []
            for state in self.config.states:
                try:
                    urls = self.discover_profile_urls(tab_id, state)
                    states_done.append(state)
                    all_found += len(urls)
                    for url in urls:
                        pending_urls.append((url, state))
                except Exception as exc:  # noqa: BLE001
                    msg = f"listing failed for {state}: {exc}"
                    log.error(msg)
                    errors.append(msg)

            fresh = [
                (u, s)
                for (u, s) in pending_urls
                if u.lower() not in already_seen_urls
            ]
            ordered = fresh + [
                (u, s)
                for (u, s) in pending_urls
                if u.lower() in already_seen_urls
            ]

            for profile_url, state in ordered:
                if len(new_leads) >= self.config.max_profiles_per_run:
                    log.info("Reached requested count=%s", self.config.max_profiles_per_run)
                    break

                if profile_url.lower() in already_seen_urls:
                    skipped_dup += 1
                    continue

                try:
                    lead = self.scrape_profile(tab_id, profile_url)
                    if not lead.get("state"):
                        lead["listing_state"] = state

                    if not is_valid_lead(
                        lead, require_phone=self.config.require_phone
                    ):
                        skipped_invalid += 1
                        log.info("Skip invalid (phone/name): %s", profile_url)
                        continue

                    if index.is_duplicate(lead):
                        skipped_dup += 1
                        already_seen_urls.add(profile_url.lower())
                        continue

                    index.add(lead)
                    already_seen_urls.add(profile_url.lower())
                    new_leads.append(lead)
                    log.info(
                        "NEW lead: %s | %s | %s | services=%s",
                        lead.get("contact_name"),
                        lead.get("phone"),
                        lead.get("email"),
                        lead.get("services"),
                    )
                except Exception as exc:  # noqa: BLE001
                    msg = f"profile failed {profile_url}: {exc}"
                    log.error(msg)
                    errors.append(msg)
                finally:
                    self._sleep()
        finally:
            try:
                self.client.close_tab(tab_id)
            except Exception:  # noqa: BLE001
                pass

        return ScrapeResult(
            new_leads=new_leads,
            skipped_duplicates=skipped_dup,
            skipped_invalid=skipped_invalid,
            states_scraped=states_done,
            profile_urls_found=all_found,
            errors=errors,
        )
