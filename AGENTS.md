# AGENTS.md — Hotfrog Lead Collector

## Responsibility

| Decision | Owner |
|----------|--------|
| When to run | Operator / cron |
| Niche + location + count | CLI flags / env |
| Where to save JSON after | Operator |
| Collect public Hotfrog leads → JSON | This repository |

## Command

```bash
cd <repo-root>
.venv/bin/python -m src --query "car detailing" --location "Phoenix, AZ" --count 10 --print-summary
```

Env defaults: `HOTFROG_QUERY`, `HOTFROG_LOCATION`, `LEAD_COUNT`.

## Browser

Uses Scrapling browser session with real Chrome by default:

- `HOTFROG_HEADLESS=0`
- `HOTFROG_REAL_CHROME=1`

Do not redesign the collector. If a run fails, read the log files below.

## After success

1. Read `data/latest_run.json`
2. Upload/save where the user asked
3. Report `new_leads`, `total_leads`

## If issues

1. `logs/latest_run_report.md`
2. `logs/latest_run.log`
3. `data/latest_run.json`

## Privacy

Never commit `data/*.json` or `logs/*` to git. Lead files stay local.

## Quality rules

- Phone required
- Email optional
- Dedupe automatic
