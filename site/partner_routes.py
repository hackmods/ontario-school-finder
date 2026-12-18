"""Partner pathways page. Provider-private records never enter template context."""
import i18n
from i18n import _
from pipeline.partner_feeds import public_records

PATH = "/postsecondary/partner-pathways/"


def render(site, page, hub, paths):
    records = public_records(site.ps, site.cprog.get("colleges", {}))
    for category, rows in records.items():
        for row in rows:
            for key in ("program",) if category != "transfers" else ("origin", "receiving"):
                program = row[key]
                inst = site.ps[program["institution"]]
                row[key] = dict(program, institution_name=site.ps_name(inst),
                                institution_path=site.ps_href(inst))
            if row.get("campus"):
                owner = site.ps[row["program"]["institution"]]
                row["campus_name"] = next(c["name"] for c in owner["campuses"]
                                          if c.get("campus_id") == row["campus"])
        rows.sort(key=lambda row: row["origin" if category == "transfers" else "program"]["title"][i18n.CURRENT.lang].casefold())
    title = _("Transfer, admissions and continuing education")
    intro = _("Find the official steps to check program availability, transfer credit and short courses.")
    paths["program-browse"].append(PATH)
    page(PATH, title, "ps-partner", "ps-partner-pathways.html",
         [(hub, "/postsecondary/"), (title, None)], intro,
         heading=title, intro=intro, records=records)
