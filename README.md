# NotaryCafe Lead Collector

**One job:** collect public business-owner details from [notarycafe.com](https://notarycafe.com) into JSON.

You (or a scheduler) decide **how many** leads (`--count`), **when** to run, and **where** to save the file afterward.

## Important: no invented category filter

NotaryCafe does **not** expose filters named `mobile_notary` / `loan_signing` / etc.

Site-native signals we verified:

- Capability flags such as `RON Capable`, `CSA`, `Mobile Hotspot`, `24 Hour Service`, …
- Free-text bios mentioning loan signing / mobile / RON

See **`docs/SITE_FINDINGS.md`**. Category filtering stays **off** until live JSON samples prove a safe mapping.  
Note: **`Mobile Hotspot` ≠ mobile notary.**

## Setup

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium
cp .env.example .env
```

## Test

- Offline (any machine): `python scripts/smoke_local.py`
- Live (machine that can open NotaryCafe): see `docs/LOCAL_TESTING.md`

## Run

```bash
python -m src --count 20 --print-summary
python -m src --count 10 --states arizona --print-summary
```

## Output

| File | Purpose |
|------|---------|
| `data/latest_run.json` | This run only — best to upload |
| `data/leads.json` | Cumulative deduped history |
| `data/seen.json` | Visited profile URLs |
| `logs/latest_run.log` | Full log of the last run |
| `logs/latest_run_report.md` | Short status + errors + sample leads |

If something fails, open **`logs/latest_run_report.md`** then **`logs/latest_run.log`**. Details: **`docs/LOGS.md`**.

### Lead fields

- `contact_name`, `business_name`
- `city`, `state`, `zip`
- `phone` (**required** — skipped if missing)
- `email` (optional)
- `profile_completion_percent` (when found)
- `services` — **site capability flags only**
- `website`, `social_links`, `professional_links`
- `bio_snippet`, `profile_url`, `profile_id`

## Scheduler handoff

Read **`AGENTS.md`**. Run:

```bash
.venv/bin/python -m src --count N --print-summary
```

Then upload `data/latest_run.json` wherever asked. On issues, report ERROR lines from `logs/`.
