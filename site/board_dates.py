"""site/board-dates.json: registration dates, school year calendars and Student and Family Support Offices, read from
each board's own pages by two independent readers. The file holds facts (dates, addresses, phone numbers); the
sentences are written here, in the language of the page. A fact that isn't in the file is never shown or guessed."""
from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

import i18n
from i18n import _

LEVELS = ("elementary", "secondary")
STATES = ("dates", "open", "month", "yearly", "event")
HOW = (None, "appointment", "second-intake", "priority")
PHONE = re.compile(r"(1-)?\d{3}-\d{3}-\d{4}")


def day(iso: str) -> date:
    return date.fromisoformat(iso)


def dom(d: date) -> str:
    """The day of the month: French writes the first as 1er."""
    return "1er" if d.day == 1 and i18n.CURRENT.lang == "fr" else str(d.day)


def long_day(iso: str) -> str:
    d = day(iso)
    return _("{month} {day}, {year}", month=_(d.strftime("%B")), day=dom(d), year=d.year)


def day_list(isos: list[str]) -> str:
    """"September 2, October 26 and November 27, 2026; January 15 and June 4, 2027": one part per calendar year."""
    parts = []
    for y in sorted({day(i).year for i in isos}):
        names = [_("{month} {day}", month=_(d.strftime("%B")), day=dom(d)) for d in sorted(map(day, isos)) if d.year == y]
        joined = names[0] if len(names) == 1 else _("{first} and {last}", first=", ".join(names[:-1]), last=names[-1])
        parts.append(_("{days}, {year}", days=joined, year=y))
    return "; ".join(parts)


class BoardDates:
    def __init__(self, path: Path):
        raw = json.loads(path.read_text(encoding="utf-8"))
        self.year, self.next_year, self.read = raw["school_year"], raw["registration_year"], raw["read"]
        self.boards: dict[str, dict] = raw["boards"]
        if not raw["read_by"].strip() or not raw["checked_by"].strip() or raw["read_by"] == raw["checked_by"]:
            raise ValueError("board-dates.json needs two different readers")
        self._validate()

    def _validate(self) -> None:
        for num, b in self.boards.items():
            for kind, f in b.items():
                where = f"board-dates.json {num} {kind}"
                if kind not in ("kindergarten", "french_immersion", "calendar", "office"):
                    raise ValueError(f"{where}: unknown kind")
                if not f.get("url", "").startswith("https://"):
                    raise ValueError(f"{where}: needs the board's page")
                if kind == "calendar":
                    for days in (f.get("pa_days") or {}).values():
                        if days != sorted(set(days)) or len(days) > 9:
                            raise ValueError(f"{where}: PA days out of order")
                    start = int(self.year[:4])
                    every = [d for k in ("first_day", "last_day") for d in (f.get(k) or {}).values()] + [d for v in (f.get("pa_days") or {}).values() for d in v]
                    if not every or any(not date(start, 8, 1) <= day(d) <= date(start + 1, 7, 31) for d in every):
                        raise ValueError(f"{where}: a day outside {self.year}")
                elif kind == "office":
                    if f.get("phone") and not PHONE.fullmatch(f["phone"]):
                        raise ValueError(f"{where}: phone {f['phone']}")
                else:
                    if f["state"] not in STATES or f.get("how") not in HOW:
                        raise ValueError(f"{where}: unknown state")
                    if f["state"] in ("dates", "event") and not (f.get("opens") or f.get("closes")):
                        raise ValueError(f"{where}: no date")
                    if f.get("opens") and f.get("closes") and f["opens"] > f["closes"]:
                        raise ValueError(f"{where}: closes before it opens")

    # ---- sentences
    def registration(self, f: dict) -> str:
        """What the board's page says about registering, without "opens" or "closed": the page is read on one day and
        shown on others, so the dates speak for themselves."""
        o, c, how, out = f.get("opens"), f.get("closes"), f.get("how"), []
        if f["state"] == "open":
            return _("The board’s page was taking registrations for {year} when we read it.", year=f["for"])
        if f["state"] == "month":
            d = day(f["month"] + "-01")
            return _("The board’s page says registration for {year} opens in {month} {in_year}. It gave no exact day.", year=f["for"], month=_(d.strftime("%B")), in_year=d.year)
        if f["state"] == "yearly":
            return _("The board’s page says registration usually starts in {month}. It gave no exact day.", month=_(date(2027, f["month"], 1).strftime("%B")))
        if f["state"] == "event":
            out.append(_("Registration days: {first} to {last}, depending on the school.", first=long_day(o), last=long_day(c)) if c
                       else _("Registration event: {date}.", date=long_day(o)))
        elif how == "priority":
            out.append(_("Register by {date}. The board looks at later registrations one by one.", date=long_day(c)))
        elif how == "second-intake":
            out.append(_("Second intake, for the places left: apply by {date}.", date=long_day(c)))
        else:
            if o:
                out.append(_("Opens {date}.", date=long_day(o)))
            if c:
                out.append(_("Closes {date}.", date=long_day(c)))
            if how == "appointment":
                out.append(_("Contact the school for an appointment from the opening day."))
        if f.get("for"):
            out.append(_("For the {year} school year.", year=f["for"]))
        return " ".join(out)

    def items(self, board: str) -> list[dict]:
        """Key dates in the shape of BoardInfo.key_dates: kind, summary, url, levels (None for both)."""
        b, out = self.boards.get(board) or {}, []
        for key, kind in (("kindergarten", "kindergarten_registration"), ("french_immersion", "french_immersion_intake")):
            if b.get(key):
                out.append({"kind": kind, "summary": self.registration(b[key]), "url": b[key]["url"], "levels": ["elementary"]})
        cal = b.get("calendar") or {}
        for kind, text in (("first_day", long_day), ("last_day", long_day), ("pa_days", day_list)):
            v = cal.get(kind) or {}
            if len(v) == 2 and v["elementary"] == v["secondary"]:
                out.append({"kind": kind, "summary": text(v["elementary"]) + ".", "url": cal["url"], "levels": None})
            else:
                out += [{"kind": kind, "summary": text(v[lv]) + ".", "url": cal["url"], "levels": [lv]} for lv in LEVELS if v.get(lv)]
        return [{**i, "read": self.read} for i in out]

    def office(self, board: str) -> dict | None:
        """The board's Student and Family Support Office: page, and phone and email where both readers found the same."""
        o = (self.boards.get(board) or {}).get("office")
        if not o:
            return None
        phone = o.get("phone")
        if phone and o.get("ext"):
            phone = _("{phone} ext. {ext}", phone=phone, ext=o["ext"])
        elif phone and o.get("option"):
            phone = _("{phone}, option {n}", phone=phone, n=o["option"])
        tel = None
        if o.get("phone"):
            tel = "+1" + o["phone"].replace("-", "")[-10:] + (f",{o['ext']}" if o.get("ext") else "")
        return {"url": o["url"], "phone": phone, "tel": tel, "email": o.get("email"), "read": self.read}

    def kindergarten_rows(self, boards: list[dict]) -> tuple[list[dict], list[dict]]:
        """(boards with something to show, boards without), for the guide. Dated ones first, by date, then A to Z."""
        have, none = [], []
        for b in boards:
            f = (self.boards.get(b["number"]) or {}).get("kindergarten")
            if not f:
                none.append(b)
                continue
            dated = f.get("opens") or f.get("closes")
            group = "dated" if dated else f["state"] if f["state"] == "open" else "later"
            have.append({**b, "text": self.registration(f), "url": f["url"], "group": group, "sort": f"0{dated}" if dated else "1" if group == "open" else "2" + str(f["month"])})
        return have, none
