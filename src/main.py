"""CLI: collect NotaryCafe business-owner leads into JSON. Hermes owns schedule/destination."""

from __future__ import annotations

import argparse
import logging
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

from .browser_client import BrowserClient, BrowserError
from .dedupe import LeadIndex
from .playwright_browser import PlaywrightBrowser
from .run_logging import resolve_logs_dir, setup_run_logging, write_run_report
from .scraper import NotaryCafeScraper, ScrapeConfig
from .storage import (
    append_leads,
    load_leads_document,
    load_seen,
    save_latest_run,
    save_seen,
)

ROOT = Path(__file__).resolve().parents[1]


def load_config() -> dict:
    cfg_path = ROOT / "config.yaml"
    with cfg_path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def browser_env(name: str, *aliases: str, default: str | None = None) -> str | None:
    for key in (name, *aliases):
        val = os.getenv(key)
        if val is not None and str(val).strip() != "":
            return val
    return default


def build_browser_client() -> Any:
    """Default: Playwright in this repo. Optional BROWSER_BACKEND=http for remote service."""
    backend = (os.getenv("BROWSER_BACKEND") or "playwright").strip().lower()
    if backend in {"http", "remote", "service"}:
        base = browser_env("BROWSER_BASE_URL", default="http://127.0.0.1:9377")
        logging.getLogger("main").info("Browser backend=http (%s)", base)
        return BrowserClient(
            base_url=base or "http://127.0.0.1:9377",
            user_id=browser_env("BROWSER_USER_ID", default="notarycafe-bot")
            or "notarycafe-bot",
            api_key=browser_env("BROWSER_API_KEY"),
        )
    logging.getLogger("main").info("Browser backend=playwright")
    return PlaywrightBrowser()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description=(
            "Collect NotaryCafe business-owner leads into JSON. "
            "Pass --count from your scheduler (e.g. Hermes)."
        )
    )
    p.add_argument(
        "--count",
        "--max-profiles",
        dest="count",
        type=int,
        default=None,
        help="How many NEW valid leads to collect this run (Hermes decides this)",
    )
    p.add_argument("--states", help="Comma-separated state slugs, e.g. arizona,texas")
    p.add_argument(
        "--allow-missing-phone",
        action="store_true",
        help="By default phone is required; set this to keep leads without phone",
    )
    p.add_argument("-v", "--verbose", action="store_true")
    p.add_argument(
        "--dry-run-discover",
        action="store_true",
        help="Only list profile URLs from state pages",
    )
    p.add_argument(
        "--print-summary",
        action="store_true",
        help="Print short summary + output paths (for agent cron)",
    )
    return p.parse_args(argv)


def build_scrape_config(file_cfg: dict, args: argparse.Namespace) -> ScrapeConfig:
    source = file_cfg.get("source") or {}
    rate = file_cfg.get("rate_limit") or {}
    states_env = os.getenv("STATES", "").strip()
    if args.states:
        states = [s.strip().lower() for s in args.states.split(",") if s.strip()]
    elif states_env:
        states = [s.strip().lower() for s in states_env.split(",") if s.strip()]
    else:
        states = [str(s).lower() for s in (file_cfg.get("states") or ["arizona"])]

    count = args.count
    if count is None:
        count = int(
            os.getenv("LEAD_COUNT")
            or os.getenv("MAX_PROFILES_PER_RUN")
            or rate.get("max_profiles_per_run")
            or 20
        )

    delay = float(
        os.getenv("REQUEST_DELAY_SECONDS") or rate.get("delay_seconds") or 2.5
    )
    wait = float(
        os.getenv("PAGE_WAIT_SECONDS") or rate.get("page_wait_seconds") or 3.0
    )

    return ScrapeConfig(
        base_url=source.get("base_url") or "https://notarycafe.com",
        states=states,
        delay_seconds=delay,
        page_wait_seconds=wait,
        max_profiles_per_run=count,
        require_phone=not args.allow_missing_phone,
        exclude_substrings=list(file_cfg.get("profile_link_exclude") or []),
    )


def _print_paths(
    *,
    print_summary: bool,
    latest_path: Path,
    leads_path: Path,
    latest_log: Path,
    report_path: Path,
    new_count: int,
    total_count: int | None,
) -> None:
    if not print_summary:
        return
    print(f"new_leads={new_count}")
    if total_count is not None:
        print(f"total_leads={total_count}")
    print(f"latest_run_file={latest_path.resolve()}")
    print(f"all_leads_file={leads_path.resolve()}")
    print(f"latest_log_file={latest_log.resolve()}")
    print(f"latest_report_file={report_path.resolve()}")
    if new_count == 0:
        print("No new leads this run.")
        print("If unexpected: read logs/latest_run.log and logs/latest_run_report.md")


def main(argv: list[str] | None = None) -> int:
    load_dotenv(ROOT / ".env")
    args = parse_args(argv)

    logs_dir = resolve_logs_dir(ROOT, os.getenv("LOGS_DIR"))
    latest_log, stamped_log = setup_run_logging(
        logs_dir=logs_dir, verbose=args.verbose
    )
    report_path = logs_dir / "latest_run_report.md"
    log = logging.getLogger("main")

    file_cfg = load_config()
    scrape_cfg = build_scrape_config(file_cfg, args)

    data_dir = Path(os.getenv("DATA_DIR") or ROOT / "data")
    leads_path = data_dir / (os.getenv("LEADS_FILE") or "leads.json")
    latest_path = data_dir / (os.getenv("LATEST_RUN_FILE") or "latest_run.json")
    seen_path = data_dir / (os.getenv("SEEN_FILE") or "seen.json")

    client = build_browser_client()

    errors: list[str] = []
    stamped: list[dict] = []
    skipped_dup = 0
    skipped_invalid = 0
    total_count: int | None = None
    exit_code = 0
    dry_run = False

    try:
        doc = load_leads_document(leads_path)
        index = LeadIndex(doc.get("leads") or [])
        seen_urls = load_seen(seen_path) | index.seen_profile_urls()
        scraper = NotaryCafeScraper(client, scrape_cfg)

        if args.dry_run_discover:
            dry_run = True
            client.ensure_ready()
            tab_id = client.create_tab(
                f"{scrape_cfg.base_url}/find-a-notary",
                session_key="discover",
            )
            try:
                for state in scrape_cfg.states:
                    urls = scraper.discover_profile_urls(tab_id, state)
                    print(f"[{state}] {len(urls)} profiles")
                    for u in urls[:20]:
                        print(f"  - {u}")
                    if len(urls) > 20:
                        print(f"  ... +{len(urls) - 20} more")
            finally:
                client.close_tab(tab_id)
        else:
            log.info(
                "Collecting count=%s states=%s require_phone=%s backend=%s",
                scrape_cfg.max_profiles_per_run,
                scrape_cfg.states,
                scrape_cfg.require_phone,
                (os.getenv("BROWSER_BACKEND") or "playwright").strip().lower(),
            )

            result = scraper.run(index=index, already_seen_urls=seen_urls)
            skipped_dup = result.skipped_duplicates
            skipped_invalid = result.skipped_invalid
            errors = list(result.errors)

            now = datetime.now(timezone.utc).isoformat()
            for lead in result.new_leads:
                item = dict(lead)
                item["collected_at"] = now
                stamped.append(item)

            if stamped:
                append_leads(leads_path, stamped)
            save_seen(seen_path, seen_urls)
            save_latest_run(
                latest_path,
                new_leads=stamped,
                requested_count=scrape_cfg.max_profiles_per_run,
                categories=[],
                states=scrape_cfg.states,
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
        msg = str(exc)
        errors.append(msg)
        log.exception("Browser/access failure: %s", msg)
    except Exception as exc:  # noqa: BLE001
        exit_code = 1
        msg = f"{type(exc).__name__}: {exc}"
        errors.append(msg)
        log.exception("Collector crashed: %s", msg)
    finally:
        if hasattr(client, "close_session"):
            try:
                client.close_session()
            except Exception:  # noqa: BLE001
                pass
        write_run_report(
            report_path,
            ok=exit_code == 0,
            requested_count=0 if dry_run else scrape_cfg.max_profiles_per_run,
            new_leads=len(stamped),
            total_leads=total_count,
            skipped_duplicates=skipped_dup,
            skipped_invalid=skipped_invalid,
            states=scrape_cfg.states,
            errors=errors,
            latest_log=latest_log,
            stamped_log=stamped_log,
            latest_run_json=latest_path,
            sample_leads=stamped,
        )
        log.info("Wrote run report -> %s", report_path)
        if dry_run and args.print_summary:
            print(f"latest_log_file={latest_log.resolve()}")
            print(f"latest_report_file={report_path.resolve()}")
        else:
            _print_paths(
                print_summary=args.print_summary,
                latest_path=latest_path,
                leads_path=leads_path,
                latest_log=latest_log,
                report_path=report_path,
                new_count=len(stamped),
                total_count=total_count,
            )

    return exit_code


if __name__ == "__main__":
    sys.exit(main())
