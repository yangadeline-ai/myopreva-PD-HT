"""Calibration test pattern for the 193.1 x 110 mm blue test film.

All paths are open polylines in sheet mm (origin bottom-left, y up), so they
go through the same calibration and HPGL steps as a real job. The pattern
has corner brackets inset from the sheet edge, crosshairs at both 72 mm film
circle centres, an arrow pointing at the sheet's top edge and an "L" / "R"
over the left and right film circles (sheet-left / sheet-right as the film is
laid in the store, which is the wearer's left / right lens).
"""

from __future__ import annotations

from typing import List, Tuple

from filmcut.fitting import FilmSheet

Point = Tuple[float, float]


def calibration_pattern(sheet: FilmSheet = FilmSheet(), inset: float = 3.0, tick: float = 10.0,
                        cross: float = 8.0) -> List[List[Point]]:
    w, h = sheet.width, sheet.height
    paths: List[List[Point]] = []
    i, t = inset, tick
    # corner brackets
    paths += [
        [(i, i + t), (i, i), (i + t, i)],
        [(w - i - t, i), (w - i, i), (w - i, i + t)],
        [(w - i, h - i - t), (w - i, h - i), (w - i - t, h - i)],
        [(i + t, h - i), (i, h - i), (i, h - i - t)],
    ]
    # crosshairs at the film centres (sheet y is measured down from the top in FilmSheet)
    cy = h - sheet.center_from_top
    for cx in (sheet.left_center_x, sheet.left_center_x + sheet.center_distance):
        paths.append([(cx - cross, cy), (cx + cross, cy)])
        paths.append([(cx, cy - cross), (cx, cy + cross)])
    # arrow to the top edge, between the circles
    mx = w / 2.0
    paths.append([(mx, cy - 6), (mx, cy + 14)])
    paths.append([(mx - 4, cy + 10), (mx, cy + 14), (mx + 4, cy + 10)])
    # letters above the crosshairs: L on the left circle, R on the right one
    lx, rx, ly = sheet.left_center_x, sheet.left_center_x + sheet.center_distance, cy + 16
    paths.append([(lx - 2.5, ly + 8), (lx - 2.5, ly), (lx + 3, ly)])
    paths.append([(rx - 2.5, ly), (rx - 2.5, ly + 8), (rx + 1.5, ly + 8), (rx + 3, ly + 6.5), (rx + 3, ly + 5.5),
                  (rx + 1.5, ly + 4), (rx - 2.5, ly + 4)])
    paths.append([(rx, ly + 4), (rx + 3, ly)])
    return paths


def pattern_preview_svg(sheet: FilmSheet = FilmSheet()) -> str:
    """The pattern drawn on the sheet, for the engineer panel."""
    w, h = sheet.width, sheet.height
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:g} {h:g}" width="100%">',
           f'<rect width="{w:g}" height="{h:g}" fill="#1c5fb8"/>']
    cy = sheet.center_from_top
    for cx in (sheet.left_center_x, sheet.left_center_x + sheet.center_distance):
        out.append(f'<circle cx="{cx:g}" cy="{cy:g}" r="{sheet.film_diameter / 2:g}" fill="none" '
                   f'stroke="#ffffff" stroke-opacity="0.5" stroke-width="0.5" stroke-dasharray="2 2"/>')
    for path in calibration_pattern(sheet):
        d = " ".join(f"{x:.2f},{h - y:.2f}" for x, y in path)
        out.append(f'<polyline points="{d}" fill="none" stroke="#ffffff" stroke-width="0.6"/>')
    out.append("</svg>")
    return "".join(out)
