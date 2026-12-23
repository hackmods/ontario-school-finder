# Lessons (traps that cost time)

Read the part you're about to work on. Standards and workflows are in [PLAYBOOK.md](PLAYBOOK.md); what is open is in [HANDOFF.md](HANDOFF.md).

## Data and pipeline
- **Read a layer's fields before filtering on them.** Dufferin-Peel's `Program` column lists the
  programs a school *offers*; every row is still that school's own regular area. Filtering
  `Program='N/A'` silently dropped 56 schools. Check that rows don't overlap before you treat them as
  separate areas.
- **Boards name schools differently from the Ministry.** `pipeline/boundaries.py` expands shorthand
  (P.S., CES, CSS, CVI, DHS, St., Mt.), joins initials ("N.A." = "N A"), and ignores generic words
  (including "Separate"). Same-named schools in one board need the layer's `split` field. A
  junior/senior pair on one site (Frank Panabaker North/South) shares one area. "Holding Area at X"
  name-matches X, so a name match must sit within about 3 km of its area. Unmatched areas go to the report; never guess.
- **The raw download cache is keyed by source id, not URL.** `python -m pipeline.build` reuses
  `pipeline/cache/raw/<id>.<ext>` even after you change a layer's `url` or `where`. Delete that file
  and its entry in `pipeline/cache/manifest.json` (or run `./check.sh`, which starts from a clean cache).
- **ArcGIS layers**: query with `outSR=4326&f=geojson`; the layer's own edit date is
  `editingInfo.lastEditDate` from `<layer>?f=json`. Ask the FSA mirror for `maxAllowableOffset`, or
  it sends about 167 MB.
- **Keep map data light**: simplify in metres (EPSG:3347) relative to each area's size. Official
  areas are about 1.4 KB per school page; the province-wide layers are 129 KB + 45 KB gzipped and load only when chosen.
- **New files under `site/data` must be added to the generator's copy list** (`boards-context.json`
  was missing from `site/dist` once). Guard template number formats against `None`.
- **Don't scrape what blocks scripts**: the StatCan download site and the Ministry SIF app both wall
  automated clients. Use the APIs and files noted in DECISIONS.md.

## Map library (MapLibre)
- Since 6.x MapLibre ships ES modules (no more `maplibre-gl-csp.js`). `scripts/vendor.mjs` copies them
  into `site/static/vendor/maplibre/<version>/`, and the library loads its shared chunk and worker from
  that same folder. The version-named folder is what stops a browser from mixing two versions.
- To upgrade: `npm i -D -E maplibre-gl@<version>`, then `npm run vendor` (it removes the old folder),
  then set `LIB` in `site/static/js/maps.js` to the new folder. `site/generate.py` stops the build if
  `LIB` and the vendored folder disagree.
- Modules need a JavaScript content type. nginx gets `mjs` from the Dockerfile `types`, and local tests
  serve the site with `scripts/serve.py`. Python's own `http.server` sends `.mjs` as text/plain, so
  the map silently doesn't load.

## Tooling on Windows
- Shell edits (`node -e`, heredocs, `sed`) strip `\` and `$`: regexes and template literals came out broken
  four times. Use a real file editor for those. On 2026-12-08 `\b` in a `compare.js` regex was saved as a backspace
  character, so Compare said "None listed" everywhere while every test passed; in Git Bash,
  `grep -l "$(printf '[\001-\010]')" site/static/js/*.js` finds such characters (`grep -P` doesn't work there).
- Never pipe Python into `python -` from a heredoc: it hangs. Write a script file, and run it with `PYTHONPATH=.`
  from the repo root if it imports `pipeline`.
- Worktrees: copy `site/data` and `pipeline/cache` in, use the main checkout's `.venv` by absolute path, and run
  `npm ci` in the worktree (a few seconds). Don't junction `node_modules` to the main checkout:
  `git worktree remove --force` can empty a junction's target. If one exists, run `cmd //c rmdir <worktree>\node_modules`
  first, and move the shell out of the folder, or the delete fails with "Permission denied".
- The desktop app's browser preview reads `~/Projects/.claude/launch.json`, not the worktree's: add a temporary entry
  there (with `cwd` set to the worktree) and remove it afterwards.
- Playwright against another port: `BASE_URL=http://127.0.0.1:<port> npx playwright test`.

## Git and PRs
- Squash-merging a PR and deleting its branch auto-closes any PR stacked on that branch. Retarget the
  stacked PR to `main` first.
- `git cherry-pick -X theirs` silently dropped a template global once. After any replay, diff the
  shared lines by hand.

## Deploying
- There is no staging. Deploy only what is level with `origin/main`. A stale checkout would roll production back.
- **Several sessions share the main checkout (2026-12-09).** One session's `publish.sh` packed `site/dist` while
  another's `generate.py` was rewriting it (publish stopped at a missing `build.json`, nothing shipped); a second try
  was refused with "app is currently in a building process" because a third session was deploying a newer main. So:
  - before deploying, look for other `generate.py`, `check.sh`, `publish.sh` or `pipeline.build` processes and for
    new merges to `origin/main`;
  - deploy from a clean detached worktree at `origin/main` (copy `pipeline/cache`, `npm ci`, run the main checkout's
    `.venv` by absolute path, then the steps in `scripts/publish.sh`), not from a checkout others build in;
  - after a deploy, if `build.json` shows a time that isn't yours, diff a few live JS/CSS files against your
    `site/dist` (strip `\r` first) to see whose build is live, and never redeploy an older main over a newer one.
- **Caching (fixed 2026-11-26).** Before this, only each page's entry script had a `?v=`. The modules it
  imports (`./lib.js`, `./search.js`) and the data it fetched were cached for an hour, and the map
  library for 30 days, so after a deploy returning visitors could run new pages on old code or data.
  Now:
  - every script shares one version (a hash of all scripts plus the vendored map library);
  - `generate.py`'s `version_scripts` writes it into every import and vendor URL;
  - `/data/` fetches go through `lib.js`'s `dataUrl()` with the page's `<html data-v>`;
  - nginx keeps anything with `?v=` for a year and rechecks pages on every visit (`no-cache`, a 304 when unchanged).
  New code that fetches `/data/` or adds a script must keep this: the Playwright test
  "every script, map library, data and picture request is versioned" fails otherwise.
- Test the real nginx config locally before changing it: run `nginx:1.27-alpine` in Docker with
  `deploy/nginx.conf`, `deploy/security-headers.conf` and `site/dist` mounted (and an empty
  `default.conf`), then `nginx -t`, `curl -I` the headers, and run Playwright against it.
- `CONTACT_EMAIL` is a Windows *user* environment variable. A shell started before it was set doesn't
  see it, and the agent's Git Bash didn't. Without it, the site silently ships with no contact address. Read it with
  `powershell -NoProfile -c "[Environment]::GetEnvironmentVariable('CONTACT_EMAIL','User')"` and pass
  it to `site/generate.py` (or use `scripts/publish.sh`).
- Before building in the main checkout, copy any new raw cache files from your worktree
  (`pipeline/cache/raw/bdy-*` for boundaries) or let the pipeline download them.
- After `./deploy.sh ontario-schools` the old container answers for about 20 seconds. Check
  `/build.json` again before calling it a failure.
- The build rewrites `pipeline/report.md` (timestamps). Restore it afterwards so the main checkout stays clean.

## UI
- The header overflowed at 921–1000 px after the logo change. Below 1080 px the search box becomes a
  nav icon; below 820 px the nav becomes a menu.
- "Use my location" error 1 means the OS, browser or in-app browser blocked it as often as a real
  "no". The message offers the postal-code search instead.
- Long chart series are drawn twice (phone and wide); exactly one is visible, picked by chart width.
