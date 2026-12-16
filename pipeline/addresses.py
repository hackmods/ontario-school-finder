"""Statistics Canada's National Address Register (NAR): every Ontario civic address with a point for its building,
for the site's address search.

    python -m pipeline.addresses        # download (once) and extract Ontario; pipeline.build runs it too

The release zip is about 1.7 GB, so it lives in ``pipeline/cache/nar/`` and not in the raw cache: ``--clean`` keeps it,
like the geocode cache. Ontario's rows (province code 35) are joined to their building points and written to
``pipeline/cache/nar/ontario-<release>.tsv``; ``node scripts/address-index.mjs`` turns that file into the small JSON
files the browser reads (site/addresses/), with the same matching code the browser runs (site/static/js/address.js).
"""
from __future__ import annotations

import csv
import io
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import requests

from . import config, fetch, sources
from .fetch import SourceUnavailable

RES = sources.NAR_RESOURCE
PROVINCE = "35"  # Ontario
COLUMNS = ["civic", "sfx", "street", "type", "dir", "csd", "mun", "postal", "lat", "lon"]


def folder() -> Path:
    return config.CACHE / "nar"


def zip_path() -> Path:
    return folder() / f"{RES['release']}.zip"


def tsv_path() -> Path:
    return folder() / f"ontario-{RES['release']}.tsv"


def _sidecar() -> Path:
    return folder() / f"{RES['release']}.json"


def download(log=print) -> Path:
    """Stream the release zip to disk (once). Statistics Canada's pages sit behind a browser check, but the files
    themselves download; a check page instead of a zip stops here rather than being parsed."""
    path = zip_path()
    if path.exists() and path.stat().st_size > 0:
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(".part")
    log(f"downloading {RES['url']} (about 1.7 GB)")
    try:
        with fetch.session().get(RES["url"], stream=True, timeout=config.TIMEOUT) as resp:
            if resp.status_code != 200 or "html" in resp.headers.get("content-type", "").lower():
                raise SourceUnavailable(f"{RES['id']}: HTTP {resp.status_code} ({resp.headers.get('content-type')}) from {RES['url']}. "
                                        "If it is a browser check, download the zip by hand into " + str(path))
            with part.open("wb") as f:
                for chunk in resp.iter_content(1 << 20):
                    f.write(chunk)
            meta = {"url": RES["url"], "retrieved": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "etag": resp.headers.get("ETag"), "last_modified": resp.headers.get("Last-Modified")}
    except requests.RequestException as e:
        raise SourceUnavailable(f"{RES['id']}: could not download {RES['url']}: {e}") from e
    with part.open("rb") as f:
        if f.read(2) != b"PK":
            part.unlink()
            raise SourceUnavailable(f"{RES['id']}: expected a .zip file from {RES['url']}.")
    part.replace(path)
    meta["bytes"] = path.stat().st_size
    _sidecar().write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return path


def _rows(z: zipfile.ZipFile, member: str):
    with z.open(member) as raw:
        yield from csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8-sig", newline=""))


def extract(zpath: Path, out: Path, province: str = PROVINCE, log=print) -> dict:
    """Join a province's addresses to their building points and write one TSV row per address that has a point.

    A location's point is the representative point of its building footprint (inside the building) when the register
    has one, else the centre of the building's geometry. Addresses with neither are counted and left out."""
    stats = {"locations": 0, "located": 0, "addresses": 0, "written": 0, "no_point": 0}
    point: dict[str, tuple[str, str]] = {}
    with zipfile.ZipFile(zpath) as z:
        names = z.namelist()
        locs = sorted(n for n in names if n.split("/")[-1].startswith(f"Location_{province}") and n.endswith(".csv"))
        addrs = sorted(n for n in names if n.split("/")[-1].startswith(f"Address_{province}") and n.endswith(".csv"))
        if not locs or not addrs:
            raise SourceUnavailable(f"{RES['id']}: no Location_{province} / Address_{province} files in {zpath.name}; the release layout changed.")
        for m in locs:
            log(f"reading {m}")
            for r in _rows(z, m):
                stats["locations"] += 1
                lat, lon = r.get("BF_REPPOINT_LATITUDE"), r.get("BF_REPPOINT_LONGITUDE")
                if not (lat and lon):
                    lat, lon = r.get("BG_LATITUDE"), r.get("BG_LONGITUDE")
                if lat and lon:
                    point[r["LOC_GUID"]] = (f"{float(lat):.6f}", f"{float(lon):.6f}")
                    stats["located"] += 1
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp = out.with_suffix(".tmp")
        with tmp.open("w", encoding="utf-8", newline="\n") as f:
            f.write("\t".join(COLUMNS) + "\n")
            for m in addrs:
                log(f"reading {m}")
                for r in _rows(z, m):
                    stats["addresses"] += 1
                    p = point.get(r["LOC_GUID"])
                    if not p or not r.get("CIVIC_NO") or not r.get("OFFICIAL_STREET_NAME"):
                        stats["no_point"] += 1
                        continue
                    row = [r["CIVIC_NO"], r.get("CIVIC_NO_SUFFIX", ""), r["OFFICIAL_STREET_NAME"], r.get("OFFICIAL_STREET_TYPE", ""),
                           r.get("OFFICIAL_STREET_DIR", ""), r.get("CSD_ENG_NAME", ""), r.get("MAIL_MUN_NAME", ""),
                           r.get("MAIL_POSTAL_CODE", ""), *p]
                    f.write("\t".join(x.replace("\t", " ").strip() for x in row) + "\n")
                    stats["written"] += 1
        tmp.replace(out)
    return stats


def prepare(log=print) -> dict:
    """Make sure the Ontario extract exists and record the release in the manifest (which ``--clean`` empties)."""
    zpath = download(log)
    out = tsv_path()
    stats_path = out.with_suffix(".stats.json")
    if not out.exists() or out.stat().st_mtime < zpath.stat().st_mtime:
        stats = extract(zpath, out, log=log)
        stats_path.write_text(json.dumps(stats, indent=2), encoding="utf-8")
    stats = json.loads(stats_path.read_text(encoding="utf-8")) if stats_path.exists() else {}
    side = json.loads(_sidecar().read_text(encoding="utf-8")) if _sidecar().exists() else {}
    retrieved = side.get("retrieved") or datetime.fromtimestamp(zpath.stat().st_mtime, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    m = fetch._load_manifest()
    m[RES["id"]] = {"url": RES["url"], "note": "", "file": zpath.name, "bytes": zpath.stat().st_size, "retrieved": retrieved,
                    **{k: side[k] for k in ("etag", "last_modified") if side.get(k)}}
    fetch._save_manifest(m)
    return stats


if __name__ == "__main__":
    print(json.dumps(prepare(), indent=2))
