"""Hotfrog directory collection: search → profiles → leads."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from typing import Any

from .dedupe import LeadIndex
from .errors import BrowserError
from .hotfrog_browser import HotfrogBrowser
from .hotfrog_parser import (
    collect_company_urls,
    is_valid_lead,
    parse_profile,
    search_url,
)

log = logging.getLogger(__name__)


@dataclass
class HotfrogConfig:
    query: str = "car detailing"
    location: str = "Phoenix, AZ"
    max_leads: int = 10
    require_phone: bool = True
    delay_seconds: float = 1.5
    max_search_pages: int = 3


@dataclass
class HotfrogResult:
    new_leads: list[dict[str, Any]] = field(default_factory=list)
    skipped_duplicates: int = 0
    skipped_invalid: int = 0
    profile_urls_found: int = 0
    errors: list[str] = field(default_factory=list)


class HotfrogScraper:
    def __init__(self, browser: HotfrogBrowser, config: HotfrogConfig) -> None:
        self.browser = browser
        self.config = config

    def _sleep(self) -> None:
        time.sleep(max(0.0, self.config.delay_seconds))

    def discover_urls(self) -> list[str]:
        urls: list[str] = []
        seen: set[str] = set()
        # Hotfrog search: first page is enough for most small runs.
        # Extra pages often redirect to the same result set.
        page_url = search_url(self.config.query, self.config.location)
        html = self.browser.fetch_html(page_url, kind="search")
        batch = collect_company_urls(html)
        for u in batch:
            key = u.lower()
            if key in seen:
                continue
            seen.add(key)
            urls.append(u)
        log.info("Search: %s company urls", len(urls))
        return urls

    def scrape_profile(self, profile_url: str) -> dict[str, Any]:
        html = self.browser.fetch_html(profile_url, kind="profile")
        return parse_profile(html, profile_url)

    def run(self, *, index: LeadIndex) -> HotfrogResult:
        self.browser.ensure_ready()
        result = HotfrogResult()
        try:
            urls = self.discover_urls()
        except BrowserError as exc:
            result.errors.append(str(exc))
            return result

        result.profile_urls_found = len(urls)
        if not urls:
            result.errors.append(
                "No company URLs found on Hotfrog search. "
                "Try another query/location or increase HOTFROG_WAIT_SECONDS."
            )
            return result

        for profile_url in urls:
            if len(result.new_leads) >= self.config.max_leads:
                break
            try:
                lead = self.scrape_profile(profile_url)
                if not is_valid_lead(lead, require_phone=self.config.require_phone):
                    result.skipped_invalid += 1
                    log.info("Skip invalid: %s", profile_url)
                    continue
                if index.is_duplicate(lead):
                    result.skipped_duplicates += 1
                    continue
                index.add(lead)
                result.new_leads.append(lead)
                log.info(
                    "NEW: %s | %s | %s | %s",
                    lead.get("business_name"),
                    lead.get("phone"),
                    lead.get("city"),
                    lead.get("state"),
                )
            except Exception as exc:  # noqa: BLE001
                msg = f"profile failed {profile_url}: {exc}"
                log.error(msg)
                result.errors.append(msg)
            finally:
                self._sleep()
        return result
