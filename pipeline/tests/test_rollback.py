"""scripts/rollback.sh against a pretend site: a stand-in `caprover` copies the archive's build.json to a local server."""
import functools
import http.server
import json
import os
import shutil
import subprocess
import tarfile
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
BASH = shutil.which("bash")
pytestmark = pytest.mark.skipif(not BASH or "system32" in BASH.lower() or not shutil.which("xz"), reason="needs bash (not WSL's) and xz")
OLD, NEW = "2026-12-20T10:00:00", "2026-12-22T11:30:00"


@pytest.fixture
def site(tmp_path):
    repo, live, tools = tmp_path / "repo", tmp_path / "live", tmp_path / "bin"
    for d in (repo / "scripts", repo / "releases", live, tools):
        d.mkdir(parents=True)
    shutil.copy2(ROOT / "scripts" / "rollback.sh", repo / "scripts" / "rollback.sh")
    for stamp in (OLD, NEW):
        d = tmp_path / stamp.replace(":", "-")
        d.mkdir()
        (d / "build.json").write_text(json.dumps({"built": stamp, "pages": 3}), encoding="utf-8")
        with tarfile.open(d / "site.tar.xz", "w:xz") as t:
            t.add(d / "build.json", "./build.json")
        with tarfile.open(repo / "releases" / f"{stamp.replace(':', '-')}.tar", "w") as t:
            t.add(d / "site.tar.xz", "site.tar.xz")
    (live / "build.json").write_text(json.dumps({"built": NEW}), encoding="utf-8")
    # the last argument is the archive; "deploying" it is unpacking its build.json into the pretend site
    (tools / "caprover").write_text('#!/usr/bin/env bash\necho "$@" >> "$LIVE/calls"\n[ -n "${REFUSE:-}" ] && exit 0\n'
                                    'tar -xOf "${@: -1}" site.tar.xz | xz -dc | tar -xOf - ./build.json > "$LIVE/build.json"\n', encoding="utf-8", newline="\n")
    (tools / "caprover").chmod(0o755)
    quiet = type("Quiet", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *a: None})
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(quiet, directory=str(live)))
    threading.Thread(target=server.serve_forever, daemon=True).start()

    def run(*args, **env):
        e = {**os.environ, "SITE_URL": f"http://127.0.0.1:{server.server_port}", "LIVE": live.as_posix(), "PATH": str(tools) + os.pathsep + os.environ["PATH"], "PAUSE": "0", "TRIES": "3", **env}
        return subprocess.run([BASH, "scripts/rollback.sh", *args], cwd=repo, env=e, capture_output=True, text=True, encoding="utf-8", timeout=60)

    run.repo, run.live = repo, live
    yield run
    server.shutdown()


def test_the_list_marks_the_live_release(site):
    out = site().stdout.splitlines()
    assert out == [OLD.replace(":", "-"), NEW.replace(":", "-") + "  (live now)"]


def test_going_back_sends_the_archive_and_waits_for_it(site):
    r = site(OLD)
    assert r.returncode == 0 and f"shows the build from {OLD}" in r.stdout, r.stdout + r.stderr
    assert json.loads((site.live / "build.json").read_text())["built"] == OLD
    assert "-a ontario-schools" in (site.live / "calls").read_text()


def test_a_refused_deploy_is_not_called_done(site):
    r = site(OLD, REFUSE="1")
    assert r.returncode == 1 and "NOT DONE" in r.stdout


def test_a_dry_run_and_a_wrong_or_missing_archive_send_nothing(site):
    assert "Nothing was sent (DRY=1)" in site(OLD, DRY="1").stdout
    shutil.copy2(site.repo / "releases" / f"{OLD.replace(':', '-')}.tar", site.repo / "releases" / "2026-12-21T00-00-00.tar")
    wrong = site("2026-12-21T00-00-00")
    assert wrong.returncode == 1 and "Nothing was sent" in wrong.stdout
    (site.repo / "releases" / "2026-12-21T00-00-01.tar").write_bytes(b"cut short")
    assert site("2026-12-21T00-00-01").returncode == 1
    assert site("2020-01-01T00-00-00").returncode == 1
    assert not (site.live / "calls").exists()
