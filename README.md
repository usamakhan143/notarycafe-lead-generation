# Hotfrog Lead Collector

Collect public business leads from [hotfrog.com](https://www.hotfrog.com) into JSON.

You choose **niche** (`--query`), **city/location** (`--location`), and **how many** (`--count`).

## Setup

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate

pip install -r requirements.txt
playwright install chromium
cp .env.example .env
```

## Run

```bash
python -m src --query "car detailing" --location "Phoenix, AZ" --count 10 --print-summary -v
```

More examples:

```bash
python -m src --query "plumbers" --location "Dallas, TX" --count 20 --print-summary
python -m src --query "dentists" --location "Los Angeles, CA" --count 15 --print-summary
```

Recommended local/VPS settings (already in `.env.example`):

- `HOTFROG_HEADLESS=0`
- `HOTFROG_REAL_CHROME=1`
- `HOTFROG_WAIT_SECONDS=45`

Hotfrog may show a short human-check page; the collector waits for listings/contacts before parsing.

## Output

| File | Purpose |
|------|---------|
| `data/latest_run.json` | This run only |
| `data/leads.json` | Cumulative history |
| `data/seen.json` | Visited profile URLs |
| `logs/latest_run.log` | Full last-run log |
| `logs/latest_run_report.md` | Short status + sample leads |

**Important:** `data/` and `logs/` are gitignored. Do not force-add lead JSON to a public repo.

## Quality rules

- Phone required (unless `--allow-missing-phone`)
- Email optional
- Automatic dedupe by phone / email / profile URL
- Filters = Hotfrog search (`what` + `where`) only

## Scheduler / cron

```bash
cd /path/to/repo && .venv/bin/python -m src --query "car detailing" --location "Phoenix, AZ" --count 30 --print-summary
```

On failure, open `logs/latest_run_report.md` and `logs/latest_run.log`.

See **`AGENTS.md`** and **`docs/LOGS.md`**.
