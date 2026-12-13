"""CLI: collect Hotfrog business leads into JSON (local or VPS)."""

from __future__ import annotations

import argparse
import logging
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

from .dedupe import LeadIndex
from .errors import BrowserError
from .hotfrog_browser import HotfrogBrowser
from .hotfrog_scraper import HotfrogConfig, HotfrogScraper
from .run_logging import resolve_logs_dir, setup_run_logging, write_run_report
from .storage import (
    append_leads,
    load_leads_document,
    load_seen,
    save_latest_run,
    save_seen,
)

ROOT = Path(__file__).resolve().parents[1]


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description=(
            "Collect Hotfrog.com business leads into JSON. "
            "Pass --query, --location, and --count."
        )
    )
    p.add_argument(
        "--query",
        "--niche",
        dest="query",
        default=None,
        help='Business niche / keyword, e.g. "car detailing"',
    )
    p.add_argument(
        "--location",
        "--city",
        dest="location",
        default=None,
        help='City / region, e.g. "Phoenix, AZ"',
    )
    p.add_argument(
        "--count",
        dest="count",
        type=int,
        default=None,
        help="How many NEW valid leads to collect this run",
    )
    p.add_argument(
        "--allow-missing-phone",
        action="store_true",
        help="Keep leads even without phone (default: phone required)",
    )
    p.add_argument("-v", "--verbose", action="store_true")
    p.add_argument(
        "--print-summary",
        action="store_true",
        help="Print short summary + output paths",
    )
    return p.parse_args(argv)


def build_config(args: argparse.Namespace) -> HotfrogConfig:
    query = (
        args.query
        or os.getenv("HOTFROG_QUERY")
        or os.getenv("LEAD_QUERY")
        or "car detailing"
    )
    location = (
        args.location
        or os.getenv("HOTFROG_LOCATION")
        or os.getenv("LEAD_LOCATION")
        or "Phoenix, AZ"
    )
    count = args.count
    if count is None:
        count = int(os.getenv("LEAD_COUNT") or os.getenv("HOTFROG_COUNT") or 10)
    delay = float(os.getenv("REQUEST_DELAY_SECONDS") or 1.5)
    return HotfrogConfig(
        query=str(query).strip(),
        location=str(location).strip(),
        max_leads=count,
        require_phone=not args.allow_missing_phone,
        delay_seconds=delay,
    )


def main(argv: list[str] | None = None) -> int:
    load_dotenv(ROOT / ".env")
    args = parse_args(argv)

    logs_dir = resolve_logs_dir(ROOT, os.getenv("LOGS_DIR"))
    latest_log, stamped_log = setup_run_logging(
        logs_dir=logs_dir, verbose=args.verbose
    )
    report_path = logs_dir / "latest_run_report.md"
    log = logging.getLogger("main")

    cfg = build_config(args)
    data_dir = Path(os.getenv("DATA_DIR") or ROOT / "data")
    leads_path = data_dir / (os.getenv("LEADS_FILE") or "leads.json")
    latest_path = data_dir / (os.getenv("LATEST_RUN_FILE") or "latest_run.json")
    seen_path = data_dir / (os.getenv("SEEN_FILE") or "seen.json")

    browser = HotfrogBrowser()
    errors: list[str] = []
    stamped: list[dict] = []
    skipped_dup = 0
    skipped_invalid = 0
    total_count: int | None = None
    exit_code = 0

    try:
        doc = load_leads_document(leads_path)
        index = LeadIndex(doc.get("leads") or [])
        seen_urls = load_seen(seen_path) | index.seen_profile_urls()
        # seed index with seen URLs as pseudo leads for URL dedupe
        for url in seen_urls:
            index.add({"profile_url": url})

        scraper = HotfrogScraper(browser, cfg)
        log.info(
            "Hotfrog collect query=%r location=%r count=%s require_phone=%s",
            cfg.query,
            cfg.location,
            cfg.max_leads,
            cfg.require_phone,
        )
        result = scraper.run(index=index)
        skipped_dup = result.skipped_duplicates
        skipped_invalid = result.skipped_invalid
        errors = list(result.errors)

        now = datetime.now(timezone.utc).isoformat()
        for lead in result.new_leads:
            item = dict(lead)
            item["query"] = cfg.query
            item["search_location"] = cfg.location
            item["collected_at"] = now
            stamped.append(item)
            if item.get("profile_url"):
                seen_urls.add(str(item["profile_url"]).lower())

        if stamped:
            append_leads(leads_path, stamped)
        save_seen(seen_path, seen_urls)
        save_latest_run(
            latest_path,
            new_leads=stamped,
            requested_count=cfg.max_leads,
            categories=[cfg.query],
            states=[cfg.location],
        )

        final_doc = load_leads_document(leads_path)
        total_count = int(final_doc.get("count") or 0)
        log.info(
            "Done. new=%s dup=%s invalid=%s total=%s errors=%s",
            len(stamped),
            skipped_dup,
            skipped_invalid,
            total_count,
            len(errors),
        )
        for err in errors:
            log.error("Run issue: %s", err)
        if errors and not stamped:
            exit_code = 1

    except BrowserError as exc:
        exit_code = 1
        errors.append(str(exc))
        log.exception("Browser failure: %s", exc)
    except Exception as exc:  # noqa: BLE001
        exit_code = 1
        errors.append(f"{type(exc).__name__}: {exc}")
        log.exception("Collector crashed: %s", exc)
    finally:
        try:
            browser.close()
        except Exception:  # noqa: BLE001
            pass
        write_run_report(
            report_path,
            ok=exit_code == 0,
            requested_count=cfg.max_leads,
            new_leads=len(stamped),
            total_leads=total_count,
            skipped_duplicates=skipped_dup,
            skipped_invalid=skipped_invalid,
            states=[cfg.location],
            errors=errors,
            latest_log=latest_log,
            stamped_log=stamped_log,
            latest_run_json=latest_path,
            sample_leads=stamped,
        )
        if args.print_summary:
            print(f"new_leads={len(stamped)}")
            if total_count is not None:
                print(f"total_leads={total_count}")
            print(f"query={cfg.query}")
            print(f"location={cfg.location}")
            print(f"latest_run_file={latest_path.resolve()}")
            print(f"all_leads_file={leads_path.resolve()}")
            print(f"latest_log_file={latest_log.resolve()}")
            print(f"latest_report_file={report_path.resolve()}")
            if not stamped:
                print("No new leads this run. Check logs/latest_run_report.md")

    return exit_code


if __name__ == "__main__":
    sys.exit(main())
