#!/usr/bin/env bash
# Run every gate for fmail. Usage: ./scripts/verify.sh [extra pytest args]
set -euo pipefail
cd "$(dirname "$0")/.."

echo "== typecheck =="
npx tsc --noEmit

echo "== build =="
npm run build --silent

echo "== vitest =="
npx vitest run --reporter=dot

echo "== pytest =="
pytest -q "$@"
