#!/usr/bin/env bash
# The definition of done: rebuild everything from a clean download cache and prove it works.
#   1. pipeline end to end from a clean cache -> site/data + pipeline/report.md
#   2. pytest -q pipeline/tests
#   3. generate site/dist, confirm page counts match school, board and FSA counts, and that no string lacks French
#   4. serve site/dist on port 8078, run Playwright tests + screenshots, confirm all 11 exist
#   5. confirm /methodology/ lists every used source with licence and retrieval date
# Options: SKIP_PIPELINE=1 reuses site/data (for quick UI iterations). SLOW=1 also checks source links.
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONIOENCODING=utf-8 PYTHONUTF8=1

if [ -x .venv/Scripts/python.exe ]; then PY=.venv/Scripts/python.exe; elif [ -x .venv/bin/python ]; then PY=.venv/bin/python; else PY=${PY:-python3}; fi
PORT=${PORT:-8078}  # PORT=8079 ./check.sh when another checkout already serves 8078
START=$(date +%s)
step() { printf '\n\033[1m== %s\033[0m\n' "$*"; }

step "1/5 Pipeline from a clean cache"
if [ "${SKIP_PIPELINE:-}" = "1" ]; then
  echo "SKIP_PIPELINE=1: reusing site/data"
else
  "$PY" -m pipeline.build --clean
fi
test -s pipeline/report.md

step "2/5 Pipeline tests"
"$PY" -m pytest -q pipeline/tests

step "3/5 Generate the site"
# address search index from the National Address Register extract (rebuilds only when it or the matcher changed)
node --disable-warning=MODULE_TYPELESS_PACKAGE_JSON scripts/address-index.mjs
"$PY" site/generate.py
node scripts/share-cards.mjs
"$PY" scripts/check_counts.py
# French: every string in templates, scripts and Python has a French entry, and no page fell back to English. A string
# behind data that is still empty never renders, so missing-fr.txt alone misses it; i18n-coverage reads the sources.
if ! FR=$(node scripts/i18n-coverage.mjs); then echo "$FR"; exit 1; fi
echo "$FR" | tail -1
if [ -s site/i18n/missing-fr.txt ]; then echo "French missing for strings the build used:"; cat site/i18n/missing-fr.txt; exit 1; fi
node scripts/check-fr-numbers.mjs  # French figures use a decimal comma: "4,5 %", not "4.5 %"

step "4/5 Serve site/dist on :$PORT and run Playwright"
SERVER_PID=""
if curl -fsS "http://127.0.0.1:$PORT/build.json" >/dev/null 2>&1; then
  echo "something already serves :$PORT; checking it is this build"
  diff <(curl -fsS "http://127.0.0.1:$PORT/build.json") site/dist/build.json >/dev/null || { echo "port $PORT is serving a different build; stop it first"; exit 1; }
else
  "$PY" scripts/serve.py "$PORT" site/dist >/dev/null 2>&1 &  # serves .mjs as JavaScript, like nginx
  SERVER_PID=$!
  trap '[ -n "$SERVER_PID" ] && kill "$SERVER_PID" 2>/dev/null || true' EXIT
  for _ in $(seq 1 50); do curl -fsS "http://127.0.0.1:$PORT/build.json" >/dev/null 2>&1 && break; sleep 0.2; done
fi
# only the screenshots the tests make: evidence/brand-*.png come from the branding work and the README shows one
EVIDENCE="home-390 search-results-390 school-page-390 school-page-1280 fsa-page-390 compare-1280 map-legend-390 methodology-1280 fn-school-390 fn-school-1280 fn-list-1280"
for f in $EVIDENCE; do rm -f "evidence/$f.png"; done
BASE_URL="http://127.0.0.1:$PORT" npx playwright test
for f in $EVIDENCE; do
  test -s "evidence/$f.png" || { echo "missing evidence/$f.png"; exit 1; }
done
echo "all $(echo $EVIDENCE | wc -w) screenshots present"

step "5/5 Methodology lists every source"
"$PY" scripts/check_methodology.py

printf '\n\033[1;32mcheck.sh passed in %ss\033[0m\n' "$(( $(date +%s) - START ))"
