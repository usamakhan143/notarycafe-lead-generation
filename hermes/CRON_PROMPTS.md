# Scheduler / cron examples

Scheduler owns times, counts, and where JSON is saved.  
This repo collects leads into JSON + logs. **No category flags.**

Replace `REPO` with the repo path.

### One-time setup

```text
cd REPO && .venv/bin/pip install -r requirements.txt && .venv/bin/playwright install chromium
```

### Each run

```text
cd REPO && .venv/bin/python -m src --count N --print-summary
# upload data/latest_run.json where the user asked
# if empty/fail: read logs/latest_run_report.md and logs/latest_run.log
```

### Example day

| Time | Count |
|------|-------|
| 00:00 | 20 |
| 06:00 | 20 |
| 09:00 | 10 |
| 12:00 | 20 |
| 15:00 | 10 |
| 18:00 | 20 |
| 21:00 | 10 |

```text
/cron add "0 6 * * *" "cd REPO && .venv/bin/python -m src --count 20 --print-summary. Upload data/latest_run.json to the user's Google Drive leads folder. Reply with new_leads and Drive file name. If issues or empty: open logs/latest_run_report.md and logs/latest_run.log and paste ERROR lines." --name "NC 06:00 x20"
```

## Live smoke (first pull)

```text
Pull/clone notarycafe-lead-bot.
Install venv + requirements if needed.
Run: .venv/bin/playwright install chromium
Then run exactly:
  .venv/bin/python -m src --count 5 --states arizona --print-summary -v
Report new_leads, first 2 records from data/latest_run.json.
If failed/empty: paste logs/latest_run_report.md and ERROR lines from logs/latest_run.log.
Follow AGENTS.md only. Do not redesign the project.
```
