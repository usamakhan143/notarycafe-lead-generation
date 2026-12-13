# AGENTS.md — NotaryCafe Lead Collector

## Split of responsibility

| Decision | Owner |
|----------|--------|
| When to run | Scheduler (Hermes cron / operator) |
| How many leads | `--count N` |
| Where to save JSON after | Operator (Drive / folder / chat) |
| Collect public owner details → JSON | This repository |
| Run logs / issue report | This repository → `logs/` |

## Do not use invented categories

Do **not** pass fake filters like `--category mobile_notary`.  
NotaryCafe does not use those IDs. Read `docs/SITE_FINDINGS.md`.

Collect first. Inspect `data/latest_run.json`. Only then discuss filters.

## First-time setup

```bash
cd <repo-root>
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/playwright install chromium
```

## Command

```bash
cd <repo-root>
.venv/bin/python -m src --count N --print-summary
```

Optional: `--states arizona,texas`

## After success

1. Read `data/latest_run.json`
2. Upload/save it where the user asked
3. Report `new_leads`, `total_leads`, destination

## If issues / empty leads / wrong data

1. `logs/latest_run_report.md`
2. `logs/latest_run.log`
3. `data/latest_run.json`

See **`docs/LOGS.md`**. Paste ERROR lines from the log when reporting back.  
Follow the steps above only — do not redesign the collector.

## Quality rules in the collector

- Phone required
- Email optional
- Dedupe automatic
- `services` = site capability flags only
