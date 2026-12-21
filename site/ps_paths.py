"""Bounded routes from an occupation to independent evidence and related study options."""
from collections import defaultdict
import unicodedata

import i18n
from i18n import _
from pipeline import career_paths as cp, ps_labour, sector_history as history

HUB = "/postsecondary/"
CAREERS = HUB + "careers/"
OTHER = HUB + "other-pathways/"
INSTITUTES = OTHER + "indigenous-institutes/"


# What people type for a career beyond its two titles: the work itself, and other names for the same job. The everyday words
# in ps-query.js apply too, so "psw" and "ece" need nothing here. Never a different job.
SEARCH_WORDS = {
    "practical-nursing": "practical nursing infirmière auxiliaire infirmier auxiliaire soins infirmiers auxiliaires",
    "electrician": "electrical électricité 309A",
    "personal-support-worker": "préposés aux services de soutien préposé aux bénéficiaires",
    "early-childhood-educator": "early childhood education éducation de la petite enfance EPE",
    "paramedic": "paramedicine soins paramédicaux ambulanciers",
    "plumber": "plumbing plomberie 306A",
    "welder": "welding soudage soudure 456A",
    "automotive-technician": "automotive mechanic mécanique automobile 310S",
    "dental-hygienist": "dental hygiene hygiène dentaire",
    "social-service-worker": "social service work techniques de travail social",
    "software-developer": "programmer programming programmation développement de logiciels",
    "police-officer": "policing policier policière",
}


def search_index():
    """Every career page for the site search, A to Z in English: [English title, French title, address, other words]."""
    french = i18n.load("fr")
    titles = [("Registered practical nurse", "practical-nursing"), ("Construction and maintenance electrician", "electrician")]
    titles += [(c["title"], c["id"]) for c in cp.careers()]
    return sorted(([en, french[en], f"{CAREERS}{cid}/", SEARCH_WORDS[cid]] for en, cid in titles), key=lambda row: az(row[0]))


def az(text):
    """A to Z without accents, so "École" sorts under E."""
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c)).casefold()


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

    labour = ps_labour.load()
    jobs = {o["noc"]: o for o in labour["occupations"]}
    more = cp.careers(nocs=jobs)
    index = [dict(title=c["title"], intro=c["intro"], path=c["path"], noc=c["noc"], rule=rule) for c, rule in
             ((careers["nursing"], _("Registration is required by law")), (careers["electrician"], _("A certificate or apprenticeship is required")))]
    index += [dict(title=_(c["title"]), intro=_(c["intro"]), path=f"{CAREERS}{c['id']}/", noc=c["noc"], rule=_(c["rule"])) for c in more]
    index.sort(key=lambda c: az(c["title"]))
    add(CAREERS, career, _("Choose an occupation to explore training, credentials and the people who set the requirements."),
        "ps-careers.html", careers=index)
    for c in more:
        path, colleges = f"{CAREERS}{c['id']}/", defaultdict(list)
        for p in cp.related(c, approvals):
            colleges[p["college_id"], p["college"]].append(p)
            reverse[p["approval_id"]] = dict(title=_(c["title"]), path=path)
        add(path, _(c["title"]), _(c["intro"]), "ps-career.html", (career, CAREERS), c=c, job=jobs[c["noc"]], labour=labour,
            colleges=[(name, cid, sorted(rows, key=lambda p: p["title"].casefold())) for (cid, name), rows in sorted(colleges.items(), key=lambda kv: az(kv[0][1]))])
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
