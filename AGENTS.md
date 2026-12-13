# AGENTS.md — NotaryCafe Lead Collector

## Split of responsibility

| Decision | Owner |
|----------|--------|
| When to run | Hermes schedule |
| How many leads | Hermes → `--count N` |
| Where to save JSON after | Hermes (Drive / folder / chat) |
| Collect public owner details → JSON | This repository |
| Run logs / issue report | This repository → `logs/` |

## Do not use invented categories

Do **not** pass fake filters like `--category mobile_notary`.  
NotaryCafe does not use those IDs. Read `docs/SITE_FINDINGS.md`.

Collect first. Inspect `data/latest_run.json`. Only then discuss filters.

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

**Check these files inside the cloned repo (do not guess):**

1. `logs/latest_run_report.md` — status, counts, errors, sample leads  
2. `logs/latest_run.log` — full ERROR / traceback lines  
3. `data/latest_run.json` — payload from the last run  

See **`docs/LOGS.md`**. Paste ERROR lines from the log when reporting back.

## Quality rules in the collector

- Phone required
- Email optional
- Dedupe automatic
- `services` = site capability flags only

## Language

Talk about collecting business-owner leads into JSON. Do not discuss tooling brands or internals.
