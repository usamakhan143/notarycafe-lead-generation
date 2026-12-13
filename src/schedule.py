"""Daily lead-quota schedule helpers."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import yaml

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SLOTS: list[dict[str, Any]] = [
    {"time": "00:00", "leads": 20},
    {"time": "06:00", "leads": 20},
    {"time": "09:00", "leads": 10},
    {"time": "12:00", "leads": 20},
    {"time": "15:00", "leads": 10},
    {"time": "18:00", "leads": 20},
    {"time": "21:00", "leads": 10},
]


def load_schedule(path: Path | None = None) -> dict[str, Any]:
    schedule_path = path or (ROOT / "schedule.yaml")
    if not schedule_path.exists():
        return {"timezone": "Asia/Karachi", "slots": DEFAULT_SLOTS}
    with schedule_path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    data.setdefault("timezone", "Asia/Karachi")
    data.setdefault("slots", DEFAULT_SLOTS)
    return data


def _parse_hhmm(value: str) -> tuple[int, int]:
    hour_s, minute_s = value.strip().split(":")
    return int(hour_s), int(minute_s)


def _get_tz(tz_name: str):
    try:
        return ZoneInfo(tz_name)
    except Exception:  # noqa: BLE001
        try:
            return ZoneInfo("UTC")
        except Exception:  # noqa: BLE001
            return None


def resolve_slot(
    *,
    slot: str | None = None,
    now: datetime | None = None,
    schedule: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Resolve a schedule slot.

    - If slot is '06:00' or '6:00', use that exact entry.
    - If slot is omitted, pick the nearest earlier-or-equal slot for local timezone.
    """
    cfg = schedule or load_schedule()
    slots = list(cfg.get("slots") or DEFAULT_SLOTS)
    tz_name = cfg.get("timezone") or "Asia/Karachi"

    if slot:
        want = slot.strip()
        if len(want) == 4 and want[1] == ":":
            want = f"0{want}"
        for item in slots:
            if str(item.get("time")) == want:
                return {
                    "time": want,
                    "leads": int(item.get("leads") or 10),
                    "timezone": tz_name,
                    "matched": "exact",
                }
        raise ValueError(f"Unknown schedule slot: {slot}")

    tz = _get_tz(tz_name)
    if now is not None:
        current = now
    elif tz is not None:
        current = datetime.now(tz)
    else:
        current = datetime.now()

    if tz is not None:
        if current.tzinfo is None:
            current = current.replace(tzinfo=tz)
        else:
            current = current.astimezone(tz)

    minutes_now = current.hour * 60 + current.minute
    chosen = None
    for item in slots:
        hh, mm = _parse_hhmm(str(item["time"]))
        if hh * 60 + mm <= minutes_now:
            chosen = item
    if chosen is None:
        chosen = slots[-1]

    return {
        "time": str(chosen["time"]),
        "leads": int(chosen.get("leads") or 10),
        "timezone": tz_name,
        "matched": "auto",
        "local_now": current.isoformat(),
    }
