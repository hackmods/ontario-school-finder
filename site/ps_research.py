"""Research views built from the same validated snapshots as institution profiles."""
from collections import Counter, defaultdict
import csv
from io import StringIO
import json
from pathlib import Path
from urllib.parse import quote

from i18n import _
from pipeline.ps_detail import CIP_SERIES
import i18n

ROOT = "/postsecondary/research/"
BASE = "/postsecondary/"
SECTORS = ("college", "university")
# Same postal-prefix regions as the site's Areas directory.
POSTAL_REGIONS = {"K": "Eastern Ontario", "L": "Central Ontario", "M": "Toronto",
                  "N": "Southwestern Ontario", "P": "Northern Ontario"}
CSV_FIELDS = (
    "schema_version", "measure", "sector", "geography", "institution_id", "period",
    "cohort", "population", "dimension", "dimension_label", "unit", "value", "ontario_reference",
    "missing_reason", "numerator", "denominator", "sample_count", "source_id", "source_url",
    "source_version", "retrieved", "licence", "licence_url",
)


def sector_name(sector):
    return _("Colleges") if sector == "college" else _("Universities")


def exact_count(cell):
    return cell.get("n") if cell and not cell.get("note") else None


def count_row(cell):
    """Keep lower bounds visible in observations but typed distinctly in downloads."""
    cell = cell or {}
    return {"value": cell.get("n"), "missing": cell.get("note") or (
        "not_published" if cell.get("n") is None else "")}


def complete_total(members, period, key):
    """Sum only when every member has an exact observation for the requested period."""
    if not members:
        return None
    cells = [next((r.get(key) for r in i.get("trend", []) if r["year"] == period), None)
             for i in members]
    numbers = [exact_count(c) for c in cells]
    return sum(numbers) if all(n is not None for n in numbers) else None


def sector_totals(members, period):
    """Prevent reconstruction of a suppressed origin total using the other two totals."""
    totals = {key: complete_total(members, period, key) for key in ("total", "domestic", "international")}
    if any(v is None for v in totals.values()):
        totals["domestic"] = totals["international"] = None
    return totals


def row(period, dimension, label, value, source, **details):
    result = dict(period=str(period), dimension=str(dimension), label=label, value=value,
                  source=source, missing="not_published" if value is None else "",
                  reference=None, cohort="", numerator=None, denominator=None, sample_count=None)
    result.update(details)
    return result


def group(key, label, unit, sector, scope, rows, intro="", institution="", geography="Ontario"):
    return dict(key=key, title=label, unit=unit, sector=sector, scope=scope,
                institution=institution, geography=geography, rows=rows, intro=intro)


def export_csv(section, sources):
    """CSV includes only explicitly open records; never carry display-only values."""
    eligible = [r for r in section["rows"] if sources.get(r["source"], {}).get("licence_status") == "open"]
    if not eligible:
        return "", 0
    out = StringIO()
    writer = csv.DictWriter(out, CSV_FIELDS, lineterminator="\r\n")
    writer.writeheader()
    for r in eligible:
        s = sources[r["source"]]
        # Provider titles and labels may start with formula syntax. Quote those
        # cells for spreadsheet safety without altering digits in public codes.
        label = r["label"]
        if label.startswith(("=", "+", "-", "@", "\t", "\r")):
            label = "'" + label
        writer.writerow(dict(
            schema_version=1, measure=section["key"], sector=section["sector"],
            geography=section["geography"], institution_id=section["institution"],
            period=r["period"], cohort=r["cohort"], population=section["scope"], dimension=r["dimension"],
            dimension_label=label, unit=section["unit"], value=r["value"],
            ontario_reference=r["reference"], missing_reason=r["missing"],
            numerator=r["numerator"], denominator=r["denominator"], sample_count=r["sample_count"], source_id=r["source"],
            source_url=s.get("landing") or s["url"], source_version=s.get("release") or s.get("year"),
            retrieved=s.get("retrieved"), licence=s.get("licence"), licence_url=s.get("licence_url"),
        ))
    return out.getvalue(), len(eligible)


def available_groups(sections, sources, path, output_dir=None):
    """Prepare shared source links and downloads for the exact same displayed rows."""
    result = []
    for s in sections:
        if not s["rows"]:
            continue
        source_ids = list(dict.fromkeys(r["source"] for r in s["rows"] if r["source"] in sources))
        csv_text, n = export_csv(s, sources)
        csv_url = ""
        if n:
            filename = s["key"] + "-" + s["sector"] + ".csv"
            if output_dir is not None:
                directory = "data/downloads/postsecondary-research/" + i18n.CURRENT.lang + "/" + path.removeprefix(ROOT)
                target = Path(output_dir) / directory / filename
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(csv_text.encode("utf-8-sig"))
                csv_url = "/" + directory + filename
            else:
                csv_url = "data:text/csv;charset=utf-8," + quote(csv_text)
        result.append(dict(s, sources=[sources[k] for k in source_ids], exported=n,
                           csv_url=csv_url,
                           with_reference=any(r["reference"] is not None for r in s["rows"]),
                           with_cohort=any(r["cohort"] for r in s["rows"]),
                           with_denominator=any(r["denominator"] is not None for r in s["rows"]),
                           with_sample=any(r["sample_count"] is not None for r in s["rows"])))
    return result


def enrolment_groups(members, sector, inst=None):
    sources = {i["enrolment_source"] for i in members}
    if len(sources) != 1:
        raise ValueError("The Ministry sector series must share one source")
    source = next(iter(sources))
    sections = []
    years = sorted({r["year"] for i in members for r in i.get("trend", [])})
    totals = {period: sector_totals(members, period) for period in years}
    name = sector_name(sector)
    for key, label in (("total", _("Total enrolment")), ("domestic", _("Domestic students")),
                       ("international", _("International students"))):
        rows = []
        for period in years:
            if inst:
                cell = next((r.get(key) for r in inst.get("trend", []) if r["year"] == period), None)
                value = count_row(cell)
                value["reference"] = totals[period][key]
                value["denominator"] = None
            else:
                total = totals[period][key]
                value = dict(value=total, missing="" if total is not None else "incomplete_coverage")
            rows.append(row(period, key, label, source=source, **value))
        sections.append(group("ministry-" + key, name + " · " + label, "count", sector,
                              _("Full-time fall headcount") if sector == "college" else _("Fall headcount"),
                              rows, _("Calculated by this site from the Ministry institution rows. Totals with incomplete or lower-bound observations are withheld. Both origin totals are withheld if one of the counts is incomplete."),
                              inst["id"] if inst else ""))
    return sections


def partner_group(inst):
    """The pipeline only exposes an exact campus split when it reconciles to the total."""
    rows = []
    for s in (inst.get("split") or {}).get("years", []):
        for key, label in (("own", _("Own campuses")), ("partner", _("Partner campuses")),
                           ("other", _("Other sites"))):
            value = s.get(key) if s.get("split") else None
            rows.append(row(s["year"], key, label, value, inst["enrolment_source"],
                            denominator=exact_count(s.get("total")) if s.get("split") else None))
    return group("partner-campus", _("Historical campus enrolment"), "count", inst["type"],
                 _("College campus headcounts"), rows,
                 _("A campus split is shown only when all parts reconcile to the published total. Historical partner counts do not establish current operation."),
                 inst["id"])


def benchmark_value(data, key, reason_key=None):
    value = data.get(key)
    return dict(value=value, missing=data.get(reason_key or key + "_why") or (
        "not_published" if value is None else ""))


def student_groups(inst):
    sector = inst["type"]
    iid = inst["id"]
    result = []
    if (e := inst.get("psis_enrol")):
        rows = [row(e["year"], k, label, source=e["source_id"],
                    reference=(e.get("ontario") or {}).get(k), **benchmark_value(e, k))
                for k, label in (("total", _("Total enrolment")), ("full_time", _("Full-time")),
                                 ("part_time", _("Part-time")))]
        result.append(group("psis-enrolment", _("Statistics Canada enrolments"), "count", sector,
                            _("Program enrolments"), rows, institution=iid))
    if (g := inst.get("psis_grads")):
        rows = [row(g["year"], "total", _("Graduates"), source=g["source_id"],
                    reference=(g.get("ontario") or {}).get("total"), **benchmark_value(g, "total", "why"))]
        rows += [row(g["year"], k, label, (g.get("levels") or {}).get(k), g["source_id"])
                 for k, label in (("certificate", _("Certificate")), ("diploma", _("Diploma")),
                                  ("bachelor", _("Bachelor's degree")), ("master", _("Master's degree")),
                                  ("doctoral", _("Doctoral degree")))]
        result.append(group("psis-graduates", _("Graduates by qualification"), "count", sector,
                            _("Statistics Canada graduate records"), rows,
                            _("Counts may be rounded or unavailable. Qualification cells are never combined to recover missing values."),
                            iid))
    return result


def outcome_groups(inst, kpi_labels):
    result = []
    for key, label, entry in [(k, label, v) for k, label in kpi_labels if (v := (inst.get("kpi") or {}).get(k))] + [
        (key, label, entry) for key, label in (
            ("six_months", _("Graduates employed 6 months after graduating")),
            ("two_years", _("Graduates employed 2 years after graduating")))
        if (entry := (inst.get("ougs") or {}).get(key))
    ]:
        source = entry.get("source_id") or inst["ougs"]["source_id"]
        rows = [
            row(s["year"], key, label, source=source, reference=s.get("ontario"),
                cohort=s.get("grads") or (str(s["year"]) if "ougs" in source else ""),
                **benchmark_value(s, "value", "why"))
            for s in entry.get("series", [])
        ]
        result.append(group(key, label, "percent", inst["type"],
                            _("College graduate outcomes survey") if inst["type"] == "college"
                            else _("Ontario university graduate survey"), rows,
                            _("The Ontario reference is the published sector figure from the same observation."),
                            inst["id"]))
    if (o := inst.get("osap")):
        for key, ref, label in (
            ("rate", "ontario", _("OSAP default rate")),
            ("rap", "ontario_rap", _("Repayment Assistance Plan usage rate")),
        ):
            rows = [row(s["year"], key, label, source=s["source_id"],
                        reference=s.get(ref), denominator=s.get("recipients"),
                        **benchmark_value(s, key, "why" if key == "rate" else "rap_why"))
                    for s in o.get("series", [])]
            result.append(group("osap-" + key, label, "percent", inst["type"],
                                _("Historical OSAP recipient cohort"), rows,
                                _("This describes previous borrowers. It does not predict an individual's costs or repayment."),
                                inst["id"]))
    return result


def provincial_benchmarks(institutions, kpi_labels):
    """Derive no rates. Deduplicate only identical published Ontario reference cells."""
    result = []
    for sector in SECTORS:
        candidates = defaultdict(dict)
        for inst in institutions:
            if inst["type"] != sector:
                continue
            for s in student_groups(inst) + outcome_groups(inst, kpi_labels):
                for r in s["rows"]:
                    if r["reference"] is None:
                        continue
                    key = (s["key"], r["period"], r["dimension"], r["cohort"], r["source"])
                    value = candidates[s["key"]].setdefault(key, (s, dict(r, value=r["reference"],
                        reference=None, numerator=None, denominator=None, sample_count=None, missing="")))
                    if value[1]["value"] != r["reference"]:
                        raise ValueError("Conflicting Ontario benchmark: " + str(key))
        for key, cells in candidates.items():
            s = next(iter(cells.values()))[0]
            rows = [r for _, r in sorted(cells.values(), key=lambda pair: (
                pair[1]["period"], pair[1]["dimension"], pair[1]["source"]))]
            result.append(group(key, sector_name(sector) + " · " + s["title"], s["unit"],
                                sector, _("Published Ontario reference"), rows))
    return result


def approval_counts(approvals, dimension):
    """One current credit approval per verified approval ID."""
    seen = set()
    counts = Counter()
    for a in approvals:
        if a.get("non_credit"):
            continue
        aid = a["approval_id"]
        if aid in seen:
            raise ValueError("Duplicate approval ID: " + aid)
        seen.add(aid)
        counts[dimension(a)] += 1
    return counts


def landscape_groups(site, approvals):
    period = site.cprog["identity_snapshot"]["source"]["period"]
    source = site.cprog["source"]["id"]
    lang = i18n.CURRENT.lang
    dimensions = [
        ("credential", _("Approval mix by credential"), lambda a: a["credential"],
         lambda code: next(a["cred"]["title"] for a in approvals if a["credential"] == code)),
        ("field", _("Approval mix by field"), lambda a: a["cip"][:2],
         lambda code: site.cprog["cip_titles"][code][lang]),
        ("institution", _("Approval mix by institution"), lambda a: a["college_id"],
         lambda code: site.ps_name(site.ps[code])),
    ]
    groups = []
    for key, label, field, name in dimensions:
        counts = approval_counts(approvals, field)
        rows = [row(period, code, name(code), n, source, denominator=len(approvals))
                for code, n in sorted(counts.items(), key=lambda pair: name(pair[0]).casefold())]
        groups.append(group("approval-" + key, label, "approval_count", "college",
                            _("Current credit approvals"), rows,
                            _("Calculated by this site from the current Ministry approval records.")))
    return groups


def main_city_groups(institutions, reviewed):
    groups = []
    for sector in SECTORS:
        members = [i for i in institutions if i["type"] == sector]
        main_campuses = [next((c for c in i["campuses"] if c["kind"] == "main" and c["status"] == "open"), {})
                         for i in members]
        cities = Counter(c.get("city") or "" for c in main_campuses)
        rows = [row(reviewed, city, city or _("Location unavailable"), n, "ps-records")
                for city, n in sorted(cities.items())]
        groups.append(group("main-campus-city", sector_name(sector), "institution_count", sector,
                            _("Main campus city"), rows,
                            _("Institutions are grouped by their listed open main campus city. This geography does not locate program delivery, student residence or all campuses.")))
        regions = Counter((c.get("postal_code") or "")[:1].upper() for c in main_campuses)
        region_rows = [row(reviewed, key, _(POSTAL_REGIONS[key]) if key in POSTAL_REGIONS else _("Location unavailable"),
                           n, "ps-records") for key, n in sorted(regions.items())]
        groups.append(group("main-campus-region", sector_name(sector) + " · " + _("Postal regions"),
                            "institution_count", sector, _("Main campus postal region"), region_rows,
                            _("The region is the first letter of the listed main campus postal code. These postal regions differ from economic regions and do not locate individual program delivery.")))
    return groups


def cybersecurity_rows(approvals):
    return [a for a in approvals if a.get("cip") == "11.1003" and not a.get("non_credit")]


def snapshot_change_groups(snapshot, snapshots):
    """Only compare reviewed snapshots with compatible editions and distinct periods."""
    if not snapshot.get("previous_checksums"):
        return []
    if len(snapshots) < 2 or snapshots[-1]["revision"] != snapshot["revision"]:
        return []
    previous = snapshots[-2]["source"]
    current = snapshot["source"]
    if (previous["id"] != current["id"] or previous["cip_version"] != current["cip_version"]
            or previous["period"] >= current["period"]):
        return []
    rows = []
    changes = snapshot.get("changes", {}).get("approvals", {})
    for key, label in (("added", _("Newly listed")), ("changed", _("Changed records")),
                       ("returned", _("Returned records")), ("last_listed", _("No longer listed"))):
        rows.append(row(previous["period"] + " → " + current["period"], key, label,
                        changes.get(key), current["id"]))
    return [group("approval-changes", _("Changes between reviewed approval snapshots"),
                  "approval_count", "college", _("All Ministry identity records"), rows,
                  _("The changes include non-credit identity records. Rebuilding an unchanged snapshot does not create another observation."))]


def earnings_groups(site):
    """Use the provincial source table directly, never institution-specific estimates."""
    if not site.earn:
        return []
    result = []
    for t in site.earn["tables"].values():
        rows = []
        for qualification, cells in t["cells"].items():
            if qualification == "1":
                continue
            if cell := cells.get("total"):
                label = _(site.earn["quals"][qualification])
                rows.append(row(t["measured"], qualification, label, cell["median"], t["id"],
                                cohort=t["cohort"], sample_count=cell.get("n"),
                                missing=cell.get("why") or ("not_published" if cell["median"] is None else "")))
        result.append(group("earnings-" + str(t["years_after"]),
                            _("{n} years after graduation", n=t["years_after"]), "cad_2024", "all",
                            _("Median Ontario graduate employment income"), rows,
                            _("Ontario graduates who reported employment income, excluding full-time students that year. The amount is in constant 2024 dollars.")))
    return result


def earnings_field_groups(site):
    if not site.earn:
        return []
    result = []
    lang = 1 if i18n.CURRENT.lang == "fr" else 0
    for t in site.earn["tables"].values():
        for qualification, cells in t["cells"].items():
            if qualification == "1":
                continue
            qualification_label = _(site.earn["quals"][qualification])
            rows = []
            for code, cell in sorted(cells.items()):
                if code == "total":
                    continue
                label = (CIP_SERIES[code][lang] if code in CIP_SERIES else
                         site.cprog["cip_titles"][code][i18n.CURRENT.lang])
                rows.append(row(t["measured"], code, label + " · " + code, cell["median"], t["id"],
                                cohort=t["cohort"], sample_count=cell.get("n"),
                                missing=cell.get("why") or ("not_published" if cell["median"] is None else "")))
            title = _("{n} years after graduation", n=t["years_after"]) + " · " + qualification_label
            result.append(group("income-field-" + str(t["years_after"]) + "-" + qualification,
                                title, "cad_2024", "all", _("Median Ontario graduate employment income"),
                                rows, _("Field is the CIP 2021 two-digit series. Graduate earnings describe Ontario cohorts and do not predict a graduate's future wages.")))
    return result


def render(site, page, hub, paths, approvals, output_dir=None):
    title = _("Ontario postsecondary research")
    intro = _("Explore enrolment, graduate outcomes and program approvals with dated sources, comparable Ontario references and tables for research.")
    institutions = sorted(site.ps.values(), key=lambda i: site.ps_name(i).casefold())
    members = {sector: [i for i in institutions if i["type"] == sector] for sector in SECTORS}
    kpis = [(key, _(label)) for key, label, _definition in site.PS_KPI]
    nav = [
        dict(path=ROOT, label=_("Provincial overview")),
        dict(path=ROOT + "landscape/", label=_("Program landscape")),
        dict(path=ROOT + "cybersecurity/", label=_("Cybersecurity pilot")),
        dict(path=ROOT + "earnings/", label=_("Graduate earnings by field")),
        dict(path=ROOT + "dictionary/", label=_("Data dictionary and downloads")),
    ]

    def add(path, heading, description, sections=(), **context):
        paths["program-browse"].append(path)
        page(path, heading, "ps-research", "ps-research.html",
             [(hub, BASE), (title, None if path == ROOT else ROOT)] +
             ([] if path == ROOT else [(heading, None)]), description,
             heading=heading, intro=description, nav=nav, current=path,
             sections=available_groups(sections, site.sources, path, output_dir), **context)

    index = [dict(name=site.ps_name(i), id=i["id"], sector=i["type"],
                  path=ROOT + "institutions/" + i["id"] + "/") for i in institutions]
    add(ROOT, title, intro,
        [s for sector in SECTORS for s in enrolment_groups(members[sector], sector)] +
        provincial_benchmarks(institutions, kpis) + earnings_groups(site),
        institutions=index)
    for i in institutions:
        iid, sector = i["id"], i["type"]
        add(ROOT + "institutions/" + iid + "/", site.ps_name(i),
            _("Institution observations alongside the published or complete Ontario sector reference when available."),
            enrolment_groups(members[sector], sector, i) + [partner_group(i)] +
            student_groups(i) + outcome_groups(i, kpis), profile=site.ps_href(i))
    snapshots = json.loads((Path(__file__).parent / "post-secondary" / "identity-ledger.json").read_text(encoding="utf-8"))["snapshots"]
    change_groups = snapshot_change_groups(site.cprog["identity_snapshot"], snapshots)
    add(ROOT + "landscape/", _("Program landscape"),
        _("Explore college approval counts by credential, field and institution, and locate institutions by their main campus city."),
        landscape_groups(site, approvals) + main_city_groups(institutions, site.sources["ps-records"]["retrieved"]) + change_groups,
        landscape=True, has_changes=bool(change_groups))
    cybersecurity = cybersecurity_rows(approvals)
    add(ROOT + "cybersecurity/", _("Cybersecurity pilot"),
        _("This pilot uses CIP 2021 code 11.1003, computer and information systems security, auditing and information assurance."),
        programs=cybersecurity, program_date=site.ps_programs_date())
    add(ROOT + "earnings/", _("Graduate earnings by field"),
        _("Explore Ontario's reported median employment income by field and educational qualification after graduation."),
        earnings_field_groups(site))
    add(ROOT + "dictionary/", _("Data dictionary and downloads"),
        _("Use the CSV beside each table. Each download carries source, period, geography, unit, missing reason and licence fields."),
        dictionary=True)
