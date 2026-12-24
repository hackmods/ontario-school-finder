"""What people call a college or university, for every search on the site (never shown as its name)."""
# Short forms in everyday use that the records don't have. The records' own list (`aliases`) holds former and legal names with their
# source; these only help a search, as ALIAS in static/js/school-query.js does for school boards.
IN_USE = {
    "laurentian-university": ["Université Laurentienne"], "university-of-ottawa": ["uOttawa"], "university-of-toronto": ["U of T", "UofT"],
    "university-of-waterloo": ["UWaterloo"], "western-university": ["UWO"], "york-university": ["YorkU"],
}


def also(inst) -> list[str]:
    """The names a school is also searched by, besides its English and French ones."""
    return [*(inst.get("aliases") or []), *IN_USE.get(inst["id"], [])]
