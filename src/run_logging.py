"""File + console logging for collector runs (Hermes-friendly paths)."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


LOG_FORMAT = "%(asctime)s %(levelname)s [%(name)s] %(message)s"
LOG_DATEFMT = "%Y-%m-%d %H:%M:%S"


def resolve_logs_dir(root: Path, env_value: str | None = None) -> Path:
    if env_value and str(env_value).strip():
        path = Path(env_value)
        if not path.is_absolute():
            path = root / path
        return path
    return root / "logs"


def setup_run_logging(
    *,
    logs_dir: Path,
    verbose: bool = False,
) -> tuple[Path, Path]:
    """
    Configure root logging to console + two files:
      - logs/latest_run.log          (always overwritten — check this first)
      - logs/run_YYYYMMDD_HHMMSS.log (kept for history)
    Returns (latest_log_path, stamped_log_path).
    """
    logs_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    latest_path = logs_dir / "latest_run.log"
    stamped_path = logs_dir / f"run_{stamp}.log"

    level = logging.DEBUG if verbose else logging.INFO
    root = logging.getLogger()
    root.handlers.clear()
    root.setLevel(level)

    formatter = logging.Formatter(LOG_FORMAT, datefmt=LOG_DATEFMT)

    console = logging.StreamHandler()
    console.setLevel(level)
    console.setFormatter(formatter)
    root.addHandler(console)

    for path in (latest_path, stamped_path):
        fh = logging.FileHandler(path, mode="w", encoding="utf-8")
        fh.setLevel(level)
        fh.setFormatter(formatter)
        root.addHandler(fh)

    logging.getLogger(__name__).info(
        "Logging to %s (and archive %s)", latest_path, stamped_path.name
    )
    return latest_path, stamped_path


def write_run_report(
    path: Path,
    *,
    ok: bool,
    requested_count: int,
    new_leads: int,
    total_leads: int | None,
    skipped_duplicates: int,
    skipped_invalid: int,
    states: list[str],
    errors: list[str],
    latest_log: Path,
    stamped_log: Path,
    latest_run_json: Path,
    sample_leads: list[dict[str, Any]] | None = None,
) -> Path:
    """Markdown report Hermes can open after a run when issues or status are unclear."""
    path.parent.mkdir(parents=True, exist_ok=True)
    status = "OK" if ok and new_leads > 0 else ("OK_EMPTY" if ok else "FAILED")
    lines = [
        "# NotaryCafe collector — latest run report",
        "",
        f"- **status:** `{status}`",
        f"- **run_at_utc:** `{datetime.now(timezone.utc).isoformat()}`",
        f"- **states:** `{', '.join(states) or '(none)'}`",
        f"- **requested_count:** {requested_count}",
        f"- **new_leads:** {new_leads}",
        f"- **total_leads:** {total_leads if total_leads is not None else 'n/a'}",
        f"- **skipped_duplicates:** {skipped_duplicates}",
        f"- **skipped_invalid:** {skipped_invalid}",
        "",
        "## Where to look",
        "",
        f"1. Full log (always check first): `{latest_log}`",
        f"2. This run archive log: `{stamped_log}`",
        f"3. Lead JSON for this run: `{latest_run_json}`",
        "",
        "## Errors / issues",
        "",
    ]
    if errors:
        for err in errors:
            lines.append(f"- {err}")
    else:
        lines.append("- (none recorded)")

    lines.extend(["", "## Sample leads (up to 3)", ""])
    samples = sample_leads or []
    if not samples:
        lines.append("_No new leads this run._")
    else:
        for i, lead in enumerate(samples[:3], start=1):
            lines.append(f"### {i}. {lead.get('contact_name') or '(no name)'}")
            lines.append(f"- phone: `{lead.get('phone')}`")
            lines.append(f"- email: `{lead.get('email')}`")
            lines.append(f"- city/state: `{lead.get('city')}` / `{lead.get('state')}`")
            lines.append(f"- services: `{lead.get('services')}`")
            lines.append(f"- profile_url: `{lead.get('profile_url')}`")
            lines.append("")

    lines.extend(
        [
            "## Hermes checklist",
            "",
            "If leads are missing or look wrong:",
            "1. Open `logs/latest_run.log`",
            "2. Open `logs/latest_run_report.md` (this file)",
            "3. Open `data/latest_run.json`",
            "4. Reply with status, new_leads, and any ERROR lines from the log",
            "",
        ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")
    return path
