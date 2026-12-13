#!/usr/bin/env bash
# Scheduled collector runner (Linux VPS / Hermes host)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [[ ! -x .venv/bin/python ]]; then
  python3 -m venv .venv
  .venv/bin/pip install -r requirements.txt
fi

BROWSER_URL="${BROWSER_BASE_URL:-http://127.0.0.1:9377}"
if ! curl -fsS "${BROWSER_URL}/health" >/dev/null; then
  echo "Browser service not running at ${BROWSER_URL}" >&2
  exit 1
fi

exec .venv/bin/python -m src "$@"
