"""Parsers for NotaryCafe listing + profile pages."""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import urljoin, urlparse

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(
    r"(?:\+?1[\s\-.]?)?(?:\(?\d{3}\)?[\s\-.]?)\d{3}[\s\-.]?\d{4}"
)
PROFILE_ID_RE = re.compile(r"\bId:\s*([A-Z0-9]{6,12})\b", re.I)
ZIP_CODES_RE = re.compile(r"Zip Codes:\s*([0-9,\s]+)", re.I)
NAME_FIELD_RE = re.compile(r"(?:^|\n)\s*Name:\s*([^\n]+)", re.I)
COMPANY_FIELD_RE = re.compile(r"Company Name:\s*([^\n]*)", re.I)
CITY_RE = re.compile(r"(?:^|\n)\s*City:\s*([^\n]+)", re.I)
STATE_RE = re.compile(r"(?:^|\n)\s*State:\s*([A-Z]{2})\b", re.I)
ZIP_RE = re.compile(r"(?:^|\n)\s*Zip:\s*(\d{5}(?:-\d{4})?)", re.I)
ADDRESS_RE = re.compile(r"Address 1:\s*([^\n]*)", re.I)
COMPLETION_RE = re.compile(
    r"Profile Completion[^0-9%]*(\d{1,3})\s*%|(\d{1,3})\s*%\s*(?:complete|completion)",
    re.I,
)
WEBSITE_RE = re.compile(
    r"(?:https?://)?(?:www\.)?[A-Za-z0-9\-]+\.(?:com|net|org|biz|io|co)(?:/[^\s)}\]]*)?",
    re.I,
)

CAPABILITY_FLAGS = (
    "CSA",
    "Attorney",
    "Fax",
    "Email",
    "Internet",
    "Laser Printer",
    "Abstractor",
    "Mobile Hotspot",
    "E-Sign",
    "24 Hour Service",
    "Fingerprinting",
    "Weddings",
    "Hospital Signing",
    "Jail Signings",
    "RON Capable",
    "EscrowTab (IPEN)",
)

SOCIAL_HOSTS = (
    "facebook.com",
    "fb.com",
    "instagram.com",
    "linkedin.com",
    "twitter.com",
    "x.com",
    "youtube.com",
    "tiktok.com",
    "yelp.com",
    "nextdoor.com",
)

# JS used via browser evaluate — prefers structured DOM when available
PROFILE_EXTRACT_JS = r"""
(() => {
  const text = document.body ? document.body.innerText : '';
  const pick = (re) => {
    const m = text.match(re);
    return m ? (m[1] || m[0]).trim() : null;
  };
  const emails = Array.from(text.matchAll(/[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}/g))
    .map(m => m[0])
    .filter(e => !/notarycafe\.com/i.test(e) && !/@email\.com$/i.test(e));
  const phones = Array.from(text.matchAll(/(?:\+?1[\s\-.]?)?(?:\(?\d{3}\)?[\s\-.]?)\d{3}[\s\-.]?\d{4}/g))
    .map(m => m[0].trim());
  const uniq = (arr) => [...new Set(arr)];
  const hrefs = Array.from(document.querySelectorAll('a[href]'))
    .map(a => a.href)
    .filter(Boolean);
  const completion = pick(/Profile Completion[^0-9%]*(\d{1,3})\s*%/i)
    || pick(/(\d{1,3})\s*%\s*(?:complete|completion)/i);
  return {
    title: document.title || null,
    heading: (document.querySelector('h1') || {}).innerText || null,
    profile_id: pick(/\bId:\s*([A-Z0-9]{6,12})\b/i),
    name: pick(/(?:^|\n)\s*Name:\s*(.+)/i) || ((document.querySelector('h1') || {}).innerText || null),
    company: pick(/Company Name:\s*(.+)/i),
    city: pick(/(?:^|\n)\s*City:\s*(.+)/i),
    state: pick(/(?:^|\n)\s*State:\s*([A-Z]{2})\b/i),
    zip: pick(/(?:^|\n)\s*Zip:\s*(\d{5}(?:-\d{4})?)/i),
    address: pick(/Address 1:\s*(.+)/i),
    zip_codes: pick(/Zip Codes:\s*([0-9,\s]+)/i),
    profile_completion_percent: completion ? Number(completion) : null,
    emails: uniq(emails),
    phones: uniq(phones),
    hrefs: uniq(hrefs).slice(0, 80),
    page_url: location.href,
    raw_text_preview: text.slice(0, 6000),
  };
})()
"""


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
    if email in {"[email protected]", "email@protected"}:
        return None
    if "notarycafe.com" in email:
        return None
    if not EMAIL_RE.fullmatch(email):
        return None
    return email


def is_profile_url(url: str, exclude_substrings: list[str]) -> bool:
    try:
        parsed = urlparse(url)
    except Exception:  # noqa: BLE001
        return False
    host = (parsed.netloc or "").lower().replace("www.", "")
    if host != "notarycafe.com":
        return False
    path = (parsed.path or "").strip("/")
    if not path or "/" in path:
        return False
    if not re.fullmatch(r"[A-Za-z0-9._%-]+", path):
        return False
    lower = url.lower()
    return not any(x.lower() in lower for x in exclude_substrings)


def collect_profile_urls(
    links: list[dict[str, Any] | str],
    base_url: str,
    exclude_substrings: list[str],
) -> list[str]:
    found: list[str] = []
    seen: set[str] = set()
    for item in links:
        if isinstance(item, str):
            href = item
        elif isinstance(item, dict):
            href = item.get("href") or item.get("url") or item.get("link") or ""
        else:
            continue
        if not href:
            continue
        absolute = urljoin(base_url, href)
        absolute = absolute.split("#")[0].rstrip("/")
        if not is_profile_url(absolute, exclude_substrings):
            continue
        key = absolute.lower()
        if key in seen:
            continue
        seen.add(key)
        found.append(absolute)
    return found


def _extract_completion(text: str) -> int | None:
    m = COMPLETION_RE.search(text or "")
    if not m:
        return None
    raw = m.group(1) or m.group(2)
    try:
        value = int(raw)
    except ValueError:
        return None
    if 0 <= value <= 100:
        return value
    return None


def _extract_capabilities(text: str) -> list[str]:
    found: list[str] = []
    lower = text.lower()
    for flag in CAPABILITY_FLAGS:
        if flag.lower() in lower:
            found.append(flag)
    return found


def _split_links(hrefs: list[str], text: str) -> tuple[str | None, list[str], list[str]]:
    website = None
    social: list[str] = []
    professional: list[str] = []
    candidates: list[str] = list(hrefs or [])
    # Prefer explicit http(s) URLs in text; avoid bare domains that often come from emails
    for m in re.finditer(r"https?://[^\s)\]>\"']+", text or "", flags=re.I):
        candidates.append(m.group(0).rstrip(".,;"))
    for w in WEBSITE_RE.findall(text or ""):
        if "@" in (text or "") and re.search(
            rf"[A-Za-z0-9._%+\-]+@{re.escape(w.lstrip('https://').lstrip('http://').lstrip('www.').split('/')[0])}",
            text or "",
            flags=re.I,
        ):
            continue
        url = w if w.startswith("http") else f"https://{w}"
        candidates.append(url)

    seen: set[str] = set()
    for raw in candidates:
        url = raw.strip()
        if not url or "notarycafe.com" in url.lower():
            continue
        if url.lower().startswith("mailto:"):
            continue
        key = url.lower().rstrip("/")
        if key in seen:
            continue
        seen.add(key)
        host = urlparse(url if "://" in url else f"https://{url}").netloc.lower().replace(
            "www.", ""
        )
        if not host:
            continue
        if any(h in host for h in SOCIAL_HOSTS):
            social.append(url if "://" in url else f"https://{url}")
        elif website is None:
            website = url if "://" in url else f"https://{url}"
            professional.append(website)
        else:
            professional.append(url if "://" in url else f"https://{url}")
    return website, social, professional


def parse_profile_from_snapshot(snapshot: str, profile_url: str) -> dict[str, Any]:
    text = snapshot or ""
    emails = [normalize_email(e) for e in EMAIL_RE.findall(text)]
    emails = [e for e in emails if e]
    phones = [normalize_phone(p) for p in PHONE_RE.findall(text)]
    phones = [p for p in phones if p]

    name_m = NAME_FIELD_RE.search(text)
    company_m = COMPANY_FIELD_RE.search(text)
    city_m = CITY_RE.search(text)
    state_m = STATE_RE.search(text)
    zip_m = ZIP_RE.search(text)
    addr_m = ADDRESS_RE.search(text)
    pid_m = PROFILE_ID_RE.search(text)
    zips_m = ZIP_CODES_RE.search(text)

    name = name_m.group(1).strip() if name_m else None
    if not name:
        heading = re.search(r"(?:^|\n)#\s*([^\n]+)", text)
        if heading:
            name = heading.group(1).strip()

    company = company_m.group(1).strip() if company_m else None
    if company and re.match(r"^(City|State|Zip|Address)\b", company, re.I):
        company = None

    capabilities = _extract_capabilities(text)
    website, social, professional = _split_links([], text)

    draft = {
        "source": "notarycafe",
        "profile_url": profile_url,
        "profile_id": pid_m.group(1) if pid_m else None,
        "contact_name": name,
        "business_name": company or None,
        "email": emails[0] if emails else None,
        "emails": emails,
        "phone": phones[0] if phones else None,
        "phones": phones,
        "address": addr_m.group(1).strip() if addr_m else None,
        "city": city_m.group(1).strip() if city_m else None,
        "state": state_m.group(1).upper() if state_m else None,
        "zip": zip_m.group(1) if zip_m else None,
        "service_zip_codes": (
            [z.strip() for z in zips_m.group(1).split(",") if z.strip()]
            if zips_m
            else []
        ),
        "profile_completion_percent": _extract_completion(text),
        "services": capabilities,
        "capabilities": capabilities,
        "website": website,
        "social_links": social,
        "professional_links": professional,
        "raw_snippet": text[:2000],
    }
    return draft


def merge_evaluate_result(base: dict[str, Any], evaluated: dict[str, Any] | None) -> dict[str, Any]:
    if not evaluated:
        return base
    out = dict(base)
    if evaluated.get("profile_id"):
        out["profile_id"] = evaluated["profile_id"]
    name = evaluated.get("name") or evaluated.get("heading")
    if name:
        out["contact_name"] = name
    if evaluated.get("company"):
        out["business_name"] = evaluated["company"]
    if evaluated.get("city"):
        out["city"] = evaluated["city"]
    if evaluated.get("state"):
        out["state"] = str(evaluated["state"]).upper()
    if evaluated.get("zip"):
        out["zip"] = evaluated["zip"]
    if evaluated.get("address"):
        out["address"] = evaluated["address"]
    if evaluated.get("profile_completion_percent") is not None:
        try:
            out["profile_completion_percent"] = int(
                evaluated["profile_completion_percent"]
            )
        except (TypeError, ValueError):
            pass

    emails = [normalize_email(e) for e in (evaluated.get("emails") or [])]
    emails = [e for e in emails if e]
    phones = [normalize_phone(p) for p in (evaluated.get("phones") or [])]
    phones = [p for p in phones if p]
    if emails:
        out["emails"] = emails
        out["email"] = emails[0]
    if phones:
        out["phones"] = phones
        out["phone"] = phones[0]

    hrefs = evaluated.get("hrefs") or []
    preview = evaluated.get("raw_text_preview") or out.get("raw_snippet") or ""
    if preview:
        out["raw_snippet"] = str(preview)[:2000]
        caps = _extract_capabilities(str(preview))
        if caps:
            out["services"] = caps
            out["capabilities"] = caps
    website, social, professional = _split_links(
        [str(h) for h in hrefs],
        str(preview),
    )
    if website:
        out["website"] = website
    if social:
        out["social_links"] = social
    if professional:
        out["professional_links"] = professional
    return out


def normalize_lead(raw: dict[str, Any]) -> dict[str, Any]:
    """Final Hermes-facing lead shape (site-native fields only)."""
    contact = raw.get("contact_name") or raw.get("name")
    business = raw.get("business_name") or raw.get("company")
    phone = normalize_phone(raw.get("phone")) or (
        normalize_phone((raw.get("phones") or [None])[0])
        if raw.get("phones")
        else None
    )
    email = normalize_email(raw.get("email"))
    # Site capability flags only (e.g. RON Capable, CSA, Mobile Hotspot).
    # Do NOT invent product categories until verified against live pulls.
    services = list(raw.get("services") or raw.get("capabilities") or [])

    return {
        "source": "notarycafe",
        "profile_url": raw.get("profile_url"),
        "profile_id": raw.get("profile_id"),
        "slug": raw.get("slug"),
        "contact_name": contact,
        "business_name": business,
        "city": raw.get("city"),
        "state": raw.get("state"),
        "zip": raw.get("zip"),
        "phone": phone,
        "email": email,
        "profile_completion_percent": raw.get("profile_completion_percent"),
        "services": services,
        "website": raw.get("website"),
        "social_links": list(raw.get("social_links") or []),
        "professional_links": list(raw.get("professional_links") or []),
        "service_zip_codes": list(raw.get("service_zip_codes") or []),
        "listing_state": raw.get("listing_state"),
        "bio_snippet": (raw.get("raw_snippet") or "")[:500] or None,
    }


def is_valid_lead(lead: dict[str, Any], *, require_phone: bool = True) -> bool:
    if require_phone and not lead.get("phone"):
        return False
    if not (lead.get("contact_name") or lead.get("business_name")):
        return False
    return True
