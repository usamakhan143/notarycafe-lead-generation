# Logs

Every run writes:

| File | Purpose |
|------|---------|
| `logs/latest_run.log` | Full last-run log |
| `logs/latest_run_report.md` | Status, errors, sample leads |
| `data/latest_run.json` | Lead JSON for this run |

These folders are gitignored.

## If leads fail

1. Open `logs/latest_run_report.md`
2. Open `logs/latest_run.log`
3. Open `data/latest_run.json`
4. Reply with status, `new_leads`, and ERROR lines
