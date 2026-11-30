#!/usr/bin/env bash
set -uo pipefail

cd "$(dirname "$0")/.."

LOG_FILE="scripts/vector_db_reset.log"
LOCK_FILE="scripts/reset_vector_db.lock"

if [ ! -f ".env" ]; then
    echo "[$(date '+%F %T')] Missing .env file" >> "$LOG_FILE"
    exit 1
fi

if [ -f "$LOCK_FILE" ]; then
    echo "[$(date '+%F %T')] Skipped: previous run still in progress" >> "$LOG_FILE"
    exit 1
fi
touch "$LOCK_FILE"
trap 'rm -f "$LOCK_FILE"' EXIT

set -a
source .env
set +a

echo "[$(date '+%F %T')] Starting vector DB reset" >> "$LOG_FILE"
if .venv/bin/python scripts/build_vector_db.py --reset >> "$LOG_FILE" 2>&1; then
    echo "[$(date '+%F %T')] Done" >> "$LOG_FILE"
else
    echo "[$(date '+%F %T')] FAILED with exit code $?" >> "$LOG_FILE"
    exit 1
fi
