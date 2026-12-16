"""Static, bilingual projections of the reviewed college inventory. No delivery is inferred."""
from collections import Counter, defaultdict
from datetime import datetime
import re
import unicodedata

import display
import i18n
from i18n import _

HUB = "/postsecondary/"
PROGRAMS = "/colleges-universities/programs/"
FIELDS = HUB + "fields/"
CREDENTIALS = HUB + "credentials/"
PAGE_SIZE = 90


def alpha(s):
    return unicodedata.normalize("NFKD", s).casefold()


def fields(data):
    counts = Counter()
    for mix in data["cip_families"].values():
        counts.update(mix)
    return sorted((dict(code=k, title=data["cip_titles"][k][i18n.CURRENT.lang], n=n,
                        path=f"{FIELDS}2021/{k}/") for k, n in counts.items()), key=lambda r: alpha(r["title"]))


def page_path(base, page):
    return base if page == 1 else f"{base}page/{page}/"


def render(site):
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

    def save(key, path, label, source, retired=False):
        record = site.saved_index.setdefault(key, dict(path=path, source=source, retired=retired))
        record[lang] = label

    def page(path, title, kind, template, crumbs, description, **ctx):
        site.render(path[1:] + "index.html", template, title=title, page_kind=kind,
                    description=description, crumbs=crumbs, trail=crumbs, date=date, source=src, **ctx)

    for inst in site.ps.values():
        save("institution:" + inst["id"], site.ps_href(inst), site.ps_name(inst), inst["website"])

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
    creds = [dict(c, n=len(by_cred[c["path"]])) for c in credentials.values() if c["path"] in by_cred]
    cards = [
        ("building", _("Colleges and universities"), _("Find campuses, fees and admissions information."), "/colleges-universities/"),
        ("book", field_title, _("Browse approved programs by subject."), FIELDS),
        ("layers", credential_title, _("Explore certificates, diplomas and degrees."), CREDENTIALS),
        ("heart", _("Postsecondary shortlist"), _("Revisit and print the choices saved on this device."), HUB + "shortlist/"),
        ("school", _("After high school"), _("Read about apprenticeships, transfers and financial aid."), "/guides/after-high-school/"),
        ("chart", _("Data and sources"), _("Check coverage, download the lists and review definitions."), HUB + "coverage/"),
    ]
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
        page(path, title, kind, "ps-hub.html", trail, intro, heading=title, intro=intro, cards=cards,
             coverage=data["coverage"], **common)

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

    for p in approvals:
        paths["college-programs"].append(p["path"])
        same = by_cip[p["cip"]]
        related = [other for other in same if other is not p][:6]
        inst = site.ps[p["college_id"]]
        label = f"{p['title']} · {p['cred']['title']} · {p['college']} · APS {p['aps']}"
        save("approval:" + p["approval_id"], p["path"], label, inst["website"])
        page(p["path"], label, "ps-approval", "ps-approval.html", [(hub, HUB), (search, PROGRAMS), (p["title"], None)],
             _("{program} at {college}. Check the credential, field and approval record with the college.", program=p["title"], college=p["college"]),
             p=p, inst=inst, related=related, label=label)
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
