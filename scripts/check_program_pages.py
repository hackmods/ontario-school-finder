"""Check college approvals and university discovery against their separate source inventories."""
from collections import Counter, defaultdict
import csv
from html import unescape
import json
import os
from pathlib import Path
import re
from xml.etree import ElementTree as ET


PROGRAMS = "/colleges-universities/programs/"
HUB = "/postsecondary/"
FIELDS = HUB + "fields/"
CREDENTIALS = HUB + "credentials/"
LANGUAGES = {"en": "", "fr": "/fr"}
PAGE_SIZE = 90
SITEMAP = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9", "html": "http://www.w3.org/1999/xhtml"}
TAG = re.compile(r"<(link|meta|a|html)\b([^>]+)>", re.I)
ATTR = re.compile(r"""([\w:-]+)=(?:"([^"]*)"|'([^']*)')""")
PAGER = re.compile(r'<nav\b[^>]*class="ps-pager"[^>]*>(.*?)</nav>', re.S)
UNSUPPORTED_FIELDS = re.compile(r'"(?:educationalProgramMode|courseMode|courseSchedule|applicationStartDate|applicationDeadline)"\s*:')
APPROVAL_NOTICE = "Approved by the Ministry"
APPROVAL_ADVICE = "Ask the college whether it’s taking students this year."
EARNINGS_BADGE = "All Ontario graduates in this field, not this program"
EARNINGS = re.compile(r'<div data-outcome="earnings"[^>]*>(.*?)</div>', re.S)
EARNINGS_FIGURE = re.compile(r'<strong class="tnum big">([^<]+)</strong>')
# Statistics Canada's category for each Ministry credential, and the note that goes with the category. Kept apart from the
# site's own table on purpose, so a change there has to be made here too.
EARNINGS_CATEGORY = {"Certificate": "3", "Diploma": "4", "Advanced Diploma": "4", "Graduate Certificate": "5",
                     "Bachelor's degree (Baccalaureate)": "7", "Master's degree": "11"}
EARNINGS_NOTE = {"4": "This covers two-year diplomas and three-year advanced diplomas together.",
                 "5": "This covers graduate certificates and other programs taken after a certificate or diploma.",
                 "7": "This covers bachelor’s degrees from colleges and universities together."}
SUBJECTS_CAUTION = "Universities that reported students in these subjects in {year}. It doesn’t show which programs are open or what they require. Check with the university."
SUBJECT_CAUTION = SUBJECTS_CAUTION.replace("these subjects", "this subject")
DELIVERY_CLAIM = re.compile(r"\b(?:open|opens|closed|closes|accept\w*|availab\w*|offer\w*|ouvert\w*|fermée?s?|disponib\w*|offert\w*)\b", re.I)
ARCHIVE_NOTICE = "Last listed in {date}. The latest list does not include this record. Ask the college about its status."


def _attrs(markup):
    return ((tag.lower(), {name.lower(): unescape(double or single) for name, double, single in ATTR.findall(text)})
            for tag, text in TAG.findall(markup))


def _links(markup):
    return [attrs["href"] for tag, attrs in _attrs(markup) if tag == "a" and "href" in attrs]


def _approval_links(links):
    return Counter(href for href in links if any(href.startswith(prefix + PROGRAMS) and href != prefix + PROGRAMS
                                                 for prefix in LANGUAGES.values()))


def _alternate_urls(origin, path):
    return {"en-CA": origin + path, "fr-CA": origin + "/fr" + path, "x-default": origin + path}


def _route(path, lang_prefix):
    return lang_prefix + path


def _html_routes(dist, path):
    return {"/" + file.parent.relative_to(dist).as_posix() + "/"
            for file in (dist / path.lstrip("/")).rglob("index.html")}


def _exact(errors, label, actual, expected):
    missing, extra = expected - actual, actual - expected
    if missing or extra:
        errors.append(f"{label}: missing {len(missing)} {sorted(missing, key=str)[:3]}, unexpected {len(extra)} {sorted(extra, key=str)[:3]}")


def _metadata(errors, html, label, *, origin, path, lang, noindex=False):
    head = html.partition("</head>")[0]
    canonical = []
    alternates = []
    robots = set()
    language = []
    for tag, attrs in _attrs(head):
        if tag == "link" and attrs.get("rel") == "canonical":
            canonical.append(attrs.get("href"))
        if tag == "link" and attrs.get("rel") == "alternate" and "hreflang" in attrs:
            alternates.append((attrs["hreflang"], attrs.get("href")))
        if tag == "meta" and attrs.get("name") == "robots":
            robots.update(re.split(r"[,\s]+", attrs.get("content", "").casefold()))
        if tag == "html":
            language.append(attrs.get("lang", "").split("-")[0])
    expected_canonical = origin + _route(path, LANGUAGES[lang])
    if canonical != [expected_canonical]:
        errors.append(f"{label}: expected canonical {expected_canonical}, found {canonical}")
    if len(alternates) != 3 or dict(alternates) != _alternate_urls(origin, path):
        errors.append(f"{label}: invalid bilingual hreflang alternates")
    if language != [lang]:
        errors.append(f"{label}: HTML language is {language}, expected {lang}")
    if ("noindex" in robots) != noindex:
        errors.append(f"{label}: incorrect robots noindex directive")


def _check_sitemaps(errors, dist, origin, approved, browse):
    partitions = {f"{kind}-{lang}.xml": {origin + _route(path, prefix) for path in pages}
                  for lang, prefix in LANGUAGES.items()
                  for kind, pages in (("college-programs", approved), ("program-browse", browse))}
    index = ET.parse(dist / "sitemap.xml").getroot()
    index_urls = Counter(loc.text for loc in index.findall("sm:sitemap/sm:loc", SITEMAP))
    for name in partitions:
        url = f"{origin}/sitemaps/{name}"
        if index_urls[url] != 1:
            errors.append(f"sitemap index: expected one link to {url}, found {index_urls[url]}")
    checked = set()
    for file in (dist / "sitemaps").glob("*.xml"):
        urls = ET.parse(file).getroot()
        partition = partitions.get(file.name)
        if partition is not None:
            checked.add(file.name)
        found = Counter()
        for entry in urls.findall("sm:url", SITEMAP):
            url = entry.findtext("sm:loc", namespaces=SITEMAP)
            if not url or not url.startswith(origin + "/"):
                if partition is not None:
                    errors.append(f"{file.name}: invalid canonical sitemap location {url!r}")
                continue
            path = url.removeprefix(origin).removeprefix("/fr/")
            path = "/" + path.lstrip("/")
            target = (path.startswith(PROGRAMS) and path != PROGRAMS) or path.startswith(HUB)
            if partition is None:
                if target:
                    errors.append(f"{file.name}: approval or browse URL in the wrong sitemap partition: {url}")
                continue
            found[url] += 1
            alts = [(alt.get("hreflang"), alt.get("href")) for alt in entry.findall("html:link", SITEMAP)
                    if alt.get("rel") == "alternate"]
            if len(alts) != 3 or dict(alts) != _alternate_urls(origin, path):
                errors.append(f"{file.name}: invalid sitemap alternates for {url}")
        if partition is not None:
            _exact(errors, file.name, found, Counter(partition))
    _exact(errors, "sitemap partitions", checked, set(partitions))


def _text(markup):
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", markup.replace("<wbr>", ""))).split())


def _count_text(cell, lang):
    """A headcount as a page must print it: never a suppressed count as a number. _text() turns no-break spaces plain."""
    if cell["note"] == "unpublished":  # several hidden counts together
        return "Count not published " if lang == "en" else "Effectif non publié "
    if cell["n"] is None:
        return "Fewer than 10 " if lang == "en" else "Moins de 10 "
    n = f"{cell['n']:,}" if lang == "en" else f"{cell['n']:,}".replace(",", " ")
    lead = {"en": "At least ", "fr": "Au moins "}[lang] if cell["note"] == "at_least" else ""
    return lead + n + " "


def _subject_routes(errors, lang, data, read, origin, messages, sources):
    """The subject directory, and a page for each subject with a published count at two or more universities."""
    prefix = LANGUAGES[lang]
    root = HUB + "universities/subjects/"
    levels = ("undergraduate", "graduate")

    def has_count(row):
        return any((row[level] or {}).get("n") for level in levels)

    targets = {}
    for code, subject in data["subjects"].items():
        known = [row["id"] for row in subject["rows"] if has_count(row)]
        targets[code] = root + code.replace(".", "-") + "/" if len(known) > 1 else f"/university/{known[0]}/#study"
    pages = {path: code for code, path in targets.items() if path.startswith(root)}
    landing = sources[data["source_id"]]["landing"]
    licence = re.compile(r'<a href="%s">.*?</a>' % re.escape(sources[data["source_id"]]["licence_url"]), re.S)

    def main(path, caution):
        html = read(path)
        _metadata(errors, html, prefix + path, origin=origin, path=path, lang=lang)
        body = html.partition("<main")[2].partition("</main>")[0]
        wanted = " ".join(messages.get(caution, caution).format(year=data["year"]).split())
        text = _text(licence.sub("", body))  # the licence is called "Open Government Licence"
        if text.count(wanted) != 1:
            errors.append(f"{prefix}{path}: expected the availability caution once")
        if claim := DELIVERY_CLAIM.search(text.replace(wanted, "")):
            errors.append(f"{prefix}{path}: says {claim.group()!r} outside the caution")
        if UNSUPPORTED_FIELDS.search(html) or _approval_links(set(_links(html))) or landing not in _links(body):
            errors.append(f"{prefix}{path}: unexpected delivery claim, or no source link")
        return body

    rows = re.findall(r'<li data-subject="([^"]+)"[^>]*>(.*?)</li>', main(root, SUBJECTS_CAUTION), re.S)
    _exact(errors, prefix + root, Counter((code, *_links(row)) for code, row in rows),
           Counter((code, prefix + path) for code, path in targets.items()))
    for code, row in rows:
        if data["subjects"][code][lang] not in _text(row):
            errors.append(f"{prefix}{root}: {code} isn't shown under its title in the file")
    for path, code in pages.items():
        subject = data["subjects"][code]
        body = main(path, SUBJECT_CAUTION)
        if subject[lang] != _text(body.partition("<h1>")[2].partition("</h1>")[0]):
            errors.append(f"{prefix}{path}: the heading isn't the title in the file")
        sections = dict(re.findall(r'<section [^>]*data-level="([^"]+)"[^>]*>(.*?)</section>', body, re.S))
        _exact(errors, f"{prefix}{path} levels", set(sections), {level for level in levels if any(r[level] for r in subject["rows"])})
        for level, section in sections.items():
            cards = re.findall(r'<article [^>]*data-subject-university="([^"]+)"[^>]*>(.*?)</article>', section, re.S)
            cells = {row["id"]: row[level] for row in subject["rows"] if row.get(level)}
            _exact(errors, f"{prefix}{path} {level}", Counter(iid for iid, _ in cards), Counter(cells.keys()))
            for iid, card in cards:
                text = _text(card.partition("</h3>")[2])
                if iid in cells and not (text.startswith(_count_text(cells[iid], lang)) and data["year"] in text
                                         and prefix + f"/university/{iid}/" in _links(card)):
                    errors.append(f"{prefix}{path}: wrong {level} count, year or profile link for {iid}")
        field = {row["id"] for row in data["fields"][subject["series"]]}
        _exact(errors, f"{prefix}{path} elsewhere", Counter(re.findall(r'data-elsewhere="([^"]+)"', body)),
               Counter(field - {row["id"] for row in subject["rows"]}))
        if prefix + HUB + f"universities/fields/{subject['series']}/" not in _links(body):
            errors.append(f"{prefix}{path}: no link up to the field")
    return {root, *pages}


def _field_levels(errors, route, code, html, data):
    """Undergraduate and graduate counts apart; medical residents never under either."""
    shown = set(re.findall(r'data-level-count="([a-z]+)"|<button [^>]*data-value="([a-z]+)"', html))
    found = {a or b for a, b in shown}
    rows = {row["id"]: row for row in data["fields"].get(code, ())}
    if any("residents" in row for row in rows.values()):
        if found or re.search(r"undergraduate|premier cycle", _text(html.partition("<main")[2].partition("</main>")[0]), re.I):
            errors.append(f"{route}: medical residents can't have an undergraduate or graduate label")
        return
    for iid, card in re.findall(r'<article [^>]*data-university="([^"]+)"[^>]*>(.*?)</article>', html, re.S):
        _exact(errors, f"{route} levels for {iid}", set(re.findall(r'data-level-count="([a-z]+)"', card)),
               {level for level in ("undergraduate", "graduate") if rows.get(iid, {}).get(level)})


def _university_routes(errors, dist, origin, lang, institutions, read, sources, subjects, messages):
    prefix = LANGUAGES[lang]
    root = HUB + "universities/"
    non_degree = root + "non-degree/"
    members = defaultdict(list)
    classified = {}
    for iid, inst in institutions.items():
        if inst["type"] != "university":
            continue
        members[root].append(iid)
        for row in (inst.get("detail") or {}).get("fields", []):
            if row["code"] != "89" and row["n"] and row["n"] > 0 and row["note"] != "suppressed":
                members[root + "fields/" + row["code"] + "/"].append(iid)
        for program in inst["non_degree"]:
            classified[iid + "/" + program["id"]] = program
    routes = set(members) | {non_degree}
    degrees = root + "programs/"  # the search over the universities' own program lists
    _metadata(errors, read(degrees), prefix + degrees, origin=origin, path=degrees, lang=lang)
    subject_routes = _subject_routes(errors, lang, subjects, read, origin, messages, sources)
    _exact(errors, prefix + root, _html_routes(dist, prefix + root), {prefix + path for path in routes | subject_routes | {degrees}})
    for path in sorted(routes):
        html = read(path)
        _metadata(errors, html, prefix + path, origin=origin, path=path, lang=lang)
        links = set(_links(html))
        if UNSUPPORTED_FIELDS.search(html) or _approval_links(links):
            errors.append(f"{prefix}{path}: unexpected delivery or college approval claim")
        if path == non_degree:
            records = re.findall(r'<article [^>]*data-record="([^"]+)"[^>]*>(.*?)</article>', html, re.S)
            _exact(errors, prefix + path, Counter(key for key, _ in records), Counter(classified.keys()))
            for key, card in records:
                row = classified[key]
                source = sources[row["source_id"]]
                if (source["landing"] not in _links(card) or source["published"][:4] not in card
                        or row["cip"] not in card or row[lang] not in unescape(card.replace("<wbr>", ""))):
                    errors.append(f"{prefix}{path}: missing classification or evidence for {key}")
            continue
        cards = re.findall(r'<article [^>]*data-university="([^"]+)"[^>]*>(.*?)</article>', html, re.S)
        _exact(errors, prefix + path, Counter(iid for iid, _ in cards), Counter(members[path]))
        if path == root and any(prefix + p not in links for p in (routes - {root}) | {root + "subjects/"}):
            errors.append(f"{prefix}{root}: missing university browse links")
        if path.startswith(root + "fields/"):
            _field_levels(errors, prefix + path, path.split("/")[-2], html, subjects)
        for iid, card in cards:
            inst = institutions[iid]
            required = {prefix + "/university/" + iid + "/", inst["admissions_url"] or inst["website"]}
            residency = any("residents" in row for row in subjects["fields"].get(path.split("/")[-2], ()))
            if inst.get("academic_resource") and not (residency and inst["academic_resource"]["kind"] == "programs"):
                required.add(inst["academic_resource"]["url"])
            detail = inst.get("detail")
            if detail and any(r["n"] and r["code"] != "89" for r in detail["fields"]):
                required.add(sources[detail["source_id"]]["landing"])
                if detail["year"] not in card:
                    errors.append(f"{prefix}{path}: missing enrolment year for {iid}")
            if missing := required - set(_links(card)):
                errors.append(f"{prefix}{path}: missing {iid} links {missing}")
    return routes | subject_routes | {degrees}


def _check_earnings(errors, route, copy, row, retired, cells, messages):
    """The figure is the table's own for this field and category, with its badge and note; anything else shows no figure."""
    blocks = EARNINGS.findall(copy)
    figures = EARNINGS_FIGURE.findall(copy)
    category = None if retired else EARNINGS_CATEGORY.get(row["credential"])
    field = row["cip"][:2]
    if category is None or not any(field in fields for fields in cells.values()):
        if blocks or figures:
            errors.append(f"{route}: earnings shown for an archived record, an unpaired credential or a field the table doesn't carry")
        return 0
    median = cells.get(category, {}).get(field, {}).get("median")
    shown = [int(re.sub(r"\D", "", figure)) for figure in figures]
    if len(blocks) != 1 or shown != ([] if median is None else [median]):
        errors.append(f"{route}: earnings show {shown} in {len(blocks)} sections, expected {median}")
        return 0
    if median is not None:
        for wording in filter(None, (EARNINGS_BADGE, EARNINGS_NOTE.get(category))):
            if messages.get(wording, wording) not in blocks[0]:
                errors.append(f"{route}: earnings figure without {wording!r}")
    return int(median is not None)


def _check_language(errors, dist, origin, lang, active, archived, owners, groups, institutions, messages, source, sources, subjects, cells):
    prefix = LANGUAGES[lang]
    titles = set()
    figures = 0
    internal_links = {}

    def read(path):
        filename = dist / (_route(path, prefix).lstrip("/") + "index.html")
        if not filename.is_file():
            errors.append(f"{_route(path, prefix)}: no generated page")
            return ""
        html = filename.read_text(encoding="utf-8")
        if path.startswith((PROGRAMS, HUB)):
            for href in re.findall(r'<a\b[^>]*\bhref="(/[^"]*)"', html):
                internal_links.setdefault(href.split("?")[0], prefix + path)
        return html

    detail_paths = set(active) | set(archived)
    detail_routes = _html_routes(dist, prefix + PROGRAMS) - {prefix + PROGRAMS}
    _exact(errors, f"{lang} approval detail pages", detail_routes, {prefix + path for path in detail_paths})
    active_links = {prefix + path for path in active}
    for path in sorted(detail_paths):
        if not (html := read(path)):
            continue
        retired = path in archived
        route = prefix + path
        _metadata(errors, html, route, origin=origin, path=path, lang=lang, noindex=retired)
        # Header and footer language switches point back to both versions of this record.
        page_links = set(_links(html.partition("<main")[2].partition("</main>")[0]))
        related = set(_approval_links(page_links))
        if invalid := (related - active_links) | (related & {route}):
            errors.append(f"{route}: invalid related approval links {sorted(invalid)[:3]}")
        row = archived[path] if retired else active[path]
        title = unescape(html.partition("<title>")[2].partition("</title>")[0])
        if f"APS {row['aps']}" not in title or title in titles:
            errors.append(f"{route}: ambiguous or missing approval title {title!r}")
        titles.add(title)
        college = institutions[row["college_id"]]
        if prefix + f"/college/{row['college_id']}/" not in page_links:
            errors.append(f"{route}: missing owning college profile link")
        copy = unescape(html)
        figures += _check_earnings(errors, route, copy, row, retired, cells, messages)
        if retired:
            wording = messages.get(ARCHIVE_NOTICE, ARCHIVE_NOTICE).split("{date}", 1)[1]
            if wording not in copy or messages.get(APPROVAL_NOTICE, APPROVAL_NOTICE) in copy or college["website"] not in page_links:
                errors.append(f"{route}: missing last-listed wording or official link")
        else:
            notice = messages.get(APPROVAL_NOTICE, APPROVAL_NOTICE)
            advice = messages.get(APPROVAL_ADVICE, APPROVAL_ADVICE)
            if f"<h2>{notice}</h2>" not in copy or advice not in copy or UNSUPPORTED_FIELDS.search(html):
                errors.append(f"{route}: approval details must make intake and delivery verification explicit")
            if (college.get("admissions_url") or college["website"]) not in page_links or source["url"] not in page_links:
                errors.append(f"{route}: missing official admissions or Ministry source link")
    if not figures:
        errors.append(f"{prefix}{PROGRAMS}: no approval page shows an earnings figure")
    for college_id, paths in owners.items():
        path = f"/college/{college_id}/"
        if html := read(path):
            _exact(errors, f"{prefix}{path} approval links", _approval_links(_links(html)),
                   Counter(prefix + approval for approval in paths))
    browse = {HUB, HUB + "coverage/", HUB + "dates/", HUB + "intakes/", HUB + "costs/", HUB + "supports/", HUB + "international/", HUB + "compare/"}
    additions = ("careers", "careers/practical-nursing", "careers/electrician", "careers/automotive-technician", "careers/dental-hygienist",
                 "careers/early-childhood-educator", "careers/paramedic", "careers/personal-support-worker", "careers/plumber",
                 "careers/police-officer", "careers/social-service-worker", "careers/software-developer", "careers/welder",
                 "labour", "trades",
                 "other-pathways", "other-pathways/indigenous-institutes", "other-pathways/career-colleges",
                 "partner-pathways", "research", "research/landscape", "research/dictionary",
                 "research/earnings", "research/cybersecurity")
    browse.update(HUB + path + "/" for path in additions)
    browse.update(HUB + "research/institutions/" + iid + "/" for iid in institutions)
    for path in sorted(browse):
        if html := read(path):
            _metadata(errors, html, prefix + path, origin=origin, path=path, lang=lang)
            if path == HUB:
                targets = {prefix + root for root in groups} | {prefix + HUB + p + "/" for p in (
                    "coverage", "shortlist", "universities", "universities/subjects", "dates", "costs", "supports", "international", "compare",
                    "careers", "other-pathways", "partner-pathways", "research")}
                if missing := targets - set(_links(html)):
                    errors.append(f"{prefix + HUB}: missing hub links {sorted(missing)}")
    if html := read(HUB + "shortlist/"):
        _metadata(errors, html, prefix + HUB + "shortlist/", origin=origin, path=HUB + "shortlist/", lang=lang, noindex=True)
    if html := read(PROGRAMS):
        _metadata(errors, html, prefix + PROGRAMS, origin=origin, path=PROGRAMS, lang=lang)
    for root, sections in groups.items():
        browse.add(root)
        if html := read(root):
            _metadata(errors, html, prefix + root, origin=origin, path=root, lang=lang)
            section_links = Counter(href for href in _links(html) if href.startswith(prefix + root) and href != prefix + root)
            _exact(errors, f"{prefix}{root} group links", section_links, Counter(prefix + path for path in sections))
        tree = {root}
        for group, approvals in sections.items():
            page_count = (len(approvals) + PAGE_SIZE - 1) // PAGE_SIZE
            pages = [group, *(f"{group}page/{n}/" for n in range(2, page_count + 1))]
            tree.update(pages)
            seen = Counter()
            wanted_pager = Counter(prefix + path for path in pages)
            for index, path in enumerate(pages):
                if not (html := read(path)):
                    continue
                route = prefix + path
                _metadata(errors, html, route, origin=origin, path=path, lang=lang)
                approvals_on_page = _approval_links(_links(html))
                seen.update(approvals_on_page)
                expected_count = min(PAGE_SIZE, len(approvals) - index * PAGE_SIZE)
                if approvals_on_page.total() != expected_count:
                    errors.append(f"{route}: expected {expected_count} approval links, found {approvals_on_page.total()}")
                pagers = PAGER.findall(html)
                if bool(pagers) != (page_count > 1):
                    errors.append(f"{route}: incorrect pagination presence")
                for pager in pagers:
                    _exact(errors, f"{route} pager", Counter(_links(pager)), wanted_pager)
                    selected = [attrs.get("href") for tag, attrs in _attrs(pager)
                                if tag == "a" and attrs.get("aria-current") == "page"]
                    if selected != [route]:
                        errors.append(f"{route}: pager must mark the current page")
            _exact(errors, f"{prefix}{group} approval links", seen, Counter(prefix + path for path in approvals))
        browse.update(tree)
        _exact(errors, f"{prefix}{root} generated browse pages", _html_routes(dist, prefix + root),
               {prefix + path for path in tree})
    browse.update(_university_routes(errors, dist, origin, lang, institutions, read, sources, subjects, messages))
    # Check internal links, including the next-step anchors on institution pages.
    anchors = {}
    for href, referring in internal_links.items():
        path, _, fragment = href.partition("#")
        file = dist / path.lstrip("/")
        if path.endswith("/"):
            file /= "index.html"
        if not file.is_file():
            errors.append(f"{referring}: missing target {href}")
        elif fragment:
            if path not in anchors:
                anchors[path] = set(re.findall(r'\bid="([^"]+)"', file.read_text(encoding="utf-8")))
            if fragment not in anchors[path]:
                errors.append(f"{referring}: missing anchor {href}")
    return browse


def _research_downloads(dist, sources):
    """Check the actual static files, including orphaned exports from earlier builds."""
    directory = dist / "data/downloads/postsecondary-research"
    observations = {}
    for lang, prefix in LANGUAGES.items():
        root = directory / lang
        files = {file.relative_to(root).as_posix(): file for file in root.rglob("*.csv")}
        if not files:
            raise ValueError(f"{lang}: no research downloads")
        linked = set()
        pages = dist / (prefix + HUB + "research").lstrip("/")
        for page in pages.rglob("index.html"):
            for url in _links(page.read_text(encoding="utf-8")):
                if url.endswith(".csv"):
                    linked.add(url.removeprefix(f"/data/downloads/postsecondary-research/{lang}/"))
        if linked != files.keys():
            raise ValueError(f"{lang}: missing or unlinked research downloads {sorted(linked ^ files.keys())[:5]}")
        measurements = Counter()
        for name, file in files.items():
            with file.open(encoding="utf-8-sig", newline="") as stream:
                rows = list(csv.DictReader(stream))
            if not rows:
                raise ValueError(f"Empty file: {name}")
            for row in rows:
                source = sources[row["source_id"]]
                if (source.get("licence_status") != "open"
                        or any(not row[key] or row[key] != source[key] for key in ("licence", "licence_url", "retrieved"))
                        or row["source_url"] != (source.get("landing") or source["url"])
                        or not row["source_version"] or row["source_version"] != str(source.get("release") or source.get("year"))
                        or not row["period"]
                        or (not row["value"] and not row["missing_reason"])):
                    raise ValueError(f"{name}: check permission or metadata for {row['source_id']}")
                if any(value.lstrip().startswith(("=", "+", "@", "-")) for value in row.values()):
                    raise ValueError(f"{name}: unsafe spreadsheet cell")
                # Localized column labels and ordering differ. Each observation must still agree.
                measurements[name, tuple(row[k] for k in row if k not in ("dimension_label", "population"))] += 1
        observations[lang] = measurements
    if observations["en"] != observations["fr"]:
        raise ValueError("Bilingual research CSV observations differ")
    print(f"research downloads: {len(files)} files and {sum(measurements.values()):,} rows per language  ok")


def _check_indexes(errors, dist, active, archived, credential_order):
    data_dir = dist / "data"
    search = json.loads((data_dir / "college-programs-index.json").read_text(encoding="utf-8"))
    expected = Counter((row["college_id"], row["credential"], row["cip"], row["approval_id"], row["aps"], row["mtcu"])
                       for row in active.values())
    actual = Counter()
    for college, credential, _title, cip, approval_id, aps, mtcu, *status in search["rows"]:
        if status and not (len(status) == 1 and status[0] and search["colleges"][college].get("sd")):
            errors.append(f"{approval_id}: an intake status needs its college's reading date")
        actual[search["colleges"][college]["id"], credential_order[credential], search["cips"][cip][2],
               approval_id, aps, mtcu] += 1
    _exact(errors, "compact approval search index", actual, expected)
    saved = json.loads((data_dir / "ps-saved.json").read_text(encoding="utf-8"))
    actual_saved = {key: row for key, row in saved.items() if key.startswith("approval:")}
    expected_saved = {"approval:" + row["approval_id"]: (path, is_archive)
                      for rows, is_archive in ((active, False), (archived, True)) for path, row in rows.items()}
    _exact(errors, "shortlist approval index", set(actual_saved), set(expected_saved))
    for key in actual_saved.keys() & expected_saved.keys():
        row = actual_saved[key]
        path, is_archive = expected_saved[key]
        if row.get("path") != path or row.get("retired") != is_archive or not all(row.get(lang) for lang in LANGUAGES):
            errors.append(f"{key}: shortlist must link to the correct bilingual approval detail")


def _check_saved_degrees(errors, root, institutions):
    """Every listed university program can be saved, and a university set to "link" leaves no program behind."""
    data_dir = root / "site" / "dist" / "data"
    saved = json.loads((data_dir / "ps-saved.json").read_text(encoding="utf-8"))
    search = json.loads((data_dir / "degree-programs-index.json").read_text(encoding="utf-8"))
    switch = json.loads((root / "site" / "post-secondary" / "publishing.json").read_text(encoding="utf-8"))["schools"]
    listed, expected = {}, {}
    for iid, inst in institutions.items():
        if inst["type"] != "university":
            continue
        source = json.loads((root / "site" / "post-secondary" / "degree-programs" / f"{iid}.json").read_text(encoding="utf-8"))
        rows = source["programs"] if switch[iid] == "list" else []
        listed["degree-list:" + iid] = {"source": source["list_url"], "checked": source["checked_on"] if rows else None}
        expected[iid] = Counter((row["name"], row.get("url")) for row in rows)
    _exact(errors, "shortlist university lists", {(k, v["source"], v["checked"]) for k, v in saved.items() if k.startswith("degree-list:")},
           {(k, v["source"], v["checked"]) for k, v in listed.items()})
    found, keys = defaultdict(Counter), []
    for uni, name, credential, url, _lang, _areas, key, *_french in search["rows"]:
        iid = search["unis"][uni]["id"]
        found[iid][name, url] += 1
        keys.append(f"degree:{iid}/{key}")
        row = saved.get(keys[-1], {})
        if (row.get("source") != (url or search["unis"][uni]["l"]) or row.get("institution") != iid or row.get("sector") != "university"
                or row.get("path") != f"/university/{iid}/#programs" or name not in row.get("en", "") or not row.get("fr")
                or (credential and credential not in row["en"])):
            errors.append(f"{keys[-1]}: the shortlist must hold this program's bilingual name and its university's page")
    for iid, rows in expected.items():
        _exact(errors, f"university program search for {iid}", found[iid], rows)
    _exact(errors, "shortlist university programs", Counter(key for key in saved if key.startswith("degree:")), Counter(keys))


def _check_intakes(errors, root):
    """The intake finder holds every upcoming status of every college set to "list", and nothing from any other college."""
    data_dir = root / "site" / "dist" / "data"
    index = json.loads((data_dir / "college-intakes-index.json").read_text(encoding="utf-8"))
    switch = json.loads((root / "site" / "post-secondary" / "publishing.json").read_text(encoding="utf-8"))["schools"]
    built = json.loads((root / "site" / "dist" / "build.json").read_text(encoding="utf-8"))["built"][:10]
    words, expected, actual = ("open", "waitlisted", "soon", "closed", "suspended"), set(), set()
    for path in (root / "site" / "post-secondary" / "college-status").glob("*.json"):
        source = json.loads(path.read_text(encoding="utf-8"))
        if switch[source["id"]] == "list":
            expected |= {(source["id"], source["read"], r["name"], r["term"] or "", r["campus"] or "", r["status"])
                         for r in source["rows"] if r["term"] is None or r["term"] + "-01" > built}
    for college, name, _cred, _raw, _url, lines, _approval in index["rows"]:
        c = index["colleges"][college]
        actual |= {(c["id"], c["read"], name, term, campus, words[s]) for term, statuses, campuses in lines for s in statuses for campus in campuses or [""]}
    # a status with no campus shares its line with ones that name theirs, so the campus is compared only where the page shows it
    _exact(errors, "intake finder statuses", {x[:4] + x[5:] for x in actual}, {x[:4] + x[5:] for x in expected})
    _exact(errors, "intake finder campuses", {x for x in actual if x[4]}, {x for x in expected if x[4]})


def _inventory(data):
    active, archived = {}, {}
    owners = {}
    groups = {FIELDS: defaultdict(set), CREDENTIALS: defaultdict(set)}
    version = data["identity_snapshot"]["source"]["cip_version"]
    for college, rows in data["colleges"].items():
        owners[college] = set()
        for row in rows:
            if not row["non_credit"]:
                path = f"{PROGRAMS}{row['approval_id']}/"
                if path in active:
                    raise ValueError(f"duplicate credit approval ID: {row['approval_id']}")
                active[path] = {**row, "college_id": college}
                owners[college].add(path)
                credential = re.sub("[^a-z]+", "-", row["credential"].lower()).strip("-")
                groups[CREDENTIALS][f"{CREDENTIALS}{credential}/"].add(path)
                groups[FIELDS][f"{FIELDS}{version}/{row['cip'][:2]}/"].add(path)
    for row in data["retired"]:
        path = f"{PROGRAMS}{row['approval_id']}/"
        if path in active or path in archived or row["non_credit"]:
            raise ValueError(f"invalid archived credit approval ID: {row['approval_id']}")
        archived[path] = row
    return active, archived, owners, groups


def check(root):
    """Check postsecondary routes, indexes, research exports and links."""
    dist = root / "site" / "dist"
    data_dir = root / "site" / "data"
    origin = os.environ.get("SITE_URL", "https://ontarioschoolfinder.ca").rstrip("/")
    errors = []
    try:
        data = json.loads((data_dir / "college-programs.json").read_text(encoding="utf-8"))
        postsecondary = json.loads((data_dir / "post-secondary.json").read_text(encoding="utf-8"))
        sources = json.loads((data_dir / "sources.json").read_text(encoding="utf-8"))
        cells = json.loads((data_dir / "earnings.json").read_text(encoding="utf-8"))["tables"]["two"]["cells"]
        institutions = {inst["id"]: inst for inst in postsecondary["institutions"]}
        subjects = json.loads((data_dir / "university-subjects.json").read_text(encoding="utf-8"))
        french = {}
        for fragment in sorted((root / "site" / "i18n" / "fr").glob("*.json")):  # the wording can live in any fragment
            french.update(json.loads(fragment.read_text(encoding="utf-8")))
        active, archived, owners, groups = _inventory(data)
        for lang in LANGUAGES:
            browse = _check_language(errors, dist, origin, lang, active, archived, owners, groups, institutions,
                                     french if lang == "fr" else {}, data["source"], sources, subjects, cells)
        _research_downloads(dist, sources)
        _check_sitemaps(errors, dist, origin, set(active), browse)
        _check_indexes(errors, dist, active, archived, data["source"]["credential_order"])
        _check_saved_degrees(errors, root, institutions)
        _check_intakes(errors, root)
    except (OSError, ValueError, KeyError, IndexError, ET.ParseError) as error:
        errors.append(f"Cannot validate postsecondary pages: {error}")
    if errors:
        for message in errors[:25]:
            print(f"MISMATCH {message}")
        if len(errors) > 25:
            print(f"... {len(errors) - 25} additional postsecondary errors")
        return False
    print(f"college programs: {len(active):,} current and {len(archived):,} last-listed details per language, "
          f"{len(browse):,} indexed browse pages per language  ok")
    return True


if __name__ == "__main__":
    raise SystemExit(0 if check(Path(__file__).resolve().parents[1]) else 1)
