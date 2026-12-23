#!/usr/bin/env bash
# Put an earlier release back on the live site, without rebuilding anything (about 5 minutes).
#   bash scripts/rollback.sh                       lists the releases kept on this machine
#   bash scripts/rollback.sh 2026-12-22T23-47-55   sends that one, then waits until the live site shows it
# scripts/publish.sh keeps the last three it published, in releases/. DRY=1 checks the archive and sends nothing.
set -euo pipefail
cd "$(dirname "$0")/.."
SITE="${SITE_URL:-https://ontarioschoolfinder.ca}"; MACHINE="${MACHINE:-captain-01}"; APP="${APP:-ontario-schools}"
built() { sed -n 's/.*"built": *"\([^"]*\)".*/\1/p' | head -1; }
live() { curl -fsS -m 20 "$SITE/build.json?t=$(date +%s)" 2>/dev/null | built || true; }
want="${1:-}"
if [ -z "$want" ]; then
  now="$(live | tr ':' '-')"; found=0
  for f in releases/20*.tar; do
    [ -f "$f" ] || continue
    found=1; name="$(basename "$f" .tar)"
    if [ "$name" = "$now" ]; then echo "$name  (live now)"; else echo "$name"; fi
  done
  if [ "$found" = 0 ]; then echo "No release is kept here yet. scripts/publish.sh keeps the ones it publishes from this machine."; fi
  exit 0
fi
want="${want%.tar}"; want="${want//:/-}"; tar="releases/$want.tar"
if [ ! -f "$tar" ]; then echo "There is no $tar. Run this without a date to see the list."; exit 1; fi
# the date in the archive must be the one asked for, and the archive must be whole
inside="$(tar -xOf "$tar" site.tar.xz | xz -dc | tar -xOf - ./build.json | built || true)"
if [ "${inside//:/-}" != "$want" ]; then echo "$tar holds the build from '${inside:-nothing readable}', not $want. Nothing was sent."; exit 1; fi
if [ "${DRY:-0}" = 1 ]; then echo "$tar is whole and holds the build from $inside. Nothing was sent (DRY=1)."; exit 0; fi
caprover deploy -n "$MACHINE" -a "$APP" -t "./$tar"
echo "Waiting for the live site to show the build from $inside..."
for _ in $(seq 1 "${TRIES:-36}"); do
  if [ "$(live)" = "$inside" ]; then echo "Done: $SITE shows the build from $inside."; exit 0; fi
  sleep "${PAUSE:-10}"
done
echo "NOT DONE: $SITE still shows another build. Check 'caprover list' (the sign-in expires) and the output above."
exit 1
