#!/usr/bin/env bash
# Creates .env with random passwords. Never overwrites an existing one.
set -euo pipefail
cd "$(dirname "$0")/.."
if [ -e .env ]; then
  echo ".env already exists, left unchanged"
  exit 0
fi
random() { python -c 'import secrets; print(secrets.token_hex(24))' | tr -d '\r'; }
postgres=$(random)
redis=$(random)
printf 'POSTGRES_PASSWORD=%s\nREDIS_PASSWORD=%s\n' "$postgres" "$redis" > .env
echo "Wrote .env"
