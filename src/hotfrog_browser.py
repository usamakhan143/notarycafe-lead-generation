"""Hotfrog page loader via Scrapling browser session (real Chrome)."""

from __future__ import annotations

import logging
import os
import re
from typing import Any

from .errors import BrowserError

log = logging.getLogger(__name__)


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None or str(raw).strip() == "":
        return default
    return str(raw).strip().lower() in {"1", "true", "yes", "on"}


def _wait_for_content(page: Any, *, kind: str, max_seconds: int = 45) -> None:
    """Wait through Hotfrog page check, then for useful DOM."""
    for i in range(max(1, max_seconds)):
        try:
            body = page.inner_text("body") or ""
        except Exception:
            body = ""
        try:
            company_n = page.locator('a[href*="/company/"]').count()
        except Exception:
            company_n = 0

        if kind == "search" and company_n > 0:
            log.info("Search listings ready after %ss (links=%s)", i, company_n)
            return
        if kind == "profile":
            if re.search(r"\+1\d{10}", body) or re.search(
                r"\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}", body
            ):
                log.info("Profile contact ready after %ss", i)
                return
            if "Business profile" in body or "Category" in body:
                if i >= 10:
                    return

        if i % 5 == 0 and (
            "Verifying" in body or "Checking you" in body or "ALTCHA" in body
        ):
            log.info("Waiting for page check... (%ss)", i)
        page.wait_for_timeout(1000)

    log.warning("Timed out waiting for %s content after %ss", kind, max_seconds)


class HotfrogBrowser:
    """Persistent Scrapling StealthySession for search + profile pages."""

    def __init__(self) -> None:
        self.headless = _env_bool("HOTFROG_HEADLESS", False)
        self.real_chrome = _env_bool("HOTFROG_REAL_CHROME", True)
        self.wait_seconds = int(os.getenv("HOTFROG_WAIT_SECONDS") or "45")
        self.timeout_ms = int(os.getenv("HOTFROG_TIMEOUT_MS") or "120000")
        self._session: Any = None
        self._raw: Any = None

    def ensure_ready(self) -> None:
        if self._session is not None:
            return
        try:
            from scrapling.fetchers import StealthySession
        except ImportError as exc:
            raise BrowserError(
                "Scrapling is not installed. Run: pip install 'scrapling[fetchers]'"
            ) from exc

        try:
            self._raw = StealthySession(
                headless=self.headless,
                real_chrome=self.real_chrome,
                network_idle=True,
                load_dom=True,
                timeout=self.timeout_ms,
            )
            self._session = self._raw.__enter__()
            log.info(
                "Hotfrog browser ready (headless=%s real_chrome=%s)",
                self.headless,
                self.real_chrome,
            )
        except Exception as exc:  # noqa: BLE001
            self._session = None
            self._raw = None
            raise BrowserError(f"Failed to start Scrapling browser: {exc}") from exc

    def fetch_html(self, url: str, *, kind: str) -> str:
        self.ensure_ready()
        assert self._session is not None

        def action(page: Any) -> None:
            _wait_for_content(page, kind=kind, max_seconds=self.wait_seconds)

        try:
            response = self._session.fetch(url, page_action=action, wait=500)
        except Exception as exc:  # noqa: BLE001
            raise BrowserError(f"Fetch failed for {url}: {exc}") from exc

        status = getattr(response, "status", None)
        html = getattr(response, "html_content", None) or ""
        if not html:
            raise BrowserError(f"Empty HTML for {url} (status={status})")
        lower = html.lower()
        if status == 403 and (
            "altcha" in lower or "verifying" in lower or "checking you" in lower
        ):
            raise BrowserError(
                f"Hotfrog still showing a human-check page for {url}. "
                "Retry with HOTFROG_HEADLESS=0 and HOTFROG_REAL_CHROME=1, "
                "or increase HOTFROG_WAIT_SECONDS."
            )
        log.info("Fetched %s status=%s bytes=%s", url, status, len(html))
        return html

    def close(self) -> None:
        if self._raw is None:
            self._session = None
            return
        try:
            self._raw.__exit__(None, None, None)
        except Exception as exc:  # noqa: BLE001
            log.warning("Session close: %s", exc)
        self._raw = None
        self._session = None
