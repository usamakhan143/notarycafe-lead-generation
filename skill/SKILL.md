---
name: notarycafe-leads
description: Collect public NotaryCafe business-owner leads into JSON. Hermes decides count, schedule, and where to save the file. Do not invent category filters. On failure, read logs/latest_run_report.md and logs/latest_run.log.
version: 1.3.0
---

# NotaryCafe Leads

## Run

```bash
.venv/bin/python -m src --count N --print-summary
```

Then use `data/latest_run.json` for upload/save.

## If issues or empty leads

Open these files in the repo (do not invent causes):

1. `logs/latest_run_report.md`
2. `logs/latest_run.log`
3. `data/latest_run.json`

See `docs/LOGS.md`. Reply with status, `new_leads`, and ERROR lines from the log.

## Do not

- Do not invent `--category mobile_notary` (or similar) filters
- Do not rebuild the collector
- Do not invent phone/email values

See `docs/SITE_FINDINGS.md` before proposing any service filter.
