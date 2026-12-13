# Logs — where Hermes / operators look first

Every collector run writes files **inside this repo** under `logs/`.

## Always check these first

| File | Purpose |
|------|---------|
| `logs/latest_run.log` | Full console-style log for the **last** run (overwritten each run) |
| `logs/latest_run_report.md` | Short markdown status: counts, errors, sample leads, paths |
| `data/latest_run.json` | Lead JSON from the last run |

Archive copies (not overwritten):

- `logs/run_YYYYMMDD_HHMMSS.log`

## If leads fail or look wrong

1. Open `logs/latest_run_report.md` — status + error list  
2. Open `logs/latest_run.log` — ERROR / traceback lines  
3. Open `data/latest_run.json` — actual lead payload  
4. Reply with: `status`, `new_leads`, and pasted ERROR lines  

Do **not** invent phones, emails, or category filters.

## Command (prints log paths too)

```bash
.venv/bin/python -m src --count N --print-summary
```

Summary lines include:

- `latest_log_file=...`
- `latest_report_file=...`
- `latest_run_file=...`
