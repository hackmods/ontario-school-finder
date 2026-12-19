"""Bounded routes from an occupation to independent evidence and related study options."""
from collections import defaultdict

import i18n
from i18n import _
from pipeline import career_paths as cp, sector_history as history

HUB = "/postsecondary/"
CAREERS = HUB + "careers/"
OTHER = HUB + "other-pathways/"
INSTITUTES = OTHER + "indigenous-institutes/"


def institute_list(sector=None):
    """The Indigenous Institutes A to Z, each with its own site while that link's two readings are current."""
    sector = sector or cp.evidence("sector", cp.SECTOR)
    rows = []
    for iid, (name, _domain) in cp.INSTITUTES.items():
        link = sector.get((iid, "homepage"))
        rows.append(dict(id=iid, name=name, url=link["url"] if link and link["current"] else None))
    return sorted(rows, key=lambda r: r["name"].casefold())


def render(site, page, hub, paths, approvals):
    career = _("Explore careers")
    other = _("More ways to study")
    sources = cp.evidence("career", cp.CAREER)
    associations = cp.evidence("observed", cp.ASSOCIATIONS)
    selected = cp.selections(approvals, sources)
    careers = {
        "nursing": dict(title=_("Registered practical nurse"),
                        intro=_("Check the diploma and registration steps for practical nursing in Ontario."),
                        cip="51.3901", path=CAREERS + "practical-nursing/"),
        "electrician": dict(title=_("Construction and maintenance electrician"),
                            intro=_("Start with apprenticeship and certification for Ontario trade 309A."),
                            cip="46.0302", path=CAREERS + "electrician/"),
    }
    reverse = {}
    for key, item in careers.items():
        item.update(cp.OBSERVED[item["cip"]])
        item["examples"] = selected[key]
        item["study"] = associations[item["cip"], "observed"]
        for example in item["examples"]:
            reverse[example["program"]["approval_id"]] = dict(title=item["title"], path=item["path"])

    def add(path, title, text, template, parent=None, **context):
        paths["program-browse"].append(path)
        trail = [(hub, HUB)] + ([parent] if parent else []) + [(title, None)]
        page(path, title, "ps-paths", template, trail, text, heading=title, intro=text, **context)

    add(CAREERS, career, _("Choose an occupation to explore training, credentials and the people who set the requirements."),
        "ps-careers.html", careers=careers)
    for key, item in careers.items():
        add(item["path"], item["title"], item["intro"], "ps-careers.html", (career, CAREERS),
            career=key, detail=item, authority=sources["309a", "trade"] if key == "electrician" else sources["niagara-college", "diploma"],
            trade_directory=sources["309a", "directory"]["url"])

    sector = cp.evidence("sector", cp.SECTOR)
    data = history.load()
    institutes = _("Indigenous Institutes")
    colleges = _("Career colleges")
    add(OTHER, other, _("Find Indigenous Institutes, check a career college, finish high school or explore short courses."),
        "ps-sectors.html", institutes=institutes, colleges=colleges, micro=sector["micro", "directory"])
    listing = [dict(inst, programs=[r for r in data["programs"] if r["id"] == inst["id"]]) for inst in institute_list(sector)]
    add(INSTITUTES, institutes,
        _("Explore Ontario’s Indigenous Institutes and a selection of programs linked to in-demand careers."),
        "ps-sectors.html", (other, OTHER), directory=sector["iaesc", "directory"], listing=listing,
        file=data["sources"][0], retrieved=data["retrieved"], total=len(data["programs"]))
    by_city = defaultdict(list)
    for row in data["campuses"]:
        by_city[row["city"]].append(row)
    metrics = (_("Graduation"), _("Graduate employment"),
               _("Employment in the field of study"),
               _("Graduate satisfaction"), _("Employer satisfaction"),
               _("OSAP default rate"))
    add(OTHER + "career-colleges/", colleges,
        _("Verify a school and program with Ontario before paying a deposit. You can also look up a campus in the 2023 survey."),
        "ps-sectors.html", (other, OTHER), registry=sector["registry", "directory"], cities=by_city,
        file=data["sources"][1], retrieved=data["retrieved"], total=len(data["campuses"]),
        measures=[(label, i18n.pct(round(value * 100, 1))) for label, value in zip(metrics, data["rates"])])
    return reverse
