"""The undergraduate programs each university's own website listed on the day two readers checked it.

Facts only: the name, the credential, the program's address and the date. No descriptions, requirements, averages or
admission codes. A listing never says a program is taking applications.

site/post-secondary/publishing.json is the removal switch: a school set to "link" loses its rows from every page, the
search and the saved data at the next build, and keeps only a link to its own list."""
from datetime import date, datetime
import json
from pathlib import Path
import re
import unicodedata
from urllib.parse import urlsplit

from .application_dates import TORONTO

MODES = ("list", "link")
# the two readings that found no list say why; the page tells the reader the same thing
REASONS = ("refused", "no-list", "terms")
# a university whose program pages live on a second domain of its own
OTHER_HOSTS = {"toronto-metropolitan-university": ("torontomu.ca", "ryerson.ca"), "universite-de-l-ontario-francais": ("uontario.ca", "uof.ca")}

# This site's own grouping, by words in the program's name (English | French). A program can be in several groups or none.
AREAS = (
    ("arts", "Arts, design and media", r"art|arts|design|music|musique|theatre|drama|dance|danse|film|cinema|media|medias|photograph\w*|acting|printmaking|curatorial|advertising|animation|visual|visuels?|fashion|perform\w*|studio|illustration|sculpture|painting|game|jeux|architect\w*|craft|jewellery|creative|creation"),
    ("business", "Business and economics", r"business|commerce|account\w*|comptab\w*|finance|financ\w*|marketing|management|gestion|administration|affaires|econom\w*|entrepreneur\w*|human resources|ressources humaines|hospitality|tourism|tourisme|retail|actuarial|supply chain|real estate|bba|bcom"),
    ("computing", "Computing and data", r"comput\w*|informati\w*|software|logiciel|data|donnees|cyber\w*|artificial intelligence|intelligence artificielle|networking|bioinformatics|human computer|algorithms|network\w*|internet|user experience|digital technolog\w*|coding|game develop\w*"),
    ("education", "Education and teaching", r"education\w*|teaching|adult learning|teacher|enseignement|pedagog\w*|early childhood|petite enfance|concurrent|bed"),
    ("engineering", "Engineering", r"engineer\w*|genie|mechatronic\w*|robotic\w*|ingenierie"),
    ("environment", "Environment, agriculture and food", r"environment\w*|environnement\w*|ecolog\w*|agricult\w*|agri\w*|food|aliment\w*|forest\w*|geograph\w*|earth|terre|geolog\w*|geoscien\w*|climat\w*|sustainab\w*|water|marine|wildlife|conservation|horticult\w*|plant|animal|equine|crop"),
    ("health", "Health and medicine", r"health\w*|sante|medic\w*|md|human kinetics|immunolog\w*|pathobiolog\w*|exceptionality|nursing|infirmier\w*|kinesiolog\w*|pharma\w*|nutrition|biomedical|biomedic\w*|dent\w*|optometr\w*|veterinar\w*|midwif\w*|physio\w*|ergotherap\w*|paramedic\w*|gerontolog\w*|naturopath\w*|radiation|public health|human biology|orthophonie|audiolog\w*"),
    ("humanities", "Humanities and languages", r"english|french|francais\w*|history|histoire|renaissance|civilizations?|buddhist|psycholinguistics|philosoph\w*|classic\w*|classiques?|latin|greek|linguisti\w*|langu\w*|literatur\w*|litterature|lettres|relig\w*|theolog\w*|spanish|espagnol|german|allemand|italian\w*|italien|medieval|humanit\w*|writing|redaction|translation|traduction|celtic|jewish|islamic|hispanic|chinese|japanese|korean|portuguese|russian|slavic|ukrainian|cultur\w*|heritage|museum|archaeolog\w*|ancient"),
    ("law", "Law, justice and public service", r"law|legal|droit|juris\w*|jd|crimin\w*|justice|police|policing|human rights|victim\w*|dispute|paralegal|public policy|public administration|politiques? publiques?|public affairs|securit\w*|emergency"),
    ("sciences", "Science and mathematics", r"scien\w*|geoscien\w*|nanophysics|paleontolog\w*|immunolog\w*|biolog\w*|bio\w*|chemi\w*|chimi\w*|physic\w*|physique|math\w*|statisti\w*|astronom\w*|astrophysic\w*|neuroscience\w*|microbiolog\w*|genetic\w*|molecular|zoolog\w*|botan\w*|toxicolog\w*|optimization|combinatorics|geomatic\w*|geophysic\w*"),
    ("social", "Social sciences and society", r"psycholog\w*|sociolog\w*|anthropolog\w*|politic\w*|politique\w*|social\w*|international|indigenous|autochtone\w*|gender|genre|women\w*|femmes|sexual\w*|sexuality|development|developpement|global|mondiale?s?|africa\w*|american|europe\w*|caribbean|diaspora|anishinaabe\w*|city|society|public relations|employment relations|black|asian|canadian|canadienne\w*|child\w*|enfance|family|disabilit\w*|labour|labor|urban|communicat\w*|journalis\w*|leadership|peace|conflict|equity|aging|recreation|sport"),
)
_AREAS = [(key, re.compile(rf"\b(?:{words})\b")) for key, _, words in AREAS]
AREAS_FR = {"arts": "Arts, design et médias", "business": "Affaires et économie", "computing": "Informatique et données", "education": "Éducation et enseignement",
            "engineering": "Génie", "environment": "Environnement, agriculture et alimentation", "health": "Santé et médecine", "humanities": "Sciences humaines et langues",
            "law": "Droit, justice et service public", "sciences": "Sciences et mathématiques", "social": "Sciences sociales et société"}


def fold(text: str) -> str:
    text = "".join(c for c in unicodedata.normalize("NFKD", text or "") if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text.lower().replace("œ", "oe")).split())


def slug(text: str) -> str:
    return fold((text or "").replace("&", " and ")).replace(" ", "-")


def keys(uid: str, programs: list[dict]) -> list[str]:
    """One key per row for saved shortlists: the name, because credentials and addresses change more often between readings.

    Rows that share a name add "~" and their address, or their credential where the address is shared too."""
    groups = {}
    for row in programs:
        groups.setdefault(slug(row["name"]), []).append(row)
    out = {}
    for base, rows in groups.items():
        paths = [slug(re.sub(r"/index\.html?$", "", urlsplit(r.get("url") or "").path)) for r in rows]
        creds = [slug(r.get("credential")) for r in rows]
        marks = next((m for m in (paths, creds, [f"{p}.{c}" for p, c in zip(paths, creds)]) if len(set(m)) == len(rows)), None)
        if not base or marks is None:
            raise ValueError(f"{uid}: {rows[0]['name']} needs a name, address or credential that tells it apart")
        for row, mark in zip(rows, marks):
            out[id(row)] = base if len(rows) == 1 else f"{base}~{mark}"
    return [out[id(row)] for row in programs]


def areas(name: str) -> list[str]:
    text = fold(name)
    return [key for key, words in _AREAS if words.search(text)]


def own_host(url: str, inst: dict) -> bool:
    p = urlsplit(url)
    hosts = (urlsplit(inst["website"]).hostname.removeprefix("www."), *OTHER_HOSTS.get(inst["id"], ()))
    return (p.scheme == "https" and p.username is None and bool(p.hostname)
            and any(("." + p.hostname).endswith("." + h) for h in hosts) and not re.search(r"[?&](utm_|gclid|fbclid)", url))


def check(uid: str, data: dict, inst: dict, today: date) -> None:
    if data["id"] != uid or inst["type"] != "university":
        raise ValueError(f"{uid}: not a university in the directory")
    if not own_host(data["list_url"], inst):
        raise ValueError(f"{uid}: the list must be on the university's own site")
    if not date.fromisoformat(data["read"]) <= date.fromisoformat(data["checked_on"]) <= today:
        raise ValueError(f"{uid}: check the reading dates")
    if data["reason"] is not None:
        if data["reason"] not in REASONS or data["programs"]:
            raise ValueError(f"{uid}: a school with no list needs a known reason and no rows")
        return
    readers = {data[k].strip().casefold() for k in ("read_by", "checked_by")}
    if len(readers) != 2 or "" in readers:
        raise ValueError(f"{uid}: two readers required")
    if not data["programs"]:
        raise ValueError(f"{uid}: no programs and no reason")
    seen = set()
    for row in data["programs"]:
        if set(row) - {"name", "name_fr", "credential", "url", "lang"}:
            raise ValueError(f"{uid}: only the name, credential, address and language are kept: {row['name']}")
        name, cred, url = row["name"], row.get("credential"), row.get("url")
        if not name or name != " ".join(name.split()) or "<" in name or len(name) > 160 or row["lang"] not in ("en", "fr"):
            raise ValueError(f"{uid}: check the name {name!r}")
        if cred is not None and (cred != " ".join(cred.split()) or not cred or "<" in cred or len(cred) > 160):
            raise ValueError(f"{uid}: check the credential of {name}")
        if url and not own_host(url, inst):
            raise ValueError(f"{uid}: {name} must link to the university's own site")
        key = (name, cred, url)
        if key in seen:
            raise ValueError(f"{uid}: {name} is listed twice")
        seen.add(key)
    keys(uid, data["programs"])


def load(folder: Path, publishing: dict, institutions: dict, today: date | None = None) -> dict[str, dict]:
    """Every university, with its rows only where publishing.json says "list" and two readers found one."""
    today = today or datetime.now(TORONTO).date()
    schools = publishing["schools"]
    if set(schools) != set(institutions) or any(v not in MODES for v in schools.values()):
        raise ValueError("publishing.json must set every college and university to list or link")
    universities = {k for k, i in institutions.items() if i["type"] == "university"}
    files = {p.stem: p for p in Path(folder).glob("*.json")}
    if set(files) != universities:
        raise ValueError(f"degree-programs needs one file per university: {sorted(set(files) ^ universities)}")
    out = {}
    for uid, path in sorted(files.items()):
        data = json.loads(path.read_text(encoding="utf-8"))
        check(uid, data, institutions[uid], today)
        if schools[uid] == "link":
            data = dict(data, programs=[], reason=data["reason"] or "terms")
        out[uid] = dict(data, programs=sorted((dict(r, key=key, areas=areas(" ".join(filter(None, (r["name"], r.get("name_fr"))))))
                                               for r, key in zip(data["programs"], keys(uid, data["programs"]))),
                                              key=lambda r: (fold(r["name"]), fold(r.get("credential") or ""))))
    return out
