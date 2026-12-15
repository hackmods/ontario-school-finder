"""A still picture of a postal area and its schools, drawn when the site is built (audit D9).

The interactive map needs its scripts and tiles before it shows anything. Until then, and in a browser with
scripts off, the page shows this outline with a dot for each school instead of an empty box. It is a sketch,
not a map: no streets, no scale. Positions use a simple equirectangular projection scaled by the cosine of the
area's middle latitude, which is close enough at the size of a postal area.
"""
from __future__ import annotations

import math

from markupsafe import Markup, escape

W = 1000          # viewBox width; the height follows the area's shape
PAD = 0.06        # share of the drawing left empty around the area
MIN_RING = 4.0    # a ring smaller than this (in viewBox units) is a speck: left out
STEPS = (1.5, 3, 6, 12)  # a vertex closer than this to the last one kept is dropped; coarser until the path is small
MAX_PATH = 24_000  # characters: a northern area of many islands stays a light page


def _polygons(geom: dict | None) -> list:
    if not geom:
        return []
    if geom.get("type") == "Polygon":
        return [geom["coordinates"]]
    if geom.get("type") == "MultiPolygon":
        return geom["coordinates"]
    return []


def svg(boundary: dict | None, points: list[dict]) -> Markup:
    """points: dicts with x (longitude), y (latitude), sys (school system) and in (inside the area)."""
    polys = _polygons(boundary)
    pts = [p for p in points if p.get("x") is not None and p.get("y") is not None]
    xs = [c[0] for poly in polys for c in poly[0]] + [p["x"] for p in pts]
    ys = [c[1] for poly in polys for c in poly[0]] + [p["y"] for p in pts]
    if not xs:
        return Markup("")
    k = math.cos(math.radians((min(ys) + max(ys)) / 2))
    w = max((max(xs) - min(xs)) * k, 1e-4)
    h = max(max(ys) - min(ys), 1e-4)
    if w < h / 3:   # a very tall thin area still gets a drawing that is not a sliver
        w = h / 3
    s = W / (w * (1 + 2 * PAD))
    x0 = (min(xs) + max(xs)) / 2 * k - W / s / 2
    y0 = max(ys) + h * PAD
    height = round(h * (1 + 2 * PAD) * s)

    def xy(lon, lat):
        return (lon * k - x0) * s, (y0 - lat) * s

    def path(step: float, min_ring: float) -> str:
        parts = []
        for poly in polys:
            for ring in poly:
                out = []
                for lon, lat in ring:
                    X, Y = xy(lon, lat)
                    if not out or abs(X - out[-1][0]) + abs(Y - out[-1][1]) >= step:
                        out.append((X, Y))
                if len(out) < 3:
                    continue
                bx = max(p[0] for p in out) - min(p[0] for p in out)
                by = max(p[1] for p in out) - min(p[1] for p in out)
                if max(bx, by) < min_ring:
                    continue
                parts.append("M" + " ".join(f"{X:.0f} {Y:.0f}" for X, Y in out) + "Z")
        return "".join(parts)

    for step in STEPS:
        d = path(step, max(MIN_RING, step * 2))
        if len(d) <= MAX_PATH:
            break
    dots = []
    # schools just outside the area first, so the ones inside are drawn on top
    for p in sorted(pts, key=lambda p: bool(p.get("in"))):
        X, Y = xy(p["x"], p["y"])
        cls = f"sys-{escape(p.get('sys') or 'other')}" + ("" if p.get("in") else " ms-near")
        dots.append(f'<circle class="{cls}" cx="{X:.0f}" cy="{Y:.0f}" r="{9 if p.get("in") else 7}"/>')
    area = f'<path class="ms-area" d="{d}" fill-rule="evenodd"/>' if d else ""
    return Markup(f'<svg class="map-static" viewBox="0 0 {W} {height}" preserveAspectRatio="xMidYMid meet" aria-hidden="true" focusable="false">'
                  f'{area}<g class="ms-pts">{"".join(dots)}</g></svg>')
