#!/usr/bin/env bash
# Run before every push: secrets, tests, lint, build, known-vulnerability scan.
set -euo pipefail
cd "$(dirname "$0")/.."

if [ -x .venv/Scripts/python ]; then py=.venv/Scripts/python
elif [ -x .venv/bin/python ]; then py=.venv/bin/python
else
  echo "No .venv. Run: python -m venv .venv, then pip install -r requirements-dev.txt inside it"
  exit 1
fi

echo "== no secret files in git"
bad=$(git ls-files --cached --others --exclude-standard | grep -E '(^|/)(\.env(\..*)?|.*\.pem|.*\.key)$' | grep -v '\.env\.example$' || true)
if [ -n "$bad" ]; then echo "Secret files not ignored:"; echo "$bad"; exit 1; fi
if git grep -nI --untracked -e '-----BEGIN [A-Z ]*PRIVATE KEY-----' -- . ':!scripts/check.sh'; then
  echo "Private key found in files above"; exit 1
fi

echo "== python tests"
"$py" -m pytest -q

echo "== MVP tests"
(cd mvp && "../$py" -m pytest -q)

echo "== python vulnerability scan"
"$py" -m pip_audit -r requirements.txt
"$py" -m pip_audit -r mvp/requirements.txt

echo "== web lint, build, vulnerability scan"
(cd web && npm run lint && NEXT_TELEMETRY_DISABLED=1 npm run build && npm audit --audit-level=high)

echo "All checks passed"
