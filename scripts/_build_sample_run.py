"""One-off: build latest_run.json from verified public profile pulls."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from src.parser import is_valid_lead, normalize_lead, parse_profile_from_snapshot
from src.storage import append_leads, save_latest_run, save_seen

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

# Raw public profile text captured from live profile pages (Arizona listing).
PROFILES: list[tuple[str, str]] = [
    (
        "https://notarycafe.com/Esther.Aar",
        """
# Esther Aar
Zip Codes: 85131, 85122, 85128, 85194
Id: 9FFADGP3
Name: Esther Aar
Company Name:
City: Eloy
State: AZ
Zip: 85131
425-418-1788
CSA
Mobile Hotspot
E-Sign
24 Hour Service
RON Capable
I am National Notary Signing Agent Certified. mobile notary and signing agent.
""",
    ),
    (
        "https://notarycafe.com/Israel.Acuna",
        """
# Israel Acuna
Zip Codes: 85340, 85037, 85379, 85338, 85381
Id: 4BS5UWKP
Name: Israel Acuna
Company Name: Arizona Acuna Notary, LLC
City: Litchfield Park
State: AZ
Zip: 85340
602-332-5826
CSA
Mobile Hotspot
RON Capable
loan signing agent. Purchase, Refinance, HELOC
""",
    ),
    (
        "https://notarycafe.com/Felicia.Amoroso",
        """
# Felicia Amoroso
Zip Codes: 86427, 86442, 86429, 86440, 86436
Id: Z5MPP12M
Name: Felicia Amoroso
Company Name:
City: Fort Mohave
State: AZ
Zip: 86427
714-322-7409
CSA
RON Capable
Professional reliable loan signing agent.
""",
    ),
    (
        "https://notarycafe.com/Amber.Bacon",
        """
# Amber Bacon
Zip Codes: 86409, 86401, 86413, 86442, 86403
Id: BMYQZY5C
Name: Amber Bacon
Company Name: After Hours Mobile Notary
City: Kingman
State: AZ
Zip: 86409
928-263-9049
CSA
Mobile Hotspot
E-Sign
24 Hour Service
RON Capable
Certified Notary Signing Agent (NSA) with RON capabilities
www
""",
    ),
    (
        "https://notarycafe.com/Constance.Baldado",
        """
# Constance Baldado
Zip Codes: 85207, 85142, 85143, 85120, 85213
Id: 9WXCI22Z
Name: Constance Baldado
Company Name: Baldado Mobile Notary
City: Mesa
State: AZ
Zip: 85207
440-822-5012
CSA
Mobile Hotspot
RON Capable
general notary work. certified Loan Signing Agent
""",
    ),
    (
        "https://notarycafe.com/Horacio.J.Bao",
        """
# Horacio J. Bao
Zip Codes: 85658, 85653, 85742, 85712, 85706
Id: NN896I0C
Name: Horacio J. Bao
Company Name: Expert Notary Services
City: Marana
State: AZ
Zip: 85658
520-631-5300
CSA
Mobile Hotspot
E-Sign
24 Hour Service
RON Capable
24/7 Mobile Notary Services. RON Certified
https://www.expertnotaryservices.com
""",
    ),
    (
        "https://notarycafe.com/Silvia.Battilana",
        """
# Silvia Battilana
Zip Codes: 85388, 85379, 85396, 85355, 85387
Id: 2LX68N5E
Name: Silvia Battilana
Company Name: ASAP NOTARY, LLC
City: Surprise
State: AZ
Zip: 85388
602-315-0501
CSA
Mobile Hotspot
RON Capable
LSS Certified signing agent. fully mobile
""",
    ),
    (
        "https://notarycafe.com/Lynn.Bennett",
        """
# Lynn Bennett
Zip Codes: 85340, 85323, 85351, 85395, 85374
Id: VJ65LUHW
Name: Lynn Bennett
Company Name:
City: Litchfield Park
State: AZ
Zip: 85340
623-910-4400
CSA
Mobile Hotspot
RON Capable
Notary Public for over 20 years.
""",
    ),
    (
        "https://notarycafe.com/Joanne.beverly",
        """
# Joanne beverly
Zip Codes: 86301, 86315, 86325, 86324, 86339
Id: HV01YV58
Name: Joanne beverly
Company Name: Beverly Enterprises LLC
City: PRESCOTT
State: AZ
Zip: 86301
928-522-3571
CSA
Mobile Hotspot
E-Sign
RON Capable
full time Mobile Notary. Loan Signing
https://www.beverlyllc.com
""",
    ),
]


def main() -> None:
    now = datetime.now(timezone.utc).isoformat()
    leads = []
    seen = set()
    for url, text in PROFILES:
        raw = parse_profile_from_snapshot(text, url)
        raw["slug"] = url.rsplit("/", 1)[-1]
        lead = normalize_lead(raw)
        lead["collected_at"] = now
        lead["listing_state"] = "arizona"
        if not is_valid_lead(lead, require_phone=True):
            print("SKIP invalid", url, lead.get("phone"))
            continue
        leads.append(lead)
        seen.add(url.lower())
        print(
            "OK",
            lead.get("contact_name"),
            lead.get("phone"),
            lead.get("email"),
            lead.get("services")[:4],
        )

    DATA.mkdir(parents=True, exist_ok=True)
    append_leads(DATA / "leads.json", leads)
    save_latest_run(
        DATA / "latest_run.json",
        new_leads=leads,
        requested_count=10,
        categories=[],
        states=["arizona"],
    )
    save_seen(DATA / "seen.json", seen)
    print(json.dumps({"new_leads": len(leads), "file": str(DATA / "latest_run.json")}, indent=2))


if __name__ == "__main__":
    main()
