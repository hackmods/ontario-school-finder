"""Register the tracked postsecondary pilot snapshots in the public methodology.

These sources are maintained separately from the main school pipeline. Register them
during generation so a cached school build receives the same source and licence
metadata as a full refresh.
"""
from __future__ import annotations

import json
from pathlib import Path

from pipeline import ps_labour, ps_labour_trades
from pipeline.sources import OGL_CA, OGL_ON, STATCAN

TRACKED = Path(__file__).resolve().parent / "post-secondary"
RETRIEVED = "2026-12-18"
ESDC = "Employment and Social Development Canada"
MCU = "Ontario Ministry of Colleges and Universities"
STUDY = "https://www150.statcan.gc.ca/n1/pub/36-28-0001/2024007/article/00001-eng.htm"
INDIGENOUS = "https://data.ontario.ca/dataset/indigenous-institute-programs-for-in-demand-careers"
CAREER_COLLEGE = "https://data.ontario.ca/dataset/private-career-colleges-pcc-key-performance-indicators"


def _dataset(brief_no, title, publisher, landing, used_for, licence, cadence=None, historical=False):
    return {
        "brief_no": brief_no, "title": title, "publisher": publisher, "landing": landing,
        "used_for": used_for, "status": "used", "licence_status": "open",
        "cadence": cadence, "licence": licence[0], "licence_url": licence[1],
        "historical": historical,
    }


def _resource(source_id, key, dataset, url, year, published, note, retrieved=RETRIEVED):
    return {
        "source_id": source_id, "dataset": key, "brief_no": dataset["brief_no"],
        "title": dataset["title"], "publisher": dataset["publisher"],
        "url": url, "landing": dataset["landing"],
        "licence": dataset["licence"], "licence_url": dataset["licence_url"],
        "licence_status": dataset["licence_status"], "retrieved": retrieved,
        "year": year, "release": None, "published": published, "saved": None,
        "historical": dataset["historical"], "note": note, "downloaded": True,
    }


def _register(meta, sources, key, dataset, source_id, url, year, published, note, retrieved=RETRIEVED):
    old = meta["datasets"].get(key)
    if old is not None and old != dataset:
        raise ValueError(f"Conflicting supplementary source registry: {key}")
    meta["datasets"][key] = dataset
    if source_id in sources and sources[source_id] != _resource(source_id, key, dataset, url, year, published, note, retrieved):
        raise ValueError(f"Conflicting supplementary resource: {source_id}")
    sources[source_id] = _resource(source_id, key, dataset, url, year, published, note, retrieved)


def augment(meta, sources):
    labour = ps_labour.load()
    descriptions = [
        ("wages", 47, "ESDC occupational wages", "Hourly wage ranges by NOC 2021 occupation and Ontario economic region, with Canada and Ontario context.", "Yearly"),
        ("outlook", 48, "ESDC three-year employment outlooks", "Published regional and Ontario three-year employment ratings for the NOC 2021 occupations on this site.", "Yearly"),
        ("cops", 49, "Canadian Occupational Projection System", "National ten-year job opening and job seeker projections for the NOC 2021 occupations on this site.", None),
    ]
    for slug, number, title, note, cadence in descriptions:
        record = labour["sources"][slug]
        key = "esdc_" + slug
        ds = _dataset(number, title, ESDC, record["url"], note, OGL_CA, cadence)
        _register(meta, sources, key, ds, "esdc-" + slug, record["download"], record["period"],
                  record["release"], note, record["retrieved"])

    history = ps_labour_trades.load()
    key = "statcan_rais"
    ds = meta["datasets"].get(key)
    if ds is None:
        raise ValueError("RAIS source is missing from the main pipeline registry")
    # Preserve legacy period and source IDs, since the older guide refers to them.
    for record in history["sources"]:
        source_id = record["id"] + "-history"
        sources[source_id] = _resource(
            source_id, key, ds, record["url"],
            f"{history['years'][0]}-{history['years'][-1]}", None,
            "Six-year Ontario history by major trade group. Counts of records, randomly rounded.",
            record["retrieved"],
        )

    study_note = "Observed field-to-occupation associations among Canadian college and CEGEP graduates aged 25 to 34 who worked during the 2021 census reference week."
    ds = _dataset(50, "Most prevalent jobs of young college and CEGEP certificate and diploma graduates by detailed field of study",
                  "Statistics Canada", STUDY, study_note, STATCAN, historical=True)
    _register(meta, sources, "statcan_field_occupation", ds, "statcan-field-occupation", STUDY,
              "2021", "2024-07-24", study_note)

    sectors = json.loads((TRACKED / "sector-history.json").read_text(encoding="utf-8"))
    indie_note = "Program subset identified for in-demand careers by Indigenous Institutes. Current offerings require provider confirmation."
    ds = _dataset(51, "Indigenous Institute Programs for In-Demand Careers", MCU,
                  INDIGENOUS, indie_note, OGL_ON, "As required")
    _register(meta, sources, "indigenous_in_demand", ds, "indigenous-in-demand", sectors["sources"][0],
              None, "2026-03-31", indie_note, sectors["retrieved"])
    career_note = "Historical 2023 career college campus reporting and sector-wide KPI context. Current registration and identity require independent confirmation."
    ds = _dataset(52, "Career college key performance indicators", MCU,
                  CAREER_COLLEGE, career_note, OGL_ON, "Yearly", historical=True)
    _register(meta, sources, "career_college_kpi", ds, "career-college-kpi", sectors["sources"][1],
              str(sectors["year"]), "2025-12-03", career_note, sectors["retrieved"])
