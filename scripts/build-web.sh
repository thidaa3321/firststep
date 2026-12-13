#!/usr/bin/env bash
# Builds the public web demo (browser-only mode) for Vercel into mvp/build/firststeps-demo/.
# Only the browser files: no server code, no keys, no .env. Deploy with:
#   bash scripts/deploy-web.sh
set -euo pipefail
cd "$(dirname "$0")/../mvp"
out=build/firststeps-demo
mkdir -p "$out"
find "$out" -mindepth 1 -maxdepth 1 ! -name .vercel -exec rm -rf {} +
cp -r app/static/. "$out/"
# Switch the public copy to browser-only mode.
for f in demo.js portal.js; do
  sed -i 's|^const WEB = false;.*$|const WEB = true;  // public web copy (scripts/build-web.sh)|' "$out/$f"
  grep -q '^const WEB = true;' "$out/$f" || { echo "web switch not set in $f" >&2; exit 1; }
done
sed -i 's|^  const SESSION_ONLY = false;$|  const SESSION_ONLY = true;|' "$out/mock.js"
grep -q '^  const SESSION_ONLY = true;' "$out/mock.js" || { echo "session switch not set in mock.js" >&2; exit 1; }
# Sign-in QR codes for the website (no server to make them): same library and style as the server.
mkdir -p "$out/qr"
../.venv/Scripts/python - "$out/qr" <<'PY'
import sys, uuid
import segno
for i in range(12):
    code = segno.make(f"firststeps-simulated-camdigikey:{uuid.uuid4()}", error="m")
    svg = code.svg_inline(scale=5, border=2, dark="#183d30", light="#ffffff")
    with open(f"{sys.argv[1]}/qr-{i}.svg", "w", encoding="utf-8") as f:
        f.write(svg.replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ', 1))
PY
# One screen: the portal is the home page. No exchange log screen.
cp "$out/portal.html" "$out/index.html"
rm -f "$out/demo.js" "$out/demo.css"
# Refuse to publish anything that looks like a secret.
if [ -f .env ]; then
  token=$(grep -E '^CAMDX_TOKEN=' .env | cut -d= -f2- | tr -d '"\r' || true)
  if [ -n "$token" ] && grep -rqF "$token" "$out"; then echo "sandbox token found in $out" >&2; exit 1; fi
fi
if grep -rqE 'BEGIN [A-Z ]*PRIVATE KEY' "$out"; then echo "private key found in $out" >&2; exit 1; fi
echo "built $out ($(find "$out" -type f ! -path '*/.vercel/*' | wc -l) files)"
