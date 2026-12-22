"""Build a few school, board, city and postal pages plus the index pages, to look at a change without the full build.

    python scripts/sample-build.py 456110 B66052 B66060 toronto M5V

A school number (six digits), a board number, a city's address name or a postal area each add one page, in both languages.
Everything else is left out, so links to other pages lead nowhere. Never publish the result: check.sh runs the full build.
"""
import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parents[1]), str(pathlib.Path(__file__).resolve().parents[1] / "site")]
import generate  # noqa: E402

wanted = {a.lower() for a in sys.argv[1:]}
KEYS = {"school_page": "bsid", "board_page": "number", "fsa_page": "fsa", "city_page": "slug", "private_page": "number", "ps_page": "id"}


def only_wanted(name, key):
    full = getattr(generate.Site, name)

    def page(self, record):
        if str(record[key]).lower() in wanted:
            full(self, record)
    setattr(generate.Site, name, page)


for name, key in KEYS.items():
    only_wanted(name, key)
write = generate.Site.render


def render(self, rel, template, **ctx):
    if template != "ps-approval.html":  # one page for each of 4,500 college programs
        write(self, rel, template, **ctx)


generate.Site.render = render
generate.precompress = lambda: 0
raise SystemExit(generate.main())
