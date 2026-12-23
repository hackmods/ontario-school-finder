"""site/board-admission.json: who can enrol at each Catholic and French-language board, as the board's own pages say.
Two independent readers read every page. The site repeats what the board says and never interprets it: a board whose
pages don't say, or whose site refuses automated reading, is shown as exactly that."""
from __future__ import annotations

import json
from pathlib import Path

from i18n import _

LEVELS = ("elementary", "secondary")
ANSWERS = ("open", "conditions", "not_stated", "no_schools")


class BoardAdmission:
    def __init__(self, path: Path):
        raw = json.loads(path.read_text(encoding="utf-8"))
        self.read, self.boards, self.not_read = raw["read"], raw["boards"], set(raw["not_read"])
        if not raw["read_by"].strip() or not raw["checked_by"].strip() or raw["read_by"] == raw["checked_by"]:
            raise ValueError("board-admission.json needs two different readers")
        if both := self.not_read & set(self.boards):
            raise ValueError(f"board-admission.json: {sorted(both)} are both read and not read")
        for num, b in self.boards.items():
            for level in LEVELS:
                a, where = b[level], f"board-admission.json {num} {level}"
                if a["answer"] not in ANSWERS:
                    raise ValueError(f"{where}: unknown answer {a['answer']!r}")
                if (a["answer"] in ("open", "conditions")) != bool(a.get("text")):
                    raise ValueError(f"{where}: an answer needs its text, and only an answer has one")
                if a["answer"] != "no_schools" and not a.get("url", "").startswith("https://"):
                    raise ValueError(f"{where}: needs the board's page")

    def _view(self, a: dict) -> dict:
        text = _(a["text"]) if a.get("text") else _("This board has no high schools.") if a["answer"] == "no_schools" else _("The board’s pages we read don’t say. Ask the school.")
        return {"answer": a["answer"], "text": text, "url": a.get("url")}

    def for_school(self, board: str, level: str) -> dict | None:
        """The rule for one school's level, or None for a board that isn't Catholic or French-language."""
        if board in self.not_read:
            return {"answer": "not_read", "text": _("This board’s website refuses automated reading, so we can’t say. Ask the school or the board."), "url": None, "read": self.read}
        b = self.boards.get(board)
        return {**self._view(b[level]), "read": self.read} if b and level in LEVELS and b[level]["answer"] != "no_schools" else None

    def for_board(self, board: str) -> dict | None:
        b = self.boards.get(board)
        if not b:
            return self.for_school(board, "elementary")
        same = b["elementary"].get("text") and b["elementary"].get("text") == b["secondary"].get("text")
        return {"read": self.read, "same": bool(same), **{level: self._view(b[level]) for level in LEVELS}}

    def rows(self, boards: list[dict]) -> tuple[list[dict], list[dict]]:
        """(boards read, boards not read) for the guide, in the order given."""
        have = [{**b, **self.for_board(b["number"])} for b in boards if b["number"] in self.boards]
        return have, [b for b in boards if b["number"] in self.not_read]
