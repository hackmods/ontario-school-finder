"""Placing a street address with Natural Resources Canada's geolocator, and checking that the answer is that address.

The geolocator never says "not found". It answers with the nearest thing it knows, and inside the right postal area
that can look right: "314 Ninth Street West, Cornwall" came back as 314 8th Street West, "100 Pertosa Drive, Brampton"
as 100 Archdekin Drive, "100 Niagara College Boulevard, Welland" as 100 Niagara Street. The site says a pin is
"placed from the street address", so an answer places a school or campus only when:

- it is the street address itself (address_level: not the middle of a street or a place name),
- it is on the street asked (same_street: house number, street name, type and direction), and
- it is in the right place (the caller's check: inside the postal area's outline, or naming the town where the postal
  area has no outline).

Every answer is read, not only the first, and when several pass, one that names the town wins (pick).

Used by pipeline.build (provincial schools with no coordinates, and points far outside their postal area),
pipeline.private (private schools) and pipeline.postsecondary (campuses). One request a second. Answers are cached;
an error answer never is (STOP_AFTER_ERRORS stops asking for the rest of a run when the service keeps failing).

The schools' cache (pipeline/cache/geocode.json) is keyed "address|city|postal", as before. An entry written before
every answer was kept holds the first answer only: it stands if it passes, and the address is asked again if not.
New entries keep the first answer's fields at the top (what older code reads) and every answer under "answers"."""
from __future__ import annotations

import json
import re
import time
import unicodedata
from typing import Callable, NamedTuple

from . import config, fetch
from .fetch import SourceUnavailable

GEOCODER = "https://www.geolocator.api.geo.ca/geolocation/en/locate"
ADDRESS_LEVEL = re.compile(r"POSITION|ADDRESS")
STOP_AFTER_ERRORS = 20  # errors in a row: the service is down or refusing us, so stop asking until the next run

# places the geolocator knows only by today's municipality (it answers "City Of Hamilton", not Stoney Creek)
MUNICIPALITY = {"Stoney Creek": "Hamilton", "Mount Hope": "Hamilton", "Ancaster": "Hamilton", "Dundas": "Hamilton", "North York": "Toronto",
                "Scarborough": "Toronto", "Etobicoke": "Toronto", "Haileybury": "Temiskaming Shores", "Sturgeon Falls": "West Nipissing",
                "Ridgetown": "Chatham-Kent", "Simcoe": "Norfolk", "Orleans": "Ottawa", "Kanata": "Ottawa", "Nepean": "Ottawa",
                "King City": "King", "Lindsay": "Kawartha Lakes"}
ABBREV = [(r"\bBlvd\b\.?", "Boulevard"), (r"\bAve\b\.?", "Avenue"), (r"\bRd\b\.?", "Road"), (r"\bDr\b\.?", "Drive"), (r"\bCres\b\.?", "Crescent"),
          (r"\bSt\b\.?(?=\s*(?:[NSEW]\b\.?|North|South|East|West)?\s*$)", "Street"), (r"\bW\b\.?$", "West"), (r"\bE\b\.?$", "East"),
          (r"\bS\b\.?$", "South"), (r"\bN\b\.?$", "North"), (r"\bLakeshore\b", "Lake Shore")]
FRENCH_TYPES = {"boulevard": "Boulevard", "rue": "Street", "avenue": "Avenue", "chemin": "Road", "promenade": "Drive"}


def address_level(hit: dict | None) -> bool:
    """True when the geolocator placed the street address itself.

    When it can't find a street it answers with a place of the same name instead (qualifier LOCATION), which can
    be a different town: "211 Consumers Road, North York" came back as a hamlet 20 km away (2026-11-28, found
    while placing private schools). The middle of a street (INTERPOLATED_CENTROID) is not the address either."""
    return bool(hit and ADDRESS_LEVEL.search(hit.get("precision") or hit.get("qualifier") or ""))


def query_forms(address: str, city: str) -> list[tuple[str, str]]:
    """(address, city) pairs to ask the geolocator, in order: no unit, suite or note in brackets, "1" for "One",
    a French street type moved after the name, then abbreviations spelled out, then today's municipality."""
    a = re.sub(r"\([^)]*\)", " ", address)
    a = re.sub(r"(?:,\s*|\s+)(?:#|unit\b|suite\b)\s*[\w-]+", " ", a, flags=re.I)
    a = re.sub(r"^\s*\w+-(?=\d)", "", a)  # 280-33 City Centre Dr. = unit 280 at 33
    a = re.sub(r"^\s*one\b", "1", a, flags=re.I)
    a = re.sub(r"^(\d+\w?),\s*", r"\1 ", a)
    if m := re.match(r"^(\d+\w?)\s+(boulevard|rue|avenue|chemin|promenade)\s+(.+)$", a.strip(), flags=re.I):
        a = f"{m[1]} {m[3]} {FRENCH_TYPES[m[2].lower()]}"
    a = re.sub(r"\s+", " ", a).strip(" ,")
    full = a
    for pat, rep in ABBREV:
        full = re.sub(pat, rep, full)
    forms = []
    for c in [city, MUNICIPALITY.get(city)]:
        for x in [a, full]:
            if c and (x, c) not in forms:
                forms.append((x, c))
    return forms


def simple(text: str | None) -> str:
    """Lower case, no accents or apostrophes, words split on anything else: "King's College Cir." -> "kings college cir"."""
    t = unicodedata.normalize("NFKD", (text or "").lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", re.sub(r"[’']", "", t)).strip()


# ---------------------------------------------------------------------------
# Is the answer on the street asked?
# ---------------------------------------------------------------------------

# street types as Canada Post and the Ministry's lists write them, French ones included
STREET_TYPES = {
    "street": "street", "str": "street", "rue": "street",
    "road": "road", "rd": "road", "chemin": "road",
    "avenue": "avenue", "ave": "avenue", "av": "avenue",
    "boulevard": "boulevard", "blvd": "boulevard", "boul": "boulevard", "blv": "boulevard",
    "drive": "drive", "dr": "drive", "promenade": "drive",
    "crescent": "crescent", "cres": "crescent", "cresent": "crescent",
    "court": "court", "crt": "court", "ct": "court",
    "way": "way", "place": "place", "pl": "place", "lane": "lane", "ln": "lane",
    "parkway": "parkway", "pkwy": "parkway", "pky": "parkway", "pkw": "parkway",
    "circle": "circle", "cir": "circle", "circ": "circle", "terrace": "terrace", "terr": "terrace",
    "trail": "trail", "trl": "trail", "highway": "highway", "hwy": "highway",
    "private": "private", "pvt": "private", "prvt": "private",
    "sideroad": "sideroad", "sdrd": "sideroad", "line": "line", "townline": "townline",
    "concession": "concession", "conc": "concession", "con": "concession",
}
JOINED = {("side", "road"): "sideroad", ("town", "line"): "townline"}  # written as one word by the geolocator
DIRECTIONS = {"n": "north", "s": "south", "e": "east", "w": "west", "north": "north", "south": "south", "east": "east", "west": "west",
              "nord": "north", "sud": "south", "est": "east", "ouest": "west"}
NUMBER_WORDS = {"one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9",
                "ten": "10", "eleven": "11", "twelve": "12"}
ORDINAL_WORDS = {"first": "1", "second": "2", "third": "3", "fourth": "4", "fifth": "5", "sixth": "6", "seventh": "7", "eighth": "8",
                 "ninth": "9", "tenth": "10", "eleventh": "11", "twelfth": "12", "thirteenth": "13", "fourteenth": "14", "fifteenth": "15",
                 "sixteenth": "16", "seventeenth": "17", "eighteenth": "18", "nineteenth": "19", "twentieth": "20"}
WORDS = {"saint": "st", "mt": "mount", "ft": "fort", "pt": "point", "center": "centre"}
ORDINAL = re.compile(r"^(\d+)(?:st|nd|rd|th|e|er|re|eme|ieme)$")  # 3rd, 9e
RURAL_ROUTE = re.compile(r"\bR\.?\s*R\.?\s*#?\s*\d+\b", re.I)  # RR 1, R.R.#4, RR#6
POSTAL_CODE = re.compile(r"\b[A-Z]\d[A-Z]\s*\d[A-Z]\d\b", re.I)
NOT_STREET = re.compile(r"\b(?:unit|suite|apt|building|bldg|plaza)\b\.?\s*#?\s*(?:\d[a-z0-9]{0,3}|[a-z])\b", re.I)  # "Plaza 1", "Building F", not "Plaza Way"
UNIT_FIRST = re.compile(r"^\s*(?:(?:unit|suite)\s*)?[a-z0-9]{1,6}\s*-\s*(?=\d)", re.I)  # "280-33 City Centre", "Unit C - 11210 Creditview"
MUNICIPAL_WORDS = {"city", "town", "township", "municipality", "county", "village", "of", "the", "ontario", "regional", "region",
                   "district", "united", "counties"}


class Street(NamedTuple):
    number: str            # house number, no leading zeros ("" when the address has none)
    words: tuple           # street-name words, in order
    numbers: tuple         # numbers in the street name, in order, each (number, comes after every word)
    kind: str | None       # street type (the first one given)
    ways: frozenset        # directions
    squash: str            # name and type words run together: "Nebula Star Way" and "Nebula Starway" agree


def street(text: str) -> Street:
    """The parts of "395 Theriault Boulevard" or of a geolocator title ("395 Lonergan Boulevard, City Of Timmins, Ontario").
    Only the part before the first comma counts. "9e Rue" reads as 9 Street, "Ninth Line" as 9 Line, "Side Road" as Sideroad.
    Left out: a rural route ("RR 1"), a postal code, a unit or suite, a single letter ("6120 A Yonge St", "E C Row")."""
    s = re.sub(r"^\s*(\d+\w?),\s*", r"\1 ", text or "").split(",")[0]
    s = UNIT_FIRST.sub("", NOT_STREET.sub(" ", POSTAL_CODE.sub(" ", RURAL_ROUTE.sub(" ", s))))
    toks: list[str] = []
    for w in simple(s).split():
        if toks and (toks[-1], w) in JOINED:
            toks[-1] = JOINED[(toks[-1], w)]
        else:
            toks.append(w)
    items = []  # (what, value)
    for w in toks:
        if w in DIRECTIONS:
            items.append(("way", DIRECTIONS[w]))
        elif w in NUMBER_WORDS or w.isdigit():
            items.append(("num", NUMBER_WORDS.get(w, w)))
        elif w in ORDINAL_WORDS or ORDINAL.match(w):
            items.append(("ord", ORDINAL_WORDS.get(w) or ORDINAL.match(w)[1]))
        elif re.fullmatch(r"\d+[a-z]", w):
            items.append(("unit", w))  # 16B, as in "16B 235 Dixon Road"
        elif len(w) == 1:
            continue
        elif w == "st":
            items.append(("st", w))
        elif w in STREET_TYPES:
            items.append(("type", STREET_TYPES[w]))
        else:
            items.append(("word", WORDS.get(w, w)))
    # "St" is Saint when a name follows it ("St Clair", "St. George Street"), Street otherwise ("Mill St E")
    for i, (what, _) in enumerate(items):
        if what == "st":
            items[i] = ("word", "st") if i + 1 < len(items) and items[i + 1][0] == "word" else ("type", "street")
    number = ""
    if items and items[0][0] == "unit" and len(items) > 1 and items[1][0] == "num":
        items = items[1:]  # a unit before the house number
    if items and items[0][0] in ("num", "unit"):
        number = re.sub(r"\D", "", items[0][1]).lstrip("0") or "0"
        items = items[1:]
        if items and items[0][0] == "num" and items[0][1].lstrip("0") == number:
            items = items[1:]  # "7215 7215 Millcreek Drive"
    last_word = max((i for i, (what, _) in enumerate(items) if what in ("word", "type")), default=-1)
    words = tuple(v for what, v in items if what == "word")
    numbers = tuple((v.lstrip("0") or "0", i > last_word) for i, (what, v) in enumerate(items) if what in ("num", "ord", "unit"))
    kinds = [v for what, v in items if what == "type"]
    ways = frozenset(v for what, v in items if what == "way")
    squash = "".join(v for what, v in items if what in ("word", "type"))
    if not words and not numbers and ways:  # "West Street": the direction is the name
        words, ways = tuple(sorted(ways)), frozenset()
        squash = "".join(words) + squash
    return Street(number, words, numbers, kinds[0] if kinds else None, ways, squash)


def _place_words(town: str | None, title: str) -> set[str]:
    """Words naming the town asked and the municipality in the answer: "Stouffville Main Street" is Main Street in
    Whitchurch-Stouffville, "Brockton Side Road 30" is Sideroad 30 in Brockton."""
    ws = set(simple(", ".join(title.split(",")[1:])).split())
    for t in (town, MUNICIPALITY.get(town or "")):
        ws |= set(simple(t).split())
    return ws - MUNICIPAL_WORDS


def same_street(asked: str, answer: str, town: str | None = None) -> bool:
    """The geolocator answers the nearest thing it knows: "395 Theriault Boulevard" came back as "395 Lonergan
    Boulevard", "140 Government Road East" as "...West", "100 College Drive" as "100 College Street", "314 Ninth Street
    West" as "314 8th Street West". Keep an answer only when it agrees with the address asked on:

    - the house number;
    - the street name: the same words, apart from words naming the town or the answer's municipality ("Stouffville
      Main Street" is "Main Street, Town Of Whitchurch-Stouffville"; "Old Kennedy Road" is not "Kennedy Road"), or the
      same letters once run together ("Lakeshore Road", "Lake Shore Road");
    - numbers in the name ("Line 76", "Bruce Road 11"): the answer's are the first ones asked, and any more come last
      in the address (the private school list adds a rural route: "4036 Line 76 1");
    - the street type, where both give one ("Ave" is Avenue; "85 Broadway Street" is "85 Broadway");
    - the direction, where the address gives one ("Clarkson Road North" is not "Clarkson Road")."""
    a, b = street(asked), street(answer)
    if not a.number or a.number != b.number:
        return False
    an, bn = [n for n, _ in a.numbers], [n for n, _ in b.numbers]
    if an[:len(bn)] != bn or not all(last for _, last in a.numbers[len(bn):]):
        return False
    if not a.ways <= b.ways:
        return False
    if a.squash and a.squash == b.squash:
        return True
    words, other, kind = set(a.words), set(b.words), a.kind
    if "st" in words and "st" not in other and kind is None:  # "5700 St Yonge": here St is the type
        words.discard("st")
        kind = "street"
    if (words ^ other) - _place_words(town, answer):
        return False
    if not (words & other) and not bn:
        return False  # nothing of the street's own name left to compare
    return kind is None or b.kind is None or kind == b.kind


def names_town(title: str, *towns: str | None) -> bool:
    """Whether the geolocator's title names one of the towns (or the municipality a former one belongs to)."""
    place = f" {simple(', '.join(title.split(',')[1:]))} "
    names = {simple(x) for t in towns if t for x in (t, MUNICIPALITY.get(t)) if x}
    return any(n and f" {n} " in place for n in names)


def pick(answers: list[dict], good: Callable[[dict], bool], *towns: str | None) -> dict | None:
    """The answer to use: the first that passes `good`, or better, the first of those that names the town."""
    ok = [h for h in answers if good(h)]
    return next((h for h in ok if names_town(h.get("match") or h.get("title") or "", *towns)), ok[0] if ok else None)


def why_not(answers: list[dict], address: str, town: str | None, where: str = "outside its postal area") -> str:
    """Why none of these answers places an address (for the pipeline report), from the first street-level answer."""
    level = [h for h in answers if address_level(h)]
    same = [h for h in level if same_street(address, h["match"], town)]
    if same:
        return f"the answer on its street is {where}: {same[0]['match']}"
    return f"the geolocator's answers are on another street: {level[0]['match']}" if level else "no street-level answer"


# ---------------------------------------------------------------------------
# Asking, and the schools' cache
# ---------------------------------------------------------------------------

_errors_in_a_row = 0


def ask(query: str, postal: str | None = None, retries: int = 1) -> list[dict] | None:
    """Every Ontario answer for one query, in the geolocator's order, or None when the service failed (not cached:
    ask again next run). An answer counts as Ontario when its title says so or starts with the postal area."""
    global _errors_in_a_row
    if _errors_in_a_row >= STOP_AFTER_ERRORS:
        return None
    time.sleep(1.1)  # the service's fair use: one request a second
    try:
        js = fetch.get_json(GEOCODER, params={"q": query}, retries=retries)
    except SourceUnavailable:
        js = None
    if not isinstance(js, list):  # an error, or {"message": "Internal server error"} with HTTP 200
        _errors_in_a_row += 1
        return None
    _errors_in_a_row = 0
    out = []
    for x in js:
        title = x.get("title", "")
        if "Ontario" not in title and not (postal and title.startswith(postal[:3])):
            continue
        lon, lat = x["geometry"]["coordinates"][:2]
        out.append({"lat": round(lat, 6), "lon": round(lon, 6), "match": title, "precision": x.get("qualifier", "")})
    return out


# The geolocator's general search (the geo.ca search box) also answers with OpenStreetMap features (key "nominatim"),
# which know campus streets the locate service doesn't ("100 Niagara College Boulevard, Welland": locate answers 100
# Niagara Street, search answers "Niagara College, 100, Niagara College Boulevard"). A feature's name ends with its
# own house number and street, so it can be held to the same same_street test as a locate answer.
SEARCH = "https://geolocator.api.geo.ca/"
OSM_ADDRESS = re.compile(r",\s*(\d+[A-Za-z]?),\s*([^,]+?)\s*$")


def search(query: str, retries: int = 1) -> list[dict] | None:
    """The OpenStreetMap features the geo.ca search answers for one query, in its order, each as {"name", "title",
    "lat", "lon", "category"} with title "<number> <street>" read from the end of the feature's name; only Ontario
    features that carry a house number. None when the service failed (not cached: ask again next run)."""
    global _errors_in_a_row
    if _errors_in_a_row >= STOP_AFTER_ERRORS:
        return None
    time.sleep(1.1)  # the same fair use as the locate service
    try:
        js = fetch.get_json(SEARCH, params={"q": query, "lang": "en"}, retries=retries)
    except SourceUnavailable:
        js = None
    if not isinstance(js, list):
        _errors_in_a_row += 1
        return None
    _errors_in_a_row = 0
    out = []
    for x in js:
        if x.get("key") != "nominatim" or x.get("province") != "Ontario":
            continue
        m = OSM_ADDRESS.search(x.get("name") or "")
        if not m or x.get("lat") is None or x.get("lng") is None:
            continue
        out.append({"name": x["name"], "title": f"{m[1]} {m[2]}", "lat": round(x["lat"], 6), "lon": round(x["lng"], 6),
                    "category": x.get("category")})
    return out


_cache: dict | None = None
_unsaved = 0


def _load() -> dict:
    global _cache
    if _cache is None:
        _cache = json.loads(config.GEOCODE_CACHE.read_text(encoding="utf-8")) if config.GEOCODE_CACHE.exists() else {}
    return _cache


def save() -> None:
    global _unsaved
    if _cache is not None and _unsaved:
        config.GEOCODE_CACHE.parent.mkdir(parents=True, exist_ok=True)
        config.GEOCODE_CACHE.write_text(json.dumps(_cache, indent=1, sort_keys=True), encoding="utf-8")
        _unsaved = 0


def answers(address: str, city: str | None, postal: str | None, good: Callable[[dict], bool], retries: int = 1) -> list[dict] | None:
    """Every answer for a school's address (asked as "address, city, Ontario"), or None when the service failed.

    An entry cached before every answer was kept holds only the first answer: it is used when `good` keeps it, and the
    address is asked again otherwise (so is an old "nothing found", which may have been an error)."""
    global _unsaved
    cache = _load()
    key = f"{address}|{city}|{postal}"
    entry = cache.get(key)
    if isinstance(entry, dict) and isinstance(entry.get("answers"), list):
        return entry["answers"]
    if isinstance(entry, dict) and good(entry):
        return [entry]
    found = ask(", ".join(x for x in [address, city, "Ontario"] if x), postal, retries)
    if found is None:
        return None
    # the first answer's fields stay at the top, where code from before this change reads them
    cache[key] = {**(found[0] if found else {}), "answers": found}
    _unsaved += 1
    if _unsaved >= 25:
        save()
    return found
