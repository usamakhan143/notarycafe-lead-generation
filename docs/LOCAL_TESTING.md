# Testing

## Offline (any machine)

Validates parser, phone rule, dedupe, JSON — no live site needed:

```bash
cd notarycafe-lead-bot
python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate
pip install -r requirements.txt
python scripts/smoke_local.py
```

## Live smoke (machine that can open NotaryCafe)

```bash
cd ~/notarycafe-lead-bot   # or git clone / pull latest
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
python -m src --count 5 --states arizona --print-summary -v
```

Then check:

1. `new_leads` from the summary  
2. `data/latest_run.json`  
3. On failure: `logs/latest_run_report.md` + `logs/latest_run.log`

### Hermes chat prompt (copy/paste)

```text
Pull the latest notarycafe-lead-bot (or clone if missing).
Install venv + requirements if needed.
Run: .venv/bin/playwright install chromium
Then run exactly:
  .venv/bin/python -m src --count 5 --states arizona --print-summary -v
Reply with:
- exit code / new_leads / total_leads
- first 2 records from data/latest_run.json
- if empty or failed: paste logs/latest_run_report.md and ERROR lines from logs/latest_run.log
Follow AGENTS.md only. Do not redesign the project.
```

## Production rhythm

1. Repo on Git  
2. VPS: venv + `playwright install chromium` once  
3. Cron: `python -m src --count N --print-summary`  
4. Upload `data/latest_run.json`; on failure read `logs/`  
