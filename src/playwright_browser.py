"""In-repo Playwright Chromium driver — same ops surface as BrowserClient."""

from __future__ import annotations

import logging
import os
import uuid
from typing import Any

from .browser_client import BrowserError

log = logging.getLogger(__name__)


def _proxy_from_env() -> dict[str, str] | None:
    """Optional HTTP(S) proxy from env if the operator set one."""
    server = (os.getenv("PROXY_SERVER") or "").strip()
    host = (os.getenv("PROXY_HOST") or "").strip()
    port = (os.getenv("PROXY_PORT") or "").strip()
    user = (os.getenv("PROXY_USERNAME") or "").strip() or None
    password = (os.getenv("PROXY_PASSWORD") or "").strip() or None

    if not server and host and port:
        server = f"http://{host}:{port}"
    if not server:
        return None

    cfg: dict[str, str] = {"server": server}
    if user:
        cfg["username"] = user
    if password:
        cfg["password"] = password
    return cfg


class PlaywrightBrowser:
    """Chromium via Playwright (bundled with this project)."""

    def __init__(
        self,
        *,
        headless: bool | None = None,
        timeout_ms: int = 60_000,
    ) -> None:
        if headless is None:
            raw = (os.getenv("PLAYWRIGHT_HEADLESS") or "1").strip().lower()
            headless = raw not in {"0", "false", "no"}
        self.headless = headless
        self.timeout_ms = timeout_ms
        self._playwright: Any = None
        self._browser: Any = None
        self._context: Any = None
        self._pages: dict[str, Any] = {}

    def ensure_ready(self) -> None:
        try:
            from playwright.sync_api import sync_playwright
        except ImportError as exc:
            raise BrowserError(
                "Playwright is not installed. Run: "
                "pip install playwright && playwright install chromium"
            ) from exc

        if self._browser is not None:
            return

        try:
            self._playwright = sync_playwright().start()
            launch_kwargs: dict[str, Any] = {"headless": self.headless}
            proxy = _proxy_from_env()
            if proxy:
                launch_kwargs["proxy"] = proxy
                log.info("Playwright using proxy server=%s", proxy.get("server"))

            self._browser = self._playwright.chromium.launch(**launch_kwargs)
            self._context = self._browser.new_context(
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0.0.0 Safari/537.36"
                ),
                viewport={"width": 1280, "height": 900},
                locale="en-US",
            )
            self._context.set_default_timeout(self.timeout_ms)
            log.info("Playwright Chromium ready (headless=%s)", self.headless)
        except Exception as exc:  # noqa: BLE001
            self.close_session()
            msg = str(exc)
            if "Executable doesn't exist" in msg or "playwright install" in msg.lower():
                raise BrowserError(
                    "Chromium not installed for Playwright. Run: "
                    "playwright install chromium"
                ) from exc
            raise BrowserError(f"Failed to start Playwright: {exc}") from exc

    def create_tab(self, url: str, session_key: str = "collect") -> str:
        self.ensure_ready()
        assert self._context is not None
        page = self._context.new_page()
        tab_id = f"pw-{session_key}-{uuid.uuid4().hex[:8]}"
        self._pages[tab_id] = page
        nav = self.navigate(tab_id, url)
        log.info("Created tab %s -> %s status=%s", tab_id, url, nav.get("httpStatus"))
        return tab_id

    def _page(self, tab_id: str) -> Any:
        page = self._pages.get(tab_id)
        if page is None:
            raise BrowserError(f"Unknown tab_id: {tab_id}")
        return page

    def close_tab(self, tab_id: str) -> None:
        page = self._pages.pop(tab_id, None)
        if page is None:
            return
        try:
            page.close()
        except Exception as exc:  # noqa: BLE001
            log.warning("close_tab %s: %s", tab_id, exc)

    def close_session(self) -> None:
        for tab_id in list(self._pages):
            self.close_tab(tab_id)
        if self._context is not None:
            try:
                self._context.close()
            except Exception:  # noqa: BLE001
                pass
            self._context = None
        if self._browser is not None:
            try:
                self._browser.close()
            except Exception:  # noqa: BLE001
                pass
            self._browser = None
        if self._playwright is not None:
            try:
                self._playwright.stop()
            except Exception:  # noqa: BLE001
                pass
            self._playwright = None

    def navigate(self, tab_id: str, url: str) -> dict[str, Any]:
        page = self._page(tab_id)
        status: int | None = None
        try:
            response = page.goto(url, wait_until="domcontentloaded", timeout=self.timeout_ms)
            if response is not None:
                status = response.status
        except Exception as exc:  # noqa: BLE001
            raise BrowserError(f"navigate failed for {url}: {exc}") from exc
        return {
            "ok": True,
            "url": page.url,
            "httpStatus": status,
        }

    def wait(self, tab_id: str, timeout_ms: int = 3000) -> dict[str, Any]:
        page = self._page(tab_id)
        try:
            page.wait_for_timeout(max(0, int(timeout_ms)))
            try:
                page.wait_for_load_state("networkidle", timeout=min(timeout_ms, 5000))
            except Exception:  # noqa: BLE001
                pass
            return {"ok": True}
        except Exception as exc:  # noqa: BLE001
            log.debug("wait skipped: %s", exc)
            return {"ok": False, "skipped": True}

    def snapshot(self, tab_id: str) -> str:
        page = self._page(tab_id)
        try:
            title = page.title() or ""
            body = page.inner_text("body") or ""
            # Prefix title so parsers/challenge checks still see page context
            parts = []
            if title:
                parts.append(f"# {title}")
            parts.append(body)
            return "\n".join(parts)
        except Exception as exc:  # noqa: BLE001
            raise BrowserError(f"snapshot failed: {exc}") from exc

    def links(self, tab_id: str, limit: int = 500) -> list[dict[str, Any]]:
        page = self._page(tab_id)
        try:
            hrefs = page.eval_on_selector_all(
                "a[href]",
                "els => els.map(a => a.href).filter(Boolean)",
            )
        except Exception as exc:  # noqa: BLE001
            log.warning("links failed: %s", exc)
            return []
        out: list[dict[str, Any]] = []
        seen: set[str] = set()
        for href in hrefs or []:
            if not isinstance(href, str) or not href:
                continue
            key = href.lower()
            if key in seen:
                continue
            seen.add(key)
            out.append({"href": href, "url": href})
            if len(out) >= limit:
                break
        return out

    def evaluate(self, tab_id: str, expression: str) -> Any:
        page = self._page(tab_id)
        try:
            return page.evaluate(expression)
        except Exception as exc:  # noqa: BLE001
            raise BrowserError(f"evaluate failed: {exc}") from exc
