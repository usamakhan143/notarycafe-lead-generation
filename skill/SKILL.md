---
name: hotfrog-leads
description: Collect public Hotfrog business leads into JSON by niche and location. On failure read logs/latest_run_report.md and logs/latest_run.log. Never commit data/ lead JSON.
version: 2.0.0
---

# Hotfrog Leads

## Setup once

```bash
.venv/bin/pip install -r requirements.txt
.venv/bin/playwright install chromium
```

## Run

```bash
.venv/bin/python -m src --query "car detailing" --location "Phoenix, AZ" --count 10 --print-summary
```

Use `data/latest_run.json` for upload/save.

## If issues

1. `logs/latest_run_report.md`
2. `logs/latest_run.log`
3. `data/latest_run.json`

Do not redesign the collector. Do not commit lead JSON.
