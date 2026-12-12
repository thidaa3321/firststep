#!/usr/bin/env bash
# Run before every push: secrets, tests, known-vulnerability scan.
# Note: the tests reset the demo data, so do not run this in the middle of a demo.
set -euo pipefail
cd "$(dirname "$0")/.."

py=${PYTHON:-}
for candidate in .venv/Scripts/python .venv/bin/python mvp/.venv/Scripts/python mvp/.venv/bin/python; do
  if [ -z "$py" ] && [ -x "$candidate" ]; then py="$PWD/$candidate"; fi
done
if [ -z "$py" ]; then
  echo "No .venv. Run: python -m venv .venv, then pip install -r mvp/requirements-dev.txt inside it"
  exit 1
fi

echo "== no secret files in git"
bad=$(git ls-files --cached --others --exclude-standard | grep -E '(^|/)(\.env(\..*)?|.*\.pem|.*\.key)$' | grep -vE '(^|/)\.env\.example$' || true)
if [ -n "$bad" ]; then echo "Secret files not ignored:"; echo "$bad"; exit 1; fi
if git grep -nI --untracked -e '-----BEGIN [A-Z ]*PRIVATE KEY-----' -- . ':!scripts/check.sh'; then
  echo "Private key found in files above"; exit 1
fi
if git grep -nIE --untracked -e 'camdx_[A-Za-z0-9_-]{20,}' -- . ':!scripts/check.sh'; then
  echo "CamDX token found in files above. Tokens belong in mvp/.env only"; exit 1
fi

echo "== tests"
(cd mvp && "$py" -m pytest -q)

echo "== vulnerability scan"
"$py" -m pip_audit -r mvp/requirements.txt

echo "All checks passed"
