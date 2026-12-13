# Free testing without a US VPN/proxy

## Reality check

| Where | NotaryCafe access |
|-------|-------------------|
| Your PC in Pakistan | Often blocked / challenged |
| Your Hermes VPS | Already works (you verified) |

So: **do not buy VPN just for local testing.**  
Make the repo production-ready offline + smoke it on the VPS.

---

## 1) Local (Pakistan) — free, offline, fast

No site access needed. Validates parser, phone rule, dedupe, JSON:

```bash
cd notarycafe-lead-bot
python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate
pip install -r requirements.txt
python scripts/smoke_local.py
```

If this passes, the **collector logic** is ready. Live browsing is a deploy concern.

---

## 2) Live smoke — free on Hermes VPS (recommended)

You already confirmed Hermes can open NotaryCafe from that server.

### Option A — ask Hermes in chat (simplest)

1. Push this repo to GitHub
2. In Hermes chat:

```text
Clone <GIT_URL> into ~/notarycafe-lead-bot (or pull latest).
Install Python venv + requirements.
Ensure the local browser service is running on :9377.
Then run:
  .venv/bin/python -m src --count 5 --states arizona --print-summary -v
Show me new_leads and the first 2 records from data/latest_run.json.
If issues or empty leads: open logs/latest_run_report.md and logs/latest_run.log
and paste the status + ERROR lines. See docs/LOGS.md.
```

That **is** your production path. If Hermes does this once successfully, the automation is proven.

### Option B — SSH yourself (same VPS, still free)

```bash
ssh user@your-vps
cd ~/notarycafe-lead-bot   # or git clone ...
python3 -m venv .venv && . venv/bin/activate
pip install -r requirements.txt
# start browser service on the VPS if not already up
.venv/bin/python -m src --count 5 --states arizona --print-summary
cat data/latest_run.json | head
```

Copy JSON down if you want:

```bash
scp user@your-vps:~/notarycafe-lead-bot/data/latest_run.json .
```

---

## 3) What you do NOT need

- Paid US VPN for laptop testing
- Free public proxy lists (slow, broken, often worse than PK IP)
- Heavy tunnels just to pretend you’re in the US

---

## Production handoff (target)

1. Repo on GitHub  
2. Hermes VPS has browser service + Python  
3. Hermes cron: `python -m src --count N --print-summary`  
4. Hermes uploads `data/latest_run.json` where you want  

Local PC = code + `smoke_local.py`  
VPS/Hermes = real leads  
