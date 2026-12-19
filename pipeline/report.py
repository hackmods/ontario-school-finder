"""Writes pipeline/report.md: what came in, what was skipped, and every data gap we found."""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone

from . import sources


class Report:
    def __init__(self) -> None:
        self.counts: list[tuple[str, int, str]] = []
        self.suppressed: dict[str, dict] = {}
        self.skipped: list[dict] = []
        self.notes: list[str] = []
        self.missing_coords: dict = {}
        self.fsa_mismatches: list[dict] = []
        self.fsa_checked = 0
        self.layers: dict = {}
        self.boards_without_area: list[str] = []
        self.childcare_at_school = 0
        self.childcare_before_after = 0
        self.earlyon_at_school = 0
        self.relocated: list[dict] = []
        self.not_relocated: list[dict] = []
        self.point_fixes: list[dict] = []
        self.point_fixes_stale: list[dict] = []
        self.private_placing: dict = {}
        self.class_size: dict = {}
        self.programs: dict = {}
        self.ap_ib: dict = {}
        self.boundaries: dict = {}
        self.eqao_open: dict = {}
        self.eqao_sq: dict = {}
        self.eqao_sq_history: dict = {}
        self.proximity: Counter = Counter()
        self.first_nation: dict = {}
        self.post_secondary: dict = {}
        self.university_subjects: list[str] = []
        self.elapsed = 0

    def count(self, source_id: str, n: int, what: str) -> None:
        self.counts.append((source_id, n, what))

    def skip(self, key: str, ds: dict) -> None:
        self.skipped.append({"key": key, "brief_no": ds["brief_no"], "title": ds["title"], "status": ds["status"], "why": ds["used_for"]})

    def note(self, msg: str) -> None:
        self.notes.append(msg)

    def write(self, path, *, schools, boards, fsas, sources_table) -> None:
        L: list[str] = []
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        L += ["# Pipeline report", "", f"Generated {now} in {self.elapsed} s.", ""]
        L += ["## Output", "", f"- Schools: **{len(schools)}**", f"- Boards: **{len(boards)}**", f"- Postal areas (FSAs): **{len(fsas)}**", ""]
        lv = Counter(s["level"] for s in schools)
        sy = Counter(s["system"] for s in schools)
        L += [f"- By level: " + ", ".join(f"{k} {v}" for k, v in sorted(lv.items())),
              f"- By system: " + ", ".join(f"{k} {v}" for k, v in sorted(sy.items())), ""]

        fn = self.first_nation
        if fn:
            L += ["## First Nation schools (a fifth system; never in a provincial figure)", "",
                  f"- Schools: **{fn['schools']}** ({fn['with_ministry_number']} on the Ministry's private school list, {fn['in_regulation']} in O. Reg. 261/19 Table 1)",
                  f"- Map pins agreed by two readers: **{fn['pins']}**; placed inside their community for distances: {len(fn['community_point'])}; placed by postal area until a pin is agreed: {len(fn['postal_point'])}",
                  f"- Communities on the map: {fn['communities']}",
                  "- Who runs them: " + ", ".join(f"{k} {v}" for k, v in sorted(fn["by_operator_kind"].items())),
                  f"- Records last checked: {fn['records_verified']}"]
            if fn.get("withdrawn"):
                L += [f"- Taken down at a community's request: {fn['withdrawn']}"]
            L += [""]
            if fn["stays_private"]:
                L += ["Marked \"First Nation\" by the Ministry but kept in the private directory:", ""]
                L += [f"- {x['ministry_number']} {x.get('name', '')}: {x['reason']}" for x in fn["stays_private"]] + [""]
            if fn["regulation_unmatched"]:
                L += ["Regulation items not matched to a school:", ""]
                L += [f"- item {x['item']}: {x['reason']}" for x in fn["regulation_unmatched"]] + [""]
            if fn["ministry_differences"]:
                L += ["Where a record differs from the Ministry's list (check whether the Ministry changed it):", "",
                      "| id | school | field | Ministry | record |", "|---|---|---|---|---|"]
                L += [f"| {x['id']} | {x['name']} | {x['field']} | {x['ministry']} | {x['record']} |" for x in fn["ministry_differences"]] + [""]
            if fn["pin_outside_postal_area"]:
                L += ["Agreed pins outside the postal area of the school's postal code:", ""]
                L += [f"- {x['bsid']} {x['name']}: postal code {x['postal_fsa']}, point in {x['polygon_fsa']}" for x in fn["pin_outside_postal_area"]] + [""]

        ps = self.post_secondary
        if ps:
            L += ["## Colleges and universities (a directory; never in a school figure)", "",
                  f"- Institutions: **{ps['institutions']}** ({ps['colleges']} colleges, {ps['universities']} universities), enrolment year {ps['latest_year']}",
                  f"- Campuses: **{ps['campuses']}**; placed on the map: **{ps['pins']}**; addresses from the energy file: {ps['from_energy_file']}",
                  "- By kind: " + ", ".join(f"{k} {v}" for k, v in sorted(ps["by_kind"].items())),
                  f"- Secondary schools given a nearest college and university campus: {ps.get('secondary_schools_measured', 0)}; "
                  f"answers measured to a campus's postal area because it has no pin yet: {ps.get('near_to_postal_area', 0)}",
                  f"- Records last checked: {ps['records_verified']}", ""]
            if ps["unplaced"]:
                L += ["Campuses with a confirmed address but no map pin:", ""]
                L += [f"- {x['id']}: {x['campus']}: {x['why']}" for x in ps["unplaced"]] + [""]
            if ps.get("beside"):
                L += [f"Pins just outside their own postal area (a big campus’s postal code can belong to the area next door; within {ps.get('beside_limit_m', 1000)} m):", ""]
                L += [f"- {x['id']}: {x['campus']}: {x['m']} m outside {x['fsa']} ({x['match']})" for x in ps["beside"]] + [""]
            if ps["no_address"]:
                L += ["Open campuses with no confirmed address yet (listed, no pin):", ""]
                L += [f"- {x['id']}: {x['campus']} ({x['kind']})" for x in ps["no_address"]] + [""]
            if ps["not_open"]:
                L += ["Campuses closed, closing or paused (listed with a note, no pin):", ""]
                L += [f"- {x['id']}: {x['campus']} ({x['status']})" for x in ps["not_open"]] + [""]
            for k, items in ps["ignored"].items():
                L += [f"Left out of the {k} file on purpose:", ""] + [f"- {x['name']}: {x['why']}" for x in items] + [""]

        L += self.university_subjects

        L += ["## Records per source", "", "| source_id | records | what | retrieved | URL |", "|---|---:|---|---|---|"]
        for sid, n, what in self.counts:
            t = sources_table.get(sid, {})
            L.append(f"| {sid} | {n} | {what} | {t.get('retrieved') or ''} | {t.get('url') or ''} |")
        L.append("")

        L += ["## Sources skipped or deferred", ""]
        for s in self.skipped:
            L.append(f"- **#{s['brief_no']} {s['title']}** ({s['status']}): {s['why']}")
        L.append("")
        if self.notes:
            L += ["## Notes", ""] + [f"- {n}" for n in self.notes] + [""]

        mc = self.missing_coords
        L += ["## Coordinates", "",
              f"- Taken from an earlier year of the same source: {mc.get('from_earlier_years', 0)}",
              f"- Geocoded (flagged `geocoded: true`): {mc.get('geocoded', 0)}",
              f"- Schools left out because no location could be found: {len(mc.get('excluded', []))}"]
        for e in mc.get("excluded", []):
            L.append(f"  - {e['bsid']} {e['name']}: {e['reason']}")
        if self.relocated:
            L.append(f"- Moved to their street address because source coordinates were over 1 km outside their own postal area: {len(self.relocated)}")
            for m in self.relocated:
                L.append(f"  - {m['bsid']} {m['name']}: {m['off_km']} km off; now at {m['match']}")
        if self.point_fixes:
            L.append(f"- Moved to their street address because source coordinates were over 1 km from it (pipeline/school-points.json: "
                     f"the address register and the geolocator agree on the address): {len(self.point_fixes)}")
            for m in self.point_fixes:
                L.append(f"  - {m['bsid']} {m['name']}: {m['off_km']} km off; now at {m['register']}")
        if self.point_fixes_stale:
            L.append(f"- Point fixes no longer needed (drop them from pipeline/school-points.json): {len(self.point_fixes_stale)}")
            for m in self.point_fixes_stale:
                L.append(f"  - {m['bsid']} {m['name']}: {m['why']}")
        geocoded = [s for s in schools if s["geocoded"] and not s.get("coord_note")]
        for s in geocoded:
            L.append(f"  - geocoded {s['bsid']} {s['name']} ({s['geocode_precision']})")
        if self.not_relocated:
            L.append(f"- Left where the Ministry put them, over 1 km outside their own postal area, because the geolocator did not confirm "
                     f"the street address: {len(self.not_relocated)}")
            for m in self.not_relocated:
                L.append(f"  - {m['bsid']} {m['name']}: {m['off_km']} km off; {m['why']}")
        L.append("")

        pp = self.private_placing
        if pp:
            L += ["## Private school pins", "",
                  f"Placed by `python -m pipeline.private` on {pp.get('placed')}. A school gets a pin only where one of the geolocator's answers "
                  "is the street address itself, on the street asked, inside the school's postal area (pipeline/geocoding.py); "
                  "otherwise it is listed without one.", ""]
            L += [f"- {k}: {v}" for k, v in (pp.get("tally") or {}).items()] + [""]
            later = pp.get("later_answer") or []
            if later:
                L += [f"Placed by a later answer, because the geolocator's first was on another street or outside the postal area ({len(later)}):", ""]
                L += [f"- {x['number']} {x['name']}: asked {x['asked']}; first answer {x['first']}; used {x['used']}" for x in later] + [""]
            unplaced = pp.get("not_placed") or []
            told = [x for x in unplaced if x["why"] != "no street-level answer"]
            if told:
                L += [f"Not placed ({len(told)}; another {len(unplaced) - len(told)} had no street-level answer at all):", ""]
                L += [f"- {x['number']} {x['name']} ({x['asked']}): {x['why']}" for x in told] + [""]

        checked = self.fsa_checked
        mism = self.fsa_mismatches
        rate = 100 * (checked - len(mism)) / checked if checked else 0
        L += ["## FSA check (postal code vs. the FSA polygon containing the school's point)", "",
              f"- Checked: {checked}; matching: {checked - len(mism)} (**{rate:.2f}%**); mismatches: {len(mism)}", ""]
        if mism:
            L += ["| bsid | school | postal-code FSA | polygon FSA |", "|---|---|---|---|"]
            L += [f"| {m['bsid']} | {m['name']} | {m['postal_fsa']} | {m['polygon_fsa'] or '(outside every FSA)'} |" for m in mism]
            L.append("")

        L += ["## Suppressed and coded values", "", "Codes are stored as `null` with a flag, never as 0.", "",
              "| source_id | counts |", "|---|---|"]
        for sid, d in self.suppressed.items():
            if d:
                L.append(f"| {sid} | " + ", ".join(f"{k}: {v}" for k, v in sorted(d.items())) + " |")
        L.append("")

        L += ["## Map layers", ""]
        st = self.layers
        if st:
            L.append(f"- FSA polygons: {st.get('fsa_polygons')} ({st.get('fsa_bytes', 0) // 1024} KB)")
            L.append(f"- Approximate board areas: {len(st.get('boards', {}))} boards ({st.get('board_bytes', 0) // 1024} KB)")
            for k, v in st.get("voronoi", {}).items():
                L.append(f"- Nearest-school areas {k}: {v['cells']} cells for {v['schools']} schools ({v['shared_sites']} shared buildings), {v['bytes'] // 1024} KB")
        if self.boards_without_area:
            L.append(f"- Boards with regular schools but no area polygon: {', '.join(self.boards_without_area)}")
        L.append("")
        cs = self.class_size
        if cs:
            L += ["## Class sizes (matched to schools by board and school name)", "",
                  f"- Class-list rows matched to a school: {cs['matched']} school-years; ambiguous names skipped: {cs['ambiguous']}",
                  f"- Schools with class sizes: {cs['schools_with_class_sizes']}",
                  "- Unmatched school-years by year (closed or renamed schools, private/other boards): "
                  + ", ".join(f"{y}: {n}" for y, n in cs["unmatched_by_year"].items()),
                  "- Status on school pages: " + ", ".join(f"{k} {v}" for k, v in sorted(cs.get("by_status", {}).items())), ""]
            if cs.get("unresolved"):
                L += ["Elementary schools whose class lists can't be told apart from a same-named school in their board "
                      "(the lists name schools without a number, so neither gets class sizes, and their pages say so):", ""]
                L += [f"- {u['bsid']} {u['name']} ({u['board']}): same name as {', '.join(u['others'])}" for u in cs["unresolved"]]
                L.append("")
        if self.boundaries:
            L += ["## Official attendance boundaries (boards' public map layers)", "",
                  "Areas are matched to schools by name within the board and level (or by the one school inside the area). "
                  "Unmatched areas are left out: development, holding and dual-attendance areas that don't name one school.", ""]
            for lid, r in self.boundaries.items():
                L.append(f"- {lid} ({r['board']}, {r['level']}, edited {r['edited']}): {r['matched']} of {r['areas']} areas matched"
                         + (f"; not matched: {', '.join(r['unmatched'][:10])}{'…' if len(r['unmatched']) > 10 else ''}" if r["unmatched"] else "")
                         + (f"; name matched but too far from the school, left out: {len(r['far'])}" if r.get("far") else ""))
            L += [""]
        if self.eqao_open:
            L += ["## EQAO open data (years not yet in the Ministry's school file)", ""]
            L += [f"- {sid}: {v['schools']} schools in EQAO's file, {v['matched']} matched to the school list" for sid, v in self.eqao_open.items()]
            L += [""]
        if self.eqao_sq:
            L += ["## EQAO student questionnaire (latest year)", ""]
            L += [f"- {sid}: {v['schools']} schools in EQAO's file, {v['matched']} matched to the school list, "
                  f"{v['withheld']} of those withheld by EQAO (too few students)" for sid, v in self.eqao_sq.items()]
            L += [""]
        if self.eqao_sq_history:
            L += ["## EQAO questionnaire: earlier years shown", "",
                  "Only where EQAO asked the same question with the same answers. Left out otherwise, with the reason.", ""]
            for sid, h in self.eqao_sq_history.items():
                shown = ", ".join(f"{k} ({len(v)})" for k, v in h["comparable"].items())
                left = "; ".join(f"{k}: " + ", ".join(f"{y} {why}" for y, why in sorted(v.items())) for k, v in h["excluded"].items())
                L += [f"- {sid}: earlier years per question: {shown}" + (f". Left out: {left}" if left else "")]
            L += [""]
        if self.proximity:
            L += ["## Nearest-school areas", "",
                  "Drawn only for regular schools families attend by neighbourhood. Not drawn: "
                  + ", ".join(f"{k.replace('_', ' ')} {v}" for k, v in sorted(self.proximity.items()) if k != "drawn")
                  + f"; drawn: {self.proximity.get('drawn', 0)}.", ""]
        lic = Counter(t.get("licence_status") for t in sources_table.values())
        L += ["## Licences of the files used", "",
              "; ".join(f"{sources.LICENCE_STATUS.get(k, k)}: {v} files" for k, v in sorted(lic.items(), key=lambda kv: str(kv[0]))), ""]
        if self.programs:
            pg = self.programs
            L += ["## Programs (French as a second language, SHSM)", "",
                  f"- Schools with French program flags: {pg['fsl_matched']}; school numbers in the file but not in the school list: {len(pg['fsl_unmatched'])}"
                  + (f" ({', '.join(pg['fsl_unmatched'][:12])}{'…' if len(pg['fsl_unmatched']) > 12 else ''})" if pg["fsl_unmatched"] else ""),
                  f"- Schools with SHSM programs: {pg['shsm_matched']}; not in the school list: {len(pg['shsm_unmatched'])}"
                  + (f" ({', '.join(pg['shsm_unmatched'][:12])}{'…' if len(pg['shsm_unmatched']) > 12 else ''})" if pg["shsm_unmatched"] else ""), ""]
        if self.ap_ib:
            L += ["## Programs (Advanced Placement, International Baccalaureate)", "",
                  "Matched by street address and postal code, then by exact name in the same city. Rows below were not matched:",
                  "settle each in pipeline/programs/overrides.json (a school number, \"private:<number>\", or null for not a school we list).", ""]
            for key, title in (("ap", "AP Course Ledger"), ("ib", "IB Schools of Ontario")):
                m = self.ap_ib[key]
                pub = sum(1 for i in m["matched"] if not i.startswith("private:"))
                how = ", ".join(f"{k} {v}" for k, v in sorted(m["how"].items()))
                L.append(f"- {title}: {len(m['matched'])} matched ({pub} public, {len(m['matched']) - pub} private; by {how or 'nothing'}), "
                         f"{len(m['unresolved'])} unresolved, {m['ignored']} set aside by hand")
                for u in m["unresolved"]:
                    r = u["row"]
                    L.append(f"  - `{key}|{r['name']}|{r.get('city') or ''}` ({r.get('address') or 'no address'}): {u['why']}"
                             + (f"; candidates {', '.join(u['candidates'][:5])}" if u["candidates"] else ""))
            L += [f"- Private schools with AP or IB: {self.ap_ib['private']}", ""]
        L += ["## Other gaps", "",
              f"- Schools with a licensed child care site at the same address: {self.childcare_at_school}",
              f"- ... of which offer before- or after-school care there: {self.childcare_before_after}",
              f"- Schools with an EarlyON centre at the same address: {self.earlyon_at_school}",
              f"- Schools not in the current contact list: {sum(1 for s in schools if s['status'] != 'open')}",
              f"- Schools with no EQAO rows at all: {sum(1 for s in schools if not s['eqao'])}",
              f"- FSAs without census figures: {sum(1 for f in fsas.values() if not f['census'])}",
              f"- FSAs with no school inside: {sum(1 for f in fsas.values() if not f['in'])}", ""]
        path.write_text("\n".join(L) + "\n", encoding="utf-8")
