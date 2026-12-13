"""Lead deduplication helpers."""

from __future__ import annotations

from typing import Any


def _norm(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip().lower()
    return text or None


def lead_keys(lead: dict[str, Any]) -> set[str]:
    keys: set[str] = set()
    for field in ("profile_id", "email", "phone", "profile_url"):
        val = _norm(lead.get(field))
        if val:
            keys.add(f"{field}:{val}")
    for email in lead.get("emails") or []:
        val = _norm(email)
        if val:
            keys.add(f"email:{val}")
    for phone in lead.get("phones") or []:
        val = _norm(phone)
        if val:
            keys.add(f"phone:{val}")
    # Name+phone soft key helps when profile_url changes
    name = _norm(
        lead.get("contact_name")
        or lead.get("business_name")
        or lead.get("name")
    )
    phone = _norm(lead.get("phone"))
    if name and phone:
        keys.add(f"name_phone:{name}|{phone}")
    return keys


class LeadIndex:
    """In-memory index of already-seen lead identity keys."""

    def __init__(self, existing_leads: list[dict[str, Any]] | None = None) -> None:
        self._keys: set[str] = set()
        for lead in existing_leads or []:
            self._keys |= lead_keys(lead)

    def is_duplicate(self, lead: dict[str, Any]) -> bool:
        return bool(self._keys & lead_keys(lead))

    def add(self, lead: dict[str, Any]) -> None:
        self._keys |= lead_keys(lead)

    def seen_profile_urls(self) -> set[str]:
        urls: set[str] = set()
        for key in self._keys:
            if key.startswith("profile_url:"):
                urls.add(key.split(":", 1)[1])
        return urls
