#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

export DATABASE_URL="sqlite://$(pwd)/data/e2e.sqlite3"
export FLAXON_DEBUG=1
export FLAXON_SECRET_KEY="e2e-secret-key-0123456789abcdef0123456789abcdef"
export INBOUND_WEBHOOK_SECRET="e2e-webhook-secret"
export MAIL_HOST=""
export MAIL_ALLOW_CONSOLE=1

mkdir -p data
rm -f data/e2e.sqlite3
python management.py migrate >/dev/null

exec uvicorn app:app --host 127.0.0.1 --port 8010
