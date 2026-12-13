"""Optional remote HTTP browser client. Default path uses Playwright in this repo."""

from __future__ import annotations

import logging
from typing import Any

import requests
from tenacity import retry, stop_after_attempt, wait_exponential

log = logging.getLogger(__name__)


class BrowserError(RuntimeError):
    pass


class BrowserClient:
    """Talks to a local browser service that exposes tab / navigate / snapshot APIs."""

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:9377",
        user_id: str = "notarycafe-bot",
        api_key: str | None = None,
        timeout: int = 120,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.user_id = user_id
        self.timeout = timeout
        self.session = requests.Session()
        if api_key:
            self.session.headers["Authorization"] = f"Bearer {api_key}"

    def health(self) -> dict[str, Any]:
        r = self.session.get(f"{self.base_url}/health", timeout=10)
        r.raise_for_status()
        return r.json() if r.content else {"ok": True}

    def ensure_ready(self) -> None:
        try:
            self.health()
        except Exception as exc:  # noqa: BLE001
            raise BrowserError(
                f"Browser service not reachable at {self.base_url}. "
                "Start the local browser service configured for this project, then retry."
            ) from exc

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
    def create_tab(self, url: str, session_key: str = "collect") -> str:
        r = self.session.post(
            f"{self.base_url}/tabs",
            json={"userId": self.user_id, "sessionKey": session_key, "url": url},
            timeout=self.timeout,
        )
        r.raise_for_status()
        data = r.json()
        tab_id = data.get("tabId") or data.get("id")
        if not tab_id:
            raise BrowserError(f"create_tab missing tabId: {data}")
        log.info("Created tab %s -> %s", tab_id, url)
        return str(tab_id)

    def close_tab(self, tab_id: str) -> None:
        r = self.session.delete(
            f"{self.base_url}/tabs/{tab_id}",
            params={"userId": self.user_id},
            timeout=30,
        )
        if r.status_code >= 400 and r.status_code != 404:
            log.warning("close_tab %s status=%s", tab_id, r.status_code)

    def close_session(self) -> None:
        self.session.delete(
            f"{self.base_url}/sessions/{self.user_id}",
            timeout=30,
        )

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
    def navigate(self, tab_id: str, url: str) -> dict[str, Any]:
        r = self.session.post(
            f"{self.base_url}/tabs/{tab_id}/navigate",
            json={"userId": self.user_id, "url": url},
            timeout=self.timeout,
        )
        r.raise_for_status()
        return r.json()

    def wait(self, tab_id: str, timeout_ms: int = 3000) -> dict[str, Any]:
        r = self.session.post(
            f"{self.base_url}/tabs/{tab_id}/wait",
            json={"userId": self.user_id, "timeout": timeout_ms},
            timeout=self.timeout,
        )
        if r.status_code == 404:
            return {"ok": False, "skipped": True}
        r.raise_for_status()
        return r.json()

    def snapshot(self, tab_id: str) -> str:
        r = self.session.get(
            f"{self.base_url}/tabs/{tab_id}/snapshot",
            params={"userId": self.user_id},
            timeout=self.timeout,
        )
        r.raise_for_status()
        data = r.json()
        return str(data.get("snapshot") or data.get("ax") or "")

    def links(self, tab_id: str, limit: int = 500) -> list[dict[str, Any]]:
        r = self.session.get(
            f"{self.base_url}/tabs/{tab_id}/links",
            params={"userId": self.user_id, "limit": limit},
            timeout=self.timeout,
        )
        r.raise_for_status()
        data = r.json()
        raw = data.get("links") or data.get("data") or []
        if not isinstance(raw, list):
            return []
        return raw

    def evaluate(self, tab_id: str, expression: str) -> Any:
        r = self.session.post(
            f"{self.base_url}/tabs/{tab_id}/evaluate",
            json={"userId": self.user_id, "expression": expression},
            timeout=self.timeout,
        )
        if r.status_code == 404:
            raise BrowserError("evaluate endpoint not available on this browser service")
        r.raise_for_status()
        data = r.json()
        return data.get("result", data.get("data", data))

    def extract(self, tab_id: str, schema: dict[str, Any]) -> dict[str, Any]:
        r = self.session.post(
            f"{self.base_url}/tabs/{tab_id}/extract",
            json={"userId": self.user_id, "schema": schema},
            timeout=self.timeout,
        )
        if r.status_code == 404:
            raise BrowserError("extract endpoint not available on this browser service")
        r.raise_for_status()
        data = r.json()
        return data.get("data") or data
