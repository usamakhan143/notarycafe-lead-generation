# Testing Hotfrog collector

## Install

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium
cp .env.example .env
```

## Live smoke (recommended)

```bash
python -m src --query "car detailing" --location "Phoenix, AZ" --count 10 --print-summary -v
```

Expect Chrome to open. Hotfrog may show a short check page; collector waits, then parses listings + profiles.

Check:

1. Summary `new_leads=...`
2. `data/latest_run.json`
3. On failure: `logs/latest_run_report.md` + `logs/latest_run.log`

## Notes

- Prefer `HOTFROG_HEADLESS=0` and `HOTFROG_REAL_CHROME=1`
- Plain HTTP fetch often gets blocked; browser session is the supported path
- Works on laptop or VPS the same way
- Never commit `data/` lead JSON to public git
