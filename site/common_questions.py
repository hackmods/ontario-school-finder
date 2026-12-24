"""site/common-questions.json: the official pages behind /guides/common-questions/ (homeschooling, tutoring, vaccines ...).
A page is under "pages" only when two independent readers agreed on what it says. A page nobody could read that way is
under "links": the site points to it and repeats nothing from it."""
from __future__ import annotations

import json
from pathlib import Path

import i18n


class CommonQuestions:
    def __init__(self, path: Path):
        raw = json.loads(path.read_text(encoding="utf-8"))
        self.read, self.pages, self.links = raw["read"], raw["pages"], raw["links"]
        if not raw["read_by"].strip() or not raw["checked_by"].strip() or raw["read_by"] == raw["checked_by"]:
            raise ValueError("common-questions.json needs two different readers")
        if both := set(self.pages) & set(self.links):
            raise ValueError(f"common-questions.json: {sorted(both)} are both read and only linked")
        for key, p in {**self.pages, **self.links}.items():
            if not all(p.get(k, "https://").startswith("https://") for k in ("url", "url_fr")) or "url" not in p:
                raise ValueError(f"common-questions.json {key}: needs an https address")
        for key, p in self.pages.items():
            if not p.get("facts") or not all(f.get("says") and f.get("quote") for f in p["facts"]):
                raise ValueError(f"common-questions.json {key}: every page needs what it says and a few of its words")
            if any(len(f["quote"].split()) >= 15 for f in p["facts"]):
                raise ValueError(f"common-questions.json {key}: a quote is under 15 words")
        self.used: set[str] = set()

    def page(self, key: str) -> dict:
        """The address to link to in the page's language, and the language of what opens."""
        p = self.pages.get(key) or self.links[key]
        self.used.add(key)
        fr = i18n.CURRENT.lang == "fr" and p.get("url_fr")
        return {"url": fr or p["url"], "lang": "fr" if fr else p.get("lang", "en")}
