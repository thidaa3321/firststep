#!/usr/bin/env bash
# Builds the public website and deploys it to Vercel production (firststeps-demo.vercel.app).
# Deploys from a copy outside this git repo: inside it, the Vercel CLI sends the last commit's
# author, who is not a member of the Vercel account, and Vercel blocks the deploy
# (TEAM_ACCESS_REQUIRED). Needs `npx vercel login` once on this machine.
set -euo pipefail
cd "$(dirname "$0")/.."
bash scripts/build-web.sh
copy="$(mktemp -d)/firststeps-demo"
mkdir -p "$copy"
cp -r mvp/build/firststeps-demo/. "$copy/"
cd "$copy"
if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then echo "copy is inside a git repo" >&2; exit 1; fi
npx --yes vercel@latest deploy --prod --yes < /dev/null
