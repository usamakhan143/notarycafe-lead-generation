# Hermes cron examples

Hermes owns times, counts, and Drive upload.  
Repo only produces JSON + logs. **No category flags.**

Replace `REPO` with the repo path.

```text
cd REPO && .venv/bin/python -m src --count N --print-summary
# then upload data/latest_run.json to the Drive folder the user named
# if new_leads=0 or exit fails: read logs/latest_run_report.md and logs/latest_run.log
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

Repeat for each slot with the matching `--count`.

## Live smoke (first clone)

```text
Clone <GIT_URL> into ~/notarycafe-lead-bot (or pull latest).
Install Python venv + requirements.
Ensure the local browser service is running on :9377.
Then run:
  .venv/bin/python -m src --count 5 --states arizona --print-summary -v
Report new_leads, first 2 records from data/latest_run.json,
and if anything failed open logs/latest_run_report.md + logs/latest_run.log and paste ERROR lines.
```
