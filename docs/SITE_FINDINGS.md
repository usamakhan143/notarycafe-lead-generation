# NotaryCafe — what we actually verified (before any category filter)

Status: **category CLI filters are disabled on purpose** until a site-native mapping is proven with live collection runs.

## What the directory actually exposes

### Search page (`/find-a-notary`)

Public search supports:

- Free-text / keyword search (city, state, zip, name, company, email, id, …)
- Advanced filters mentioned on-site: company, language, background-check provider
- Capability **checkboxes** visible in the UI copy (not our invented names):
  - Certified
  - Mobile Hotspot
  - Attorney
  - 24 Hour Service

There is **no** public search option literally named:

- `mobile_notary`
- `loan_signing`
- `remote_online_notary`
- `general_notary`

Those were our business labels, **not** NotaryCafe filter IDs.

### State listings (`/find-a-notary/{state}`)

Example Arizona cards show mixed bios such as:

- “loan signing agent”
- “Mobile Notary” in **company/bio text**
- “RON capabilities” in bio text
- Insurance / background-check snippets

So “mobile / loan / RON / general” often lives in **free text**, not a clean single category field.

### Profile page (example: public profiles)

Structured blocks we can reliably target:

- Name, Company Name
- City / State / Zip / phones / emails
- **Capabilities** list (site-native), including flags like:
  - CSA, Attorney, Fax, Email, Internet, Laser Printer, Abstractor
  - Mobile Hotspot, E-Sign, 24 Hour Service
  - Fingerprinting, Weddings, Hospital Signing, Jail Signings
  - EscrowTab (IPEN), **RON Capable**
- Bio / introduction text
- Website / document links when present

### Important trap

**`Mobile Hotspot` ≠ mobile notary.**  
On NotaryCafe it means a hotspot device capability. Guessing `--category mobile_notary` from that flag would be wrong.

**`CSA`** is closer to loan/signing-agent work, but still not a full substitute for a “loan_signing” product category without validation against real pulls.

## Collector policy (current)

1. Collect profiles → JSON
2. Require phone
3. Save site-native `services` (capability flags) + raw profile fields
4. **Do not** filter runs with invented `--category` values
5. After Hermes/operator has real `latest_run.json` samples, we can add filters that map to **verified** site checkboxes or proven text rules

## Geo / access note (Pakistan → US directory)

NotaryCafe is a **US public directory**. From a non-US IP (e.g. Pakistan), the site often shows a security challenge (`httpStatus: 403`, “Performing security verification”) before any listing HTML.

A browser service that claims strong anti-detection still needs a **clean US exit IP** in many cases. Fingerprint spoofing ≠ “always passes from every country.”

**Practical fix:** start the browser service behind a **US residential (or good datacenter) proxy**, then re-run:

```bash
# example env for the browser service process
PROXY_HOST=...
PROXY_PORT=...
PROXY_USERNAME=...
PROXY_PASSWORD=...
```

Then:

```bash
python -m src --count 10 --states arizona --print-summary
```

Inspect `data/latest_run.json` for real phones/emails/services before designing any filter.
