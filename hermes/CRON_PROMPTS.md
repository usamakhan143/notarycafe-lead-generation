# Cron examples (Hotfrog)

Replace `REPO` with the repo path.

### One-time

```text
cd REPO && .venv/bin/pip install -r requirements.txt && .venv/bin/playwright install chromium
```

### Each run

```text
cd REPO && .venv/bin/python -m src --query "car detailing" --location "Phoenix, AZ" --count 20 --print-summary
# upload data/latest_run.json where the user asked
# if empty/fail: read logs/latest_run_report.md and logs/latest_run.log
```

Never commit `data/` or `logs/` to git.
