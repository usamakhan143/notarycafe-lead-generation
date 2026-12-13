---
name: notarycafe-leads
description: Collect public NotaryCafe business-owner leads into JSON. Scheduler decides count, schedule, and where to save the file. Do not invent category filters. On failure, read logs/latest_run_report.md and logs/latest_run.log.
version: 1.4.1
---

# NotaryCafe Leads

## Setup (once per machine)

```bash
.venv/bin/pip install -r requirements.txt
.venv/bin/playwright install chromium
```

## Run

```bash
.venv/bin/python -m src --count N --print-summary
```

Then use `data/latest_run.json` for upload/save.

## If issues or empty leads

1. `logs/latest_run_report.md`
2. `logs/latest_run.log`
3. `data/latest_run.json`

See `docs/LOGS.md`. Reply with status, `new_leads`, and ERROR lines.  
Follow these steps only — do not redesign the collector.

## Do not

- Do not invent `--category mobile_notary` (or similar) filters
- Do not invent phone/email values

See `docs/SITE_FINDINGS.md` before proposing any service filter.
