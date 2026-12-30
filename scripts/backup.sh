#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

STAMP=$(date -u +%Y%m%dT%H%M%SZ)
mkdir -p backups

python - "$STAMP" << 'PY'
import sqlite3, sys
from pathlib import Path

stamp = sys.argv[1]
src_path = Path("data/app.sqlite3")
if not src_path.exists():
    raise SystemExit(f"missing database: {src_path}")

src = sqlite3.connect(str(src_path))
dst = sqlite3.connect(f"backups/app-{stamp}.sqlite3")
src.backup(dst)
dst.close()
src.close()
print(f"backup: backups/app-{stamp}.sqlite3")
PY

if [ -d data/attachments ]; then
  tar czf "backups/attachments-${STAMP}.tgz" -C data attachments
  echo "backup: backups/attachments-${STAMP}.tgz"
fi

