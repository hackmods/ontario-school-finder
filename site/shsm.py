"""The Specialist High Skills Major guide: a page for each sector in the Ministry's list, naming every school that has it."""
from collections import defaultdict
import json
from pathlib import Path
import unicodedata

import cities
import family
import i18n
from i18n import _
from pipeline.shsm_sectors import CODES

HUB = "/guides/shsm/"
DATA = Path(__file__).resolve().parent / "data" / "shsm.json"
# everyday words for a sector, in both languages, so "cooking" finds Hospitality and Tourism: for the search box only, never shown
WORDS = {
    "ag": "farming farm farmer veterinary veterinarian animals livestock crops ferme fermier elevage animaux cultures veterinaire",
    "ac": "music drama theatre dance film photography media graphic design fashion acting musique danse cinema photographie mode graphisme",
    "av": "pilot flying plane airplane aircraft drone space pilote avion espace",
    "bu": "accounting marketing finance entrepreneurship retail office economics comptabilite finances entrepreneuriat vente commerce",
    "co": "trades carpenter carpentry woodworking plumber plumbing electrician electrical welding welder roofing building hvac metiers charpentier charpenterie menuiserie menuisier plombier plomberie electricien soudure batiment",
    "en": "power solar wind electricity nuclear hydro renewable electricite solaire eolien nucleaire",
    "ev": "environmental climate nature ecology conservation wildlife sustainability climat ecologie faune",
    "fp": "baking bakery butcher meat boulangerie boucher viande",
    "fo": "trees lumber wood logging arbres bois foret",
    "hw": "nursing nurse doctor medical medicine healthcare dental paramedic physiotherapy infirmier infirmiere soins medecin medecine dentaire",
    "hl": "gardening garden plants landscape flowers florist greenhouse jardinage jardin plantes paysage fleurs serre",
    "ht": "cooking cook chef culinary baking hotel restaurant travel cuisine cuisinier culinaire culinaires hotellerie restauration voyage patisserie",
    "ic": "it ict ti computers coding programming software tech robotics gaming cybersecurity informatique ordinateurs codage programmation logiciel robotique jeux",
    "ju": "police law legal lawyer firefighter paramedic security policier droit avocat pompier ambulancier",
    "ma": "trades machinist machining welding welder robotics engineering factory metiers usinage soudure soudeur robotique genie ingenierie usine",
    "mi": "mine geology minerals geologie mineraux",
    "np": "nonprofit teacher teaching daycare childcare charity social community enseignant enseignement garderie benevolat communautaire",
    "sp": "fitness hockey athletics coaching recreation kinesiology entrainement loisirs kinesiologie",
    "tr": "cars car auto automotive mechanic truck trucks trucking driver driving automobile mecanique mecanicien camion camions camionneur conduite",
}
LEVEL = {"elementary": "E", "secondary": "S", "both": "B"}  # the codes the map popup reads (lib.js levelName)


def alpha(s):
    """A to Z without accents or periods, so "Énergie" comes before "Environnement" and "St. Jean" sits with "St Jean"."""
    return "".join(c for c in unicodedata.normalize("NFKD", s.replace(".", "")) if not unicodedata.combining(c)).casefold()


def sectors(schools, listed):
    """Sector (the Ministry's English name) -> its rows, linked or not. ``listed`` is site/data/shsm.json, whose
    unmatched schools have rows but no page."""
    out = defaultdict(list)
    for s in schools.values():
        for p in ((s["programs"] or {}).get("shsm") or {}).get("sectors", []):
            # a point inside a community or postal area is measured to, never drawn as the school's pin (maps.js, pk "c")
            rough = s.get("point_kind") in ("community", "postal")
            out[p["sector"]].append(dict(id=s["bsid"], href=f"/school/{s['bsid']}/", name=s["name"], city=s["city"], board=s["board_number"],
                                         board_name=s["board_name"], years=p["years"], language=p["language"], system=s["system"], level=s["level"],
                                         grades=s["grades"], point=None if s.get("lat") is None else (s["lon"], s["lat"]), rough=rough))
    names = {s["board_number"]: s["board_name"] for s in schools.values()}
    for s in listed["unmatched"]:
        for p in s["sectors"]:
            out[p["sector"]].append(dict(id=s["number"], href=None, name=s["name"], city=s["city"], board=s["board_number"] or s["board"],
                                         board_name=names.get(s["board_number"], s["board"]), board_given=s["board"], years=p["years"],
                                         language=p["language"], point=None))
    return out


def slugs(names):
    """The address of each sector, from its English name in both languages. Two that meet would overwrite each other."""
    out = {name: cities.slug(name) for name in names}
    if len(set(out.values())) != len(out) or not all(out.values()):
        raise SystemExit(f"shsm: two sectors share an address, or one has none: {out}")
    return out


def by_board(rows):
    groups = defaultdict(list)
    for r in rows:
        groups[r["board"]].append(r)
    out = [dict(number=k, name=v[0]["board_name"], linked=any(r["href"] for r in v), system=next((r["system"] for r in v if r["href"]), None),
                rows=sorted(v, key=lambda r: (alpha(r["name"]), r["id"]))) for k, v in groups.items()]
    return sorted(out, key=lambda b: alpha(b["name"]))


def load(schools):
    """What the guide, the school and board pages and search share, so that they give the same addresses and counts."""
    if not DATA.exists():
        raise SystemExit("site/data/shsm.json is missing: run the pipeline first")
    listed = json.loads(DATA.read_text(encoding="utf-8"))
    found = sectors(schools, listed)
    at = defaultdict(set)
    for rows in found.values():
        for r in rows:
            at[r["board"]].add(r["id"])
    return dict(listed=listed, found=found, path=slugs(found), boards={board: len(ids) for board, ids in at.items()})


def search_sectors(shared):
    """The sectors for the search page's script, A to Z in the page's language: code in the index, address and name."""
    return {"year": shared["listed"]["year"], "sectors": [{"c": CODES[name], "s": shared["path"][name], "n": _(name)}
                                                          for name in sorted(shared["found"], key=lambda name: alpha(_(name)))]}


def render(site, listing):
    """Adds the guide's card to ``listing`` and returns the slugs under /guides/ for the sitemap."""
    listed, found, path = (site.shsm[k] for k in ("listed", "found", "path"))
    title = _("Specialist High Skills Major (SHSM)")
    desc = _("Find the Ontario high schools that list a Specialist High Skills Major in each career sector, by school board or nearest first.")
    guides = list(listing)
    listing.append(dict(slug="shsm", title=title, desc=desc))
    cards = sorted((dict(name=_(name), words=WORDS[CODES[name]], slug=path[name], n=len(rows), boards=by_board(rows)) for name, rows in found.items()), key=lambda c: alpha(c["name"]))
    boards = {b["number"]: b["name"] for c in cards for b in c["boards"]}
    boards = sorted(boards.items(), key=lambda b: alpha(b[1]))
    shared = dict(page_kind="guide", listed=listed, source=site.sources[listed["source_id"]])

    site.render(HUB[1:] + "index.html", "guide-shsm.html", title=title, description=desc, crumbs=[(_("Guides"), "/guides/"), (title, None)],
                intro=_(family.PROGRAM_HELP["shsm"]), cards=cards, boards=boards, guides=guides, **shared)
    for c in cards:
        points = [{"id": r["id"], "n": r["name"], "sys": r["system"], "x": round(r["point"][0], 5), "y": round(r["point"][1], 5), "l": LEVEL.get(r["level"], "U"),
                   "g": r["grades"], "c": r["city"], **({"pk": "c"} if r["rough"] else {})} for b in c["boards"] for r in b["rows"] if r["point"]]
        rows = [r for b in c["boards"] for r in b["rows"]]
        site.render(f"{HUB[1:]}{c['slug']}/index.html", "guide-shsm-sector.html", map=True, title=_("{sector}: SHSM schools in Ontario", sector=c["name"]),
                    description=_("Ontario high schools that list the {sector} Specialist High Skills Major in {year}, by school board, with the city and how long each program has run.",
                                  sector=c["name"], year=listed["year"]),
                    crumbs=[(_("Guides"), "/guides/"), (title, HUB), (c["name"], None)], hub=title, sector=c, board_options=[(b["number"], b["name"]) for b in c["boards"]], others=[x for x in cards if x is not c],
                    languages=sorted({r["language"] for r in rows if r["language"]}), no_page=sum(not r["href"] for r in rows),
                    no_pin=sum(not r["point"] or r["rough"] for r in rows if r["href"]),
                    map_json=json.dumps({"schools": points}, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"), **shared)
    return ["shsm"] + [f"shsm/{c['slug']}" for c in cards]
