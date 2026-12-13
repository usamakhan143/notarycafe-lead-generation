"""Local JSON persistence for leads + seen state."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

log = logging.getLogger(__name__)


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def ensure_data_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def load_leads_document(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {
            "schema_version": 1,
            "source": "hotfrog",
            "updated_at": None,
            "count": 0,
            "leads": [],
        }
    with path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    if isinstance(data, list):
        return {
            "schema_version": 1,
            "source": "hotfrog",
            "updated_at": _utc_now(),
            "count": len(data),
            "leads": data,
        }
    data.setdefault("leads", [])
    data.setdefault("schema_version", 1)
    data.setdefault("source", "hotfrog")
    return data


def save_leads_document(path: Path, document: dict[str, Any]) -> None:
    ensure_data_dir(path.parent)
    leads = document.get("leads") or []
    document["count"] = len(leads)
    document["updated_at"] = _utc_now()
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as fh:
        json.dump(document, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    tmp.replace(path)
    log.info("Saved %s leads -> %s", document["count"], path)


def load_seen(path: Path) -> set[str]:
    if not path.exists():
        return set()
    with path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    if isinstance(data, dict):
        urls = data.get("profile_urls") or []
    elif isinstance(data, list):
        urls = data
    else:
        urls = []
    return {str(u).strip().lower() for u in urls if u}


def save_seen(path: Path, urls: set[str]) -> None:
    ensure_data_dir(path.parent)
    payload = {
        "updated_at": _utc_now(),
        "count": len(urls),
        "profile_urls": sorted(urls),
    }
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    tmp.replace(path)


def append_leads(path: Path, new_leads: list[dict[str, Any]]) -> dict[str, Any]:
    doc = load_leads_document(path)
    existing = doc["leads"]
    for lead in new_leads:
        lead.setdefault("collected_at", _utc_now())
        existing.append(lead)
    doc["leads"] = existing
    save_leads_document(path, doc)
    return doc


def save_latest_run(
    path: Path,
    *,
    new_leads: list[dict[str, Any]],
    requested_count: int,
    categories: list[str],
    states: list[str],
) -> dict[str, Any]:
    """Write only this run's leads — easy for Hermes to pick up / upload elsewhere."""
    ensure_data_dir(path.parent)
    source = "hotfrog"
    if new_leads and isinstance(new_leads[0], dict) and new_leads[0].get("source"):
        source = str(new_leads[0]["source"])
    payload = {
        "schema_version": 1,
        "source": source,
        "run_at": _utc_now(),
        "requested_count": requested_count,
        "categories": categories,
        "states": states,
        "count": len(new_leads),
        "leads": new_leads,
        "output_file": str(path),
    }
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    tmp.replace(path)
    log.info("Wrote latest run (%s leads) -> %s", payload["count"], path)
    return payload

