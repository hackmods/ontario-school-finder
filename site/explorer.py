"""Static, bilingual projections of college approvals and historical university records. No delivery is inferred."""
from collections import Counter, defaultdict
from datetime import datetime
import re

import display
import partner_routes
import ps_earnings_view
import ps_facts
import ps_intakes
import ps_labour
import ps_paths
import ps_program_search
import ps_status
import ps_research
import ps_subjects_pages
import i18n
from i18n import _
from pipeline import degree_programs
from pipeline.ps_discovery import discoverable
from ps_names import also
from shsm import alpha

HUB = "/postsecondary/"
PROGRAMS = "/colleges-universities/programs/"
FIELDS = HUB + "fields/"
CREDENTIALS = HUB + "credentials/"
PAGE_SIZE = 90
UNIVERSITIES = HUB + "universities/"
DEGREES = "/postsecondary/universities/programs/"
NON_DEGREE = UNIVERSITIES + "non-degree/"


def fields(data):
    counts = Counter()
    for mix in data["cip_families"].values():
        counts.update(mix)
    return sorted((dict(code=k, title=data["cip_titles"][k][i18n.CURRENT.lang], n=n,
                        path=f"{FIELDS}2021/{k}/") for k, n in counts.items()), key=lambda r: alpha(r["title"]))


def page_path(base, page):
    return base if page == 1 else f"{base}page/{page}/"


def field_path(row):
    """Only a published, positive headcount identifies a field studied at a university."""
    if row["code"] != "89" and (row["n"] or 0) > 0 and row["note"] != "suppressed":
        return f"{UNIVERSITIES}fields/{row['code']}/"
    return None


def university_pages(site, hub, paths):
    lang = i18n.CURRENT.lang
    title = _("Universities by field of study")
    nd_title = _("Non-degree programs")
    universities = []
    groups = {}
    programs = []
    for inst in site.ps.values():
        if inst["type"] != "university":
            continue
        detail = inst.get("detail") or {}
        uni = dict(inst=inst, name=site.ps_name(inst), path=site.ps_href(inst), year=detail.get("year"),
                   source=site.sources.get(detail.get("source_id")), count=0)
        universities.append(uni)
        for row in detail.get("fields", []):
            path = field_path(row)
            if not path:
                continue
            uni["count"] += 1
            group = groups.setdefault(path, dict(path=path, code=row["code"], title=row[lang],
                                                terms=[row["en"], row["fr"]], members=[]))
            pair_id = f"university-{row['code']}@{inst['id']}"
            label = f"{group['title']} · {uni['name']}"
            pair = site.saved_index.setdefault("field:" + pair_id, dict(
                path=path + "#" + inst["id"], source=uni["source"]["landing"], sector="university", institution=inst["id"]))
            pair[lang] = label
            group["members"].append(dict(uni, enrolment=row, pair_id=pair_id, pair_label=label))
            group["source"] = uni["source"]["landing"]
        for row in inst["non_degree"]:
            programs.append(dict(row, university=uni, field=row[lang], source=site.sources[row["source_id"]]))

    universities.sort(key=lambda x: alpha(x["name"]))
    programs.sort(key=lambda p: (alpha(p["title"]), alpha(p["university"]["name"])))
    facts = ps_facts.cards(site)
    for uni in universities:
        uni["facts"] = facts[uni["inst"]["id"]]
    subjects = sorted(groups.values(), key=lambda g: alpha(g["title"]))
    for group in subjects:
        group["members"].sort(key=lambda x: alpha(x["name"]))
    ps_subjects_pages.extend_fields(site, subjects)
    coverage = dict(universities=len(universities), fields=len(groups), programs=len(programs),
                    years=sorted({u["year"] for u in universities if u["count"]}),
                    listed=sum(bool(u["inst"]["non_degree"]) for u in universities))

    def page(path, heading, intro, **ctx):
        trail = [(hub, HUB), (title, UNIVERSITIES if path != UNIVERSITIES else None)]
        if path != UNIVERSITIES:
            trail.append((heading, None))
        paths.append(path)
        site.render(path[1:] + "index.html", "ps-universities.html", page_kind="ps-browse",
                    title=heading if path == UNIVERSITIES else f"{heading} · {title}",
                    description=intro, heading=heading, intro=intro, crumbs=trail, trail=trail,
                    root=UNIVERSITIES, non_degree=NON_DEGREE, summary=coverage, **ctx)

    page(UNIVERSITIES, title, _("Choose a field to see where students studied it. Check current programs and entry requirements with each university."),
         subjects=subjects, universities=universities, card_sources=ps_facts.card_sources(site, "university"))
    for group in subjects:
        key = "field:university-" + group["code"]
        record = site.saved_index.setdefault(key, dict(path=group["path"], source=group["source"], sector="university"))
        record[lang] = _("University field · {field}", field=group["title"])
        page(group["path"], group["title"], _("Ontario universities with reported enrolment in {field}.", field=group["title"]),
             group=group, universities=group["members"])
    ps_subjects_pages.render(site, (hub, HUB), (title, UNIVERSITIES), paths, subjects)
    page(NON_DEGREE, nd_title, _("Ontario lists selected programs that universities identified for classification. Ask the university about dates, location and admission."),
         programs=programs, universities=[u for u in universities if u["inst"]["non_degree"]])
    return coverage


def degree_pages(site, home, paths):
    """The university program search. The rows are in data/degree-programs-index.json and on each university's page."""
    heading = _("Search university programs")
    schools = sorted((dict(d, id=uid, name=site.ps_name(site.ps[uid]), path=site.ps_href(site.ps[uid])) for uid, d in site.degrees.items()),
                     key=lambda s: alpha(s["name"]))
    listed = [s for s in schools if s["programs"]]
    # The shortlist reads these. A university set to "link" keeps its list's address and no programs or date.
    lang = i18n.CURRENT.lang
    for s in schools:
        site.saved_index["degree-list:" + s["id"]] = dict(source=s["list_url"], checked=s["checked_on"] if s["programs"] else None)
        for p in s["programs"]:
            record = site.saved_index.setdefault(f"degree:{s['id']}/{p['key']}", dict(
                path=s["path"] + "#programs", source=p.get("url") or s["list_url"], sector="university", institution=s["id"]))
            record[lang] = " · ".join(filter(None, ((lang == "fr" and p.get("name_fr")) or p["name"], p.get("credential"), s["name"])))
    n = sum(len(s["programs"]) for s in listed)
    intro = _("{n} undergraduate programs that {u} Ontario universities list on their own websites, each with a link to the university’s page.", n=i18n.num(n), u=len(listed))
    trail = [home, (_("Universities by field of study"), UNIVERSITIES), (heading, None)]
    paths.append(DEGREES)
    site.render(DEGREES[1:] + "index.html", "ps-degrees.html", page_kind="ps-degrees", title=heading, heading=heading, intro=intro,
                description=intro, crumbs=trail, trail=trail, listed=listed,
                unlisted=[dict(s, why=ps_status.no_list(s["reason"])) for s in schools if not s["programs"]],
                without=[ps_intakes.named(site.ps[s["id"]], s["list_url"]) for s in schools if not s["programs"]],
                areas=[dict(key=key, label=degree_programs.AREAS_FR[key] if i18n.CURRENT.lang == "fr" else label) for key, label, _w in degree_programs.AREAS])


def comparison_data(site, directory):
    """Only public profile facts, the figure rows of ps_facts.py and sector-wide series with a provincial reference."""
    colleges = [{"key": key, "label": _(label), "definition": _(definition)}
                for key, label, definition in site.PS_KPI]
    universities = [
        {"key": "six_months", "label": _("Graduates employed 6 months after graduating")},
        {"key": "two_years", "label": _("Graduates employed 2 years after graduating")},
    ]
    schools = []
    for item in directory:
        inst = item["inst"]
        college = inst["type"] == "college"
        metrics = (inst["kpi"] if college else inst["ougs"]) or {}
        outcomes = {}
        for measure in colleges if college else universities:
            key = measure["key"]
            if not (m := metrics.get(key)):
                continue
            outcomes[key] = dict(year=m["year"], grads=m.get("grads"), survey=metrics.get("survey"),
                                 source=m["source_id"] if college else metrics["source_id"],
                                 value=m["value"], why=m["why"], ontario=m["ontario"])
        campuses = [c for c in inst["campuses"] if discoverable(c) and c["kind"] in ("main", "campus") and not c.get("affiliated")]
        main = next((c for c in campuses if c["kind"] == "main"), {})
        cities = sorted({c["city"] for c in campuses if c.get("city")}, key=alpha)
        language = {"English": _("Teaches in English"), "French": _("Teaches in French"),
                    "bilingual": _("Bilingual")}.get(inst.get("language"))
        schools.append(dict(id=inst["id"], title=item["name"], path=item["path"], sector=inst["type"],
                            aliases=[inst["name"], inst.get("name_fr") or "", *also(inst)],
                            main=main.get("city"), cities=cities, language=language, outcomes=outcomes,
                            figures=ps_facts.figures(site, inst), residents=ps_facts.has_residents(site, inst),
                            calculator=(inst.get("fees") or {}).get("calculator_url"),
                            accessibility=item["links"].get("accessibility", {}).get("url"),
                            housing=item["links"].get("housing", {}).get("url")))
    return dict(schools=schools, college=colleges, university=universities, figures=ps_facts.definitions())


def render(site, output_dir=None):
    data = site.cprog
    src, date = data["source"], site.ps_programs_date()
    lang = i18n.CURRENT.lang
    by_field, by_cred, by_cip = defaultdict(list), defaultdict(list), defaultdict(list)
    groups = fields(data)
    field_index = {g["code"]: g for g in groups}
    credentials = {}
    for cred in src["credential_order"]:
        slug = re.sub("[^a-z]+", "-", cred.lower()).strip("-")
        credentials[cred] = dict(title=_(site.PS_CRED[cred]), path=CREDENTIALS + slug + "/")
    paths = {"program-browse": [], "college-programs": []}
    hub = _("Postsecondary")
    search = _("Search college programs")
    field_title = _("Fields of study")
    credential_title = _("Credentials")

    def save(key, path, label, source, retired=False, **info):
        record = site.saved_index.setdefault(key, dict(path=path, source=source, retired=retired, **info))
        record[lang] = label

    def page(path, title, kind, template, crumbs, description, **ctx):
        site.render(path[1:] + "index.html", template, title=title, page_kind=kind,
                    description=description, crumbs=crumbs, trail=crumbs, date=date, source=src, **ctx)

    for inst in site.ps.values():
        save("institution:" + inst["id"], site.ps_href(inst), site.ps_name(inst), inst["website"],
             sector=inst["type"], institution=inst["id"], admissions=inst.get("admissions_url"))

    for g in groups:
        save("field:college-" + g["code"], g["path"], _("College field · {field}", field=g["title"]),
             src["url"], sector="college")

    approvals = []
    for iid, rows in data["colleges"].items():
        inst = site.ps[iid]
        for row in rows:
            if row["non_credit"]:
                continue
            p = dict(row, title=display.program_title(row["aps_title"]), college=site.ps_name(inst),
                     college_id=iid, path=PROGRAMS + row["approval_id"] + "/", cred=credentials[row["credential"]],
                     family=field_index[row["cip"][:2]], field=(row.get("cip_title_fr") if lang == "fr" else None) or row["cip_title"])
            approvals.append(p)
    approvals.sort(key=lambda p: (alpha(p["title"]), alpha(p["college"]), p["aps"]))
    for p in approvals:
        by_field[p["family"]["path"]].append(p)
        by_cred[p["cred"]["path"]].append(p)
        by_cip[p["cip"]].append(p)
    related_careers = ps_paths.render(site, page, hub, paths, approvals)
    ps_labour.render(site, page, hub, paths)
    ps_research.render(site, page, hub, paths, approvals, output_dir=output_dir)
    partner_routes.render(site, page, hub, paths)
    creds = [dict(c, n=len(by_cred[c["path"]])) for c in credentials.values() if c["path"] in by_cred]
    summary = university_pages(site, hub, paths["program-browse"])
    intake_title = _("Program intakes and requirements")
    intake_path = HUB + "intakes/"
    paths["program-browse"].append(intake_path)
    offerings = []
    for row in site.intakes:
        inst = site.ps[row["institution"]]
        name = site.ps_name(inst)
        label = f"{row['title']} · {name} · {row['term']}"
        save("intake:" + row["id"], intake_path + "#" + row["id"], label, row["sources"]["program"],
             sector=inst["type"], institution=inst["id"], term=row["term"], groups=row["groups"])
        month = {"09": _("September"), "01": _("January"), "05": _("May")}[row["term"][5:]]
        offerings.append(dict(row, inst=inst, name=name, details=row[lang], label=label,
                              start_label=month + " " + row["term"][:4], profile=site.ps_href(inst)))
    page(intake_path, intake_title, "ps-intakes", "ps-intakes.html", [(hub, HUB), (intake_title, None)],
         _("See which college programs are open, waitlisted or suspended for each start date, and where to check every other college and university."),
         heading=intake_title, offerings=offerings, schools=ps_intakes.schools(site), status_colleges=site.college_status, everyone=ps_intakes.everyone(site),
         status_words=[ps_status.word(s) for s in ps_status.ORDER])
    directory = sorted([dict(inst=inst, name=site.ps_name(inst), path=site.ps_href(inst),
                             links=site.student_links[inst["id"]]) for inst in site.ps.values()],
                       key=lambda item: alpha(item["name"]))
    compare = _("Compare postsecondary options")
    paths["program-browse"].append(HUB + "compare/")
    page(HUB + "compare/", compare, "ps-compare", "ps-compare.html", [(hub, HUB), (compare, None)],
         _("Choose up to three institutions or three college program approvals to view side by side."),
         heading=compare, comparison=comparison_data(site, directory))
    supports = _("Student support directory")
    international = _("International students")
    for slug, title, description in [
        ("supports", supports, _("Find campus contacts for accessibility, housing, counselling and the transition to college or university.")),
        ("international", international, _("Check international admissions, tuition and past enrolment. Use the federal links to check permit requirements.")),
    ]:
        path = HUB + slug + "/"
        paths["program-browse"].append(path)
        page(path, title, "ps-" + slug, "ps-resources.html", [(hub, HUB), (title, None)], description,
             heading=title, intro=description, directory=directory, international=slug == "international")
    degree_pages(site, (hub, HUB), paths["program-browse"])
    search = "/colleges-universities/programs/"
    starts = [
        (_("I’m finishing high school"), _("Pick programs, then work back from their deadlines."), [
            (_("After high school"), "/guides/after-high-school/"), (_("Application dates"), HUB + "dates/"), (_("Costs and aid planner"), HUB + "costs/")]),
        (_("I’m going back to school"), _("Ask each school how it admits mature students. The rules can differ from those for high school students."), [
            (_("High school courses online, or as an adult"), "/guides/common-questions/#adults"),
            (_("Part-time college programs"), search + "?q=part+time"), (_("Short courses and other ways to study"), ps_paths.OTHER), (_("Costs and aid planner"), HUB + "costs/")]),
        (_("I want to transfer"), _("Ask for a credit decision in writing before you pay a deposit."), [
            (_("Transfer and admissions"), partner_routes.PATH), (_("Compare options"), HUB + "compare/"), (_("Universities by field of study"), UNIVERSITIES)]),
        (_("I’m coming from another country"), _("Check permits, fees and language requirements before you apply."), [
            (_("International students"), HUB + "international/"), (_("Student support directory"), HUB + "supports/"), (_("Colleges and universities"), "/colleges-universities/")]),
    ]
    cards = [
        (_("Find a place to study"), [
            (_("Colleges and universities"), _("Find campuses, fees and admissions information."), "/colleges-universities/"),
            (_("Search university programs"), _("Find bachelor’s programs as each university lists them, with a link to its page."), DEGREES),
            (_("Universities by field of study"), _("Explore past enrolment, academic calendars and admissions."), UNIVERSITIES),
            (_("Find a university subject"), _("Search subjects by name or code to see which universities reported students."), ps_subjects_pages.ROOT),
            (_("More ways to study"), _("Explore Indigenous Institutes, career colleges and short courses."), ps_paths.OTHER)]),
        (_("Apply"), [
            (_("Application dates"), _("Check dates by start term, applicant group and institution."), HUB + "dates/"),
            (_("Program intakes and requirements"), _("See which college programs are open, waitlisted or suspended for each start date."), intake_path),
            (_("Transfer and admissions"), _("Check credit transfer decisions and program requirements."), partner_routes.PATH)]),
        (_("Costs and support"), [
            (_("Costs and aid planner"), _("Compare living at home with moving away, with your own amounts."), HUB + "costs/"),
            (supports, _("Find accessibility, student life and transition resources."), HUB + "supports/"),
            (international, _("Check admissions, fees, enrolment and official permit resources."), HUB + "international/")]),
        (_("Compare and plan"), [
            (_("Compare options"), _("View up to three choices side by side."), HUB + "compare/"),
            (_("Postsecondary shortlist"), _("Revisit and print the choices saved on this device."), HUB + "shortlist/"),
            (_("Explore careers"), _("Follow the steps into a career and check local wages."), ps_paths.CAREERS),
            (_("Ontario postsecondary research"), _("Explore provincial trends and download tables."), ps_research.ROOT),
            (_("Data and sources"), _("Check coverage, download the lists and review definitions."), HUB + "coverage/")]),
    ]
    costs = _("Costs and aid planner")
    paths["program-browse"].append(HUB + "costs/")
    schools = sorted([dict(id=i["id"], name=site.ps_name(i), path=site.ps_href(i),
                           website=i["website"], fees=i.get("fees"),
                           international_fee=site.student_links[i["id"]].get("fees")) for i in site.ps.values()],
                     key=lambda item: alpha(item["name"]))
    intro = _("Compare living at home with moving away for school. Use your own Canadian dollar amounts for one study period.")
    page(HUB + "costs/", costs, "ps-costs", "ps-costs.html", [(hub, HUB), (costs, None)],
         intro, heading=costs, intro=intro, schools=schools)
    dates = _("Postsecondary application dates")
    options = sorted([dict(id=i["id"], name=site.ps_name(i), sector=i["type"],
                           url=i.get("admissions_url") or i["website"],
                           link_label=_("Admissions at {name}", name=site.ps_name(i)) if i.get("admissions_url")
                           else _("{name} website", name=site.ps_name(i))) for i in site.ps.values()],
                     key=lambda x: alpha(x["name"]))
    calendar = dict(events=site.application_dates, options=options,
                    start_terms=sorted({r["intake"] for r in site.application_dates}),
                    cycles=sorted({r["cycle"] for r in site.application_dates}))
    paths["program-browse"].append(HUB + "dates/")
    page(HUB + "dates/", dates, "ps-dates", "ps-dates.html", [(hub, HUB), (dates, None)],
         _("Check application and offer dates by intake, applicant group and institution."), heading=dates, **calendar)
    common = dict(n=len(approvals), colleges=len(data["colleges"]), institutions=len(site.ps))
    for slug, title, kind, intro in [
        ("", hub, "ps-hub", _("Find a college or university, explore approved programs and plan your next steps.")),
        ("shortlist/", _("Postsecondary shortlist"), "ps-saved", _("Institutions and programs you save stay in this browser on this device.")),
        ("coverage/", _("Postsecondary data coverage"), "ps-coverage", _("What the lists cover and where information is still missing.")),
    ]:
        path = HUB + slug
        if slug != "shortlist/":
            paths["program-browse"].append(path)
        trail = [(hub, HUB), (title, None)] if slug else [(hub, None)]
        page(path, title, kind, "ps-hub.html", trail, intro, heading=title, intro=intro, cards=cards, starts=starts,
             resource_counts=Counter(kind for item in directory for kind in item["links"]),
             degree_counts=dict(programs=sum(len(d["programs"]) for d in site.degrees.values()), listed=sum(bool(d["programs"]) for d in site.degrees.values()),
                                linked=sum(not d["programs"] for d in site.degrees.values())),
             status_counts=dict(programs=sum(len({(r["name"], r["credential"]) for r in d["rows"]}) for d in site.college_status.values()),
                                colleges=sum(bool(d["rows"]) for d in site.college_status.values())),
             coverage=data["coverage"], summary=summary, **calendar, **common)

    for label, root, sections, lookup in [(field_title, FIELDS, groups, by_field),
                                           (credential_title, CREDENTIALS, creds, by_cred)]:
        paths["program-browse"].append(root)
        page(root, label, "ps-browse", "ps-browse.html", [(hub, HUB), (label, None)],
             _("Browse Ontario college approvals by field or credential."), heading=label, groups=sections)
        for g in sections:
            items = lookup[g["path"]]
            pages = [page_path(g["path"], n + 1) for n in range((len(items) + PAGE_SIZE - 1) // PAGE_SIZE)]
            paths["program-browse"].extend(pages)
            for index, path in enumerate(pages):
                start = index * PAGE_SIZE
                heading = g["title"]
                title = heading if index == 0 else _("{title} · Page {page}", title=heading, page=index + 1)
                page(path, title, "ps-browse", "ps-browse.html", [(hub, HUB), (label, root), (heading, None)],
                     _("Approved college programs in Ontario · {title}", title=title), heading=heading, group=g,
                     items=items[start:start + PAGE_SIZE], pages=pages, current=index + 1)

    earnings, searches = ps_earnings_view.for_approvals(site), ps_program_search.load(site.ps)
    for p in approvals:
        paths["college-programs"].append(p["path"])
        same = by_cip[p["cip"]]
        related = [other for other in same if other is not p][:6]
        inst = site.ps[p["college_id"]]
        label = f"{p['title']} · {p['cred']['title']} · {p['college']} · APS {p['aps']}"
        save("approval:" + p["approval_id"], p["path"], label, inst["website"],
             sector="college", institution=inst["id"], **({"statuses": s, "checked": site.college_status[inst["id"]]["read"]} if (s := ps_status.short(site, inst["id"], p["approval_id"])) else {}))
        page(p["path"], label, "ps-approval", "ps-approval.html", [(hub, HUB), (search, PROGRAMS), (p["title"], None)],
             _("{program} at {college}. Check the credential, field and approval record with the college.", program=p["title"], college=p["college"]),
             p=p, inst=inst, intake_status=ps_status.approval(site, inst["id"], p["approval_id"]), related=related, label=label, career=related_careers.get(p["approval_id"]),
             earn=earnings.get((p["credential"], p["cip"][:2])), program_search=ps_program_search.link(searches.get(inst["id"]), p, lang))
    for row in data["retired"]:
        inst = site.ps[row["college_id"]]
        path = PROGRAMS + row["approval_id"] + "/"
        listed = datetime.strptime(row["last_listed"], "%B %Y")
        last = _("{month} {year}", month=_(listed.strftime("%B")), year=listed.year)
        label = f"{row['aps_title']} · {site.ps_name(inst)} · APS {row['aps']} · {last}"
        save("approval:" + row["approval_id"], path, label, inst["website"], retired=True)
        page(path, label, "ps-archive", "ps-approval.html", [(hub, HUB), (search, PROGRAMS), (row["aps_title"], None)],
             label, p=row, inst=inst, last=last, label=label)
    return paths
