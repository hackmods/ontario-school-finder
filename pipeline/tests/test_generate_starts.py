"""scripts/publish.sh and check.sh run `python site/generate.py`, which starts with only site/ on Python's path. The tests
and scripts/sample-build.py add the repo folder themselves, so an import in the wrong order can pass there and stop a publish."""
import os
import subprocess
import sys
from pathlib import Path

SITE = Path(__file__).resolve().parents[2] / "site"


def test_the_generator_loads_the_way_a_publish_runs_it(tmp_path):
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    code = f"import sys; sys.path[0] = {str(SITE)!r}; import generate; print('loaded')"
    r = subprocess.run([sys.executable, "-c", code], cwd=tmp_path, env=env, capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert r.returncode == 0 and "loaded" in r.stdout, r.stderr[-1500:]
