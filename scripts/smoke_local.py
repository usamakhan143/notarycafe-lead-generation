"""
Offline local smoke test — no live NotaryCafe / no US IP needed.

Validates: link discovery, profile parse, phone-required rule, dedupe, JSON write.
Run from repo root:

  .venv/bin/python scripts/smoke_local.py
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.dedupe import LeadIndex  # noqa: E402
from src.parser import (  # noqa: E402
    collect_profile_urls,
    is_valid_lead,
    normalize_lead,
    parse_profile_from_snapshot,
)
from src.storage import save_latest_run  # noqa: E402

FIX = ROOT / "fixtures"


def main() -> int:
    links = json.loads((FIX / "listing_links.json").read_text(encoding="utf-8"))
    urls = collect_profile_urls(
        links,
        base_url="https://notarycafe.com",
        exclude_substrings=["/find-a-notary", "/about"],
    )
    assert "https://notarycafe.com/Amber.Bacon" in urls
    assert "https://notarycafe.com/Esther.Aar" in urls
    assert "https://notarycafe.com/Israel.Acuna" in urls
    assert all("/find-a-notary" not in u for u in urls)
    print(f"OK links: {len(urls)} profile urls")

    leads = []
    for name, url in [
        ("profile_amber_bacon.txt", "https://notarycafe.com/Amber.Bacon"),
        ("profile_empty_company.txt", "https://notarycafe.com/Esther.Aar"),
    ]:
        text = (FIX / name).read_text(encoding="utf-8")
        lead = normalize_lead(parse_profile_from_snapshot(text, url))
        assert is_valid_lead(lead, require_phone=True), lead
        assert lead["business_name"] != "City: Eloy"
        leads.append(lead)
        print(
            f"OK parse: {lead['contact_name']} | {lead['phone']} | "
            f"company={lead['business_name']!r} | services={lead['services'][:3]}"
        )

    index = LeadIndex(leads)
    dup = normalize_lead(
        parse_profile_from_snapshot(
            (FIX / "profile_amber_bacon.txt").read_text(encoding="utf-8"),
            "https://notarycafe.com/Amber.Bacon",
        )
    )
    assert index.is_duplicate(dup)
    print("OK dedupe: duplicate phone/url detected")

    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "latest_run.json"
        save_latest_run(
            out,
            new_leads=leads,
            requested_count=2,
            categories=[],
            states=["arizona"],
        )
        doc = json.loads(out.read_text(encoding="utf-8"))
        assert doc["count"] == 2
        print(f"OK json write: {out} count={doc['count']}")

    print("\nLOCAL SMOKE PASSED (offline). Live site test = run on Hermes VPS.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
