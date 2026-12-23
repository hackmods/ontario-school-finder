#!/usr/bin/env bash
# Rebuild the pages from the current site/data and deploy them.
# The public contact address comes from your environment, so it never lives in the repo:
#   CONTACT_EMAIL=you@example.org bash scripts/publish.sh
# (or set CONTACT_EMAIL once in your user environment and just run bash scripts/publish.sh)
#
# After the deploy this waits until the live site shows the new build (a deploy can exit 0 after deploying
# nothing), then tells search engines about pages that are new (IndexNow). INDEXNOW=off skips that step;
# INDEXNOW=all sends every page (use after a data refresh).
set -euo pipefail
cd "$(dirname "$0")/.."
if [ -x .venv/Scripts/python.exe ]; then PY=.venv/Scripts/python.exe; else PY=.venv/bin/python; fi
SITE="${SITE_URL:-https://ontarioschoolfinder.ca}"
if [ -z "${CONTACT_EMAIL:-}" ]; then echo "Note: CONTACT_EMAIL is not set, so the site will show no contact address."; fi
node --disable-warning=MODULE_TYPELESS_PACKAGE_JSON scripts/address-index.mjs  # address search index (skips when current)
PYTHONIOENCODING=utf-8 "$PY" site/generate.py
node scripts/share-cards.mjs
"$PY" scripts/check_counts.py
BEFORE="$(mktemp)"
node scripts/indexnow.mjs --snapshot "$BEFORE" || : > "$BEFORE"  # every live page, so IndexNow sends only new ones
./deploy.sh "${APP:-ontario-schools}"
want="$(cat site/dist/build.json)"
echo "Waiting for the live site to show this build..."
live=""
for _ in $(seq 1 36); do
  live="$(curl -fsS -m 20 "$SITE/build.json?t=$(date +%s)" || true)"
  [ "$live" = "$want" ] && break
  sleep 10
done
if [ "$live" != "$want" ]; then
  echo "NOT PUBLISHED: $SITE/build.json still shows another build after 6 minutes."
  echo "Check 'caprover list' (the sign-in expires) and the deploy output above."
  exit 1
fi
echo "Published. Contact address on the site: ${CONTACT_EMAIL:-none}"
# keep the last three releases (about 150 MB each) for scripts/rollback.sh
stamp="$(printf '%s' "$want" | sed -n 's/.*"built": *"\([^"]*\)".*/\1/p' | tr ':' '-')"
if [ -f releases/pending.tar ] && [ -n "$stamp" ]; then
  mv -f releases/pending.tar "releases/$stamp.tar"
  ls -1 releases/20*.tar | sort -r | tail -n +4 | while read -r old; do rm -f "$old"; done
  echo "Kept as releases/$stamp.tar (bash scripts/rollback.sh lists what you can go back to)."
fi
case "${INDEXNOW:-new}" in
  off) echo "IndexNow skipped." ;;
  all) node scripts/indexnow.mjs --all || echo "IndexNow failed (the site is published; run it again later)." ;;
  *) node scripts/indexnow.mjs --before "$BEFORE" || echo "IndexNow failed (the site is published; run it again later)." ;;
esac
rm -f "$BEFORE"
