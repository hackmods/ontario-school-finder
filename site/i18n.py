"""Languages. English is the source text everywhere; French comes from catalogue fragments in
site/i18n/fr/*.json (English source string -> French), one fragment per template or script, all merged.

    _("Find a school")                          plain text (Jinja escapes it)
    _("Schools in postal area {fsa}", fsa=x)    named placeholders, filled after translating
    _h("Read <a href=\"{url}\">the guide</a>", url=x)  trusted markup from our own catalogue; arguments escaped
    u("/school/123/")                           a site link in the current language (/fr/... for French)

A missing French string falls back to English and is recorded, so a build reports what is left to translate
(site/i18n/missing-fr.txt) instead of failing. The French version is a machine translation, not reviewed:
every French page says so and links the English page, which is the reference.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from markupsafe import Markup

LANGS = ("en", "fr")
HERE = Path(__file__).resolve().parent
FOLDER = HERE / "i18n"
# paths that are the same in every language: data files, static files, the 404 page
_SHARED = ("/data/", "/static/", "/favicon.ico", "/sitemap.xml", "/robots.txt", "/build.json", "/manifest")
_DATA_PAGES = ("/data/", "/data/dictionary/")  # pages in both languages, in the folder of the shared files


def shared(path: str) -> bool:
    """One address for every language: files, not pages."""
    return path.startswith(_SHARED) and path.split("#")[0].split("?")[0] not in _DATA_PAGES


def load(lang: str, *, prefix: str | None = None) -> dict[str, str]:
    """English -> lang from every fragment (optionally only fragments whose name starts with prefix)."""
    out: dict[str, str] = {}
    if lang == "en":
        return out
    for p in sorted((FOLDER / lang).glob("*.json")):
        if prefix and not p.stem.startswith(prefix):
            continue
        for k, v in json.loads(p.read_text(encoding="utf-8")).items():
            if not k.startswith("_") and v:
                # a line never breaks between « and its word, or before a colon: on a phone the mark would start the next line alone
                out[k] = re.sub(r" (?=[:;!?](?:\s|<|&|$))", "\u00a0", v.replace("« ", "«\u00a0").replace(" »", "\u00a0»"))
    return out


class Translated(str):
    """Text that has already been through _(): templates may pass it to _() again (a data label or a sentence
    built in Python), and it must come back as is, not be looked up or listed as missing."""


class Lang:
    def __init__(self, lang: str):
        self.lang = lang
        self.map = load(lang)
        self.missing: set[str] = set()

    def get(self, s: str) -> str:
        # already translated, or nothing to translate (an ISO date, a number, a code like "N/R")
        if self.lang == "en" or not s or isinstance(s, Translated) or not any(c.isalpha() for c in s):
            return s
        v = self.map.get(s)
        if v is None:
            self.missing.add(s)
            return s
        return v

    def __call__(self, s: str, **kw) -> str:
        t = self.get(s)
        return Translated(t.format(**_decimals(kw)) if kw else t)

    def html(self, s: str, **kw) -> Markup:
        t = Markup(self.get(s))
        return t.format(**_decimals(kw)) if kw else t

    def url(self, path: str) -> str:
        if self.lang == "en" or not path.startswith("/") or path.startswith("//") or shared(path):
            return path
        return "/" + self.lang + path

    def other(self, path: str) -> str:
        """The same page in the other language (the toggle's link)."""
        if self.lang == "en":
            return "/fr" + path if not shared(path) else path
        return path[len("/" + self.lang):] or "/" if path.startswith("/" + self.lang + "/") or path == "/" + self.lang else path


CURRENT = Lang("en")

NBSP = " "  # French groups thousands with a no-break space (as JavaScript's fr-CA does) and spaces "%" and "$"


def num(v, digits: int | None = None) -> str:
    """1234.5 -> "1,234.5" in English, "1 234,5" in French. Without digits, a number keeps the decimals it has
    (1.6 -> "1,6", 1.25 -> "1,25", 2.0 -> "2"); with digits, it is rounded to that many."""
    if v is None or v == "":
        return ""
    if isinstance(v, str):
        return v
    if digits is not None:
        s = f"{v:,.{digits}f}"
    elif isinstance(v, int) or v == int(v):
        s = f"{int(v):,}"
    else:
        s = f"{v:,.4f}".rstrip("0").rstrip(".")
    return s.replace(",", NBSP).replace(".", ",") if CURRENT.lang == "fr" else s


def _decimals(kw: dict) -> dict:
    """A number with decimals put into a sentence is written the page's way: "4.5" in English, "4,5" in French.
    Whole numbers (years, counts) and text pass through as they are."""
    return {k: num(v) if isinstance(v, float) else v for k, v in kw.items()}


def pts(v) -> str:
    """A change in percentage points: "1 pt", "3 pts" in English; "1 point", "1,5 point", "3 points" in French,
    where a number below 2 takes the singular."""
    if CURRENT.lang == "fr":
        return num(v) + NBSP + ("point" if abs(v) < 2 else "points")
    return num(v) + (" pt" if abs(v) == 1 else " pts")


def pct(v) -> str:
    """A share: "45%" / "45 %"; "4.5" -> "4,5 %" in French. EQAO's text values ("<1") pass through."""
    if v is None or v == "":
        return ""
    s = v if isinstance(v, str) else f"{v:g}"
    return s.replace(".", ",") + NBSP + "%" if CURRENT.lang == "fr" else s + "%"


def money(v) -> str:
    """Whole dollars: "$1,234" / "1 234 $"."""
    if v is None or v == "":
        return ""
    n = num(round(v)) if not isinstance(v, str) else v
    return n + NBSP + "$" if CURRENT.lang == "fr" else "$" + n


def use(lang: str) -> Lang:
    """Switch the current language (the generator renders every page once per language)."""
    global CURRENT
    CURRENT = Lang(lang) if lang != CURRENT.lang else CURRENT
    return CURRENT


def _(s: str, **kw) -> str:
    return CURRENT(s, **kw)


def _h(s: str, **kw) -> Markup:
    return CURRENT.html(s, **kw)


def u(path: str) -> str:
    return CURRENT.url(path)


# t("…") in a browser script, with double quotes, single quotes or backticks (scripts/i18n-coverage.mjs reads them the same way)
_JS_TEXT = re.compile(r"""\bt\(\s*(?:"((?:[^"\\]|\\.)*)"|'((?:[^'\\]|\\.)*)'|`((?:[^`\\$]|\\.)*)`)""")


def script_strings() -> set[str]:
    """Every English text the browser scripts pass to t()."""
    out = set()
    for p in sorted((HERE / "static" / "js").glob("*.js")):
        if not p.name.startswith("i18n-"):
            for m in _JS_TEXT.finditer(p.read_text(encoding="utf-8")):
                out.add(re.sub(r"\\([\"'`\\])", r"\1", next(g for g in m.groups() if g is not None)).replace("\\n", "\n"))
    return out


def js_module(lang: str) -> str:
    """The dictionary the browser scripts use, as an ES module the scripts import only on pages in that language:
    fragments named js-*.json, data*.json (labels that arrive in data files), and any other text a script uses whose
    translation sits in a page's fragment. Without the last, a script showed English that the coverage check passed."""
    every = load(lang)
    d = {k: every[k] for k in script_strings() if k in every} | load(lang, prefix="js-") | {k: v for k, v in every.items() if k in load(lang, prefix="data")}
    return "// Generated by site/generate.py from site/i18n/" + lang + "/*.json. Don't edit.\nexport default " + json.dumps(d, ensure_ascii=False, sort_keys=True) + ";\n"
