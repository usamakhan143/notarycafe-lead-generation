"""Parse Hotfrog search + company profile pages."""

from __future__ import annotations

import html as html_lib
import re
from typing import Any
from urllib.parse import urljoin, urlparse, quote

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(
    r"(?:\+?1[\s\-.]?)?(?:\(?\d{3}\)?[\s\-.]?)\d{3}[\s\-.]?\d{4}"
)
WEBSITE_RE = re.compile(
    r"https?://(?:www\.)?([A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)+)(?:/[^\s\"'<>]*)?",
    re.I,
)
_BLOCKED_WEB_HOSTS = (
    "hotfrog.com",
    "localboard.io",
    "facebook.com",
    "linkedin.com",
    "twitter.com",
    "x.com",
    "instagram.com",
    "youtube.com",
    "google.com",
    "schema.org",
)


def search_url(query: str, location: str) -> str:
    q = quote(query.strip())
    loc = quote(location.strip())
    return f"https://www.hotfrog.com/search?what={q}&where={loc}"


def normalize_phone(raw: str | None) -> str | None:
    if not raw:
        return None
    digits = re.sub(r"\D", "", raw)
    if len(digits) == 11 and digits.startswith("1"):
        digits = digits[1:]
    if len(digits) != 10:
        return None
    return f"{digits[0:3]}-{digits[3:6]}-{digits[6:10]}"


def normalize_email(raw: str | None) -> str | None:
    if not raw:
        return None
    email = raw.strip().lower()
    if "hotfrog.com" in email or "localboard" in email or "sentry" in email:
        return None
    if email.endswith("@email.com"):
        return None
    return email


def absolute_company_url(href: str) -> str | None:
    if not href:
        return None
    if href.startswith("//"):
        href = "https:" + href
    if href.startswith("/"):
        href = urljoin("https://www.hotfrog.com", href)
    if "/company/" not in href:
        return None
    if "linkedin.com" in href or "facebook.com" in href:
        return None
    parsed = urlparse(href)
    if "hotfrog.com" not in parsed.netloc:
        return None
    return href.split("?")[0].rstrip("/")


def collect_company_urls(html: str) -> list[str]:
    hrefs = re.findall(r'href=["\']([^"\']+)["\']', html or "")
    found: list[str] = []
    seen: set[str] = set()
    for href in hrefs:
        abs_url = absolute_company_url(href)
        if not abs_url:
            continue
        key = abs_url.lower()
        if key in seen:
            continue
        seen.add(key)
        found.append(abs_url)
    return found


def _best_phone(candidates: list[str]) -> str | None:
    scored: list[tuple[int, str]] = []
    for raw in candidates:
        norm = normalize_phone(raw)
        if not norm:
            continue
        score = 0
        if raw.strip().startswith("+1"):
            score += 2
        scored.append((score, norm))
    if not scored:
        return None
    scored.sort(key=lambda x: (-x[0], x[1]))
    # unique preserve order by score
    seen: set[str] = set()
    ordered: list[str] = []
    for _, phone in scored:
        if phone not in seen:
            seen.add(phone)
            ordered.append(phone)
    return ordered[0] if ordered else None


def parse_profile(html: str, profile_url: str) -> dict[str, Any]:
    text = re.sub(r"<script[\s\S]*?</script>", " ", html or "", flags=re.I)
    text = re.sub(r"<style[\s\S]*?</style>", " ", text, flags=re.I)
    visible = re.sub(r"<[^>]+>", "\n", text)
    visible = re.sub(r"[ \t]+", " ", visible)
    visible = re.sub(r"\n+", "\n", visible)

    title_m = re.search(r"<title>\s*([^<\-]+)", html or "", re.I)
    h1_m = re.search(r"<h1[^>]*>\s*([^<]+)", html or "", re.I)
    name = None
    if h1_m:
        name = h1_m.group(1).strip()
    elif title_m:
        name = title_m.group(1).strip()
    if name:
        name = html_lib.unescape(name)
        name = re.sub(r"\s*-\s*Hotfrog.*$", "", name, flags=re.I).strip()

    phones_raw = PHONE_RE.findall(visible) + PHONE_RE.findall(html or "")
    phone = _best_phone(phones_raw)

    emails = []
    for e in EMAIL_RE.findall(visible) + EMAIL_RE.findall(html or ""):
        ne = normalize_email(e)
        if ne and ne not in emails:
            emails.append(ne)

    websites = []
    for m in WEBSITE_RE.finditer(html or ""):
        w = m.group(0).rstrip(").,;\"'")
        host = (m.group(1) or "").lower()
        if any(bad == host or host.endswith("." + bad) for bad in _BLOCKED_WEB_HOSTS):
            continue
        if w not in websites:
            websites.append(w)

    city = state = zip_code = None
    addr_m = re.search(
        r"([A-Za-z0-9 .#'\-]+),\s*(\d{5})\s+([A-Za-z .]+),\s*([A-Z]{2})\b",
        visible,
    )
    if addr_m:
        address = addr_m.group(1).strip()
        zip_code = addr_m.group(2)
        city = addr_m.group(3).strip()
        state = addr_m.group(4)
    else:
        address = None
        loc_m = re.search(r"\b([A-Za-z .]+),\s*([A-Z]{2})\b", visible)
        if loc_m:
            city = loc_m.group(1).strip()
            state = loc_m.group(2)

    category = None
    cat_m = re.search(r"Category:\s*([^\n<]+)", visible, re.I)
    if cat_m:
        category = cat_m.group(1).strip()

    return {
        "source": "hotfrog",
        "business_name": name,
        "category": category,
        "phone": phone,
        "email": emails[0] if emails else None,
        "website": websites[0] if websites else None,
        "address": address,
        "city": city,
        "state": state,
        "zip": zip_code,
        "profile_url": profile_url,
    }


def is_valid_lead(lead: dict[str, Any], *, require_phone: bool = True) -> bool:
    if not (lead.get("business_name") or "").strip():
        return False
    if require_phone and not lead.get("phone"):
        return False
    return True
