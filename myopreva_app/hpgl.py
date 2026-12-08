"""Standard HPGL output for plotter cutters (40 plotter units per mm, absolute)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterator, List, Sequence, Tuple

Point = Tuple[float, float]

UNITS_PER_MM = 40.0  # 0.025 mm per unit: command resolution, not cutting accuracy


@dataclass
class HpglOptions:
    # The CUTTER-KX5-390C profile initialises with "IN;" and uses no SP (pen-select) command.
    header: str = "IN;"
    footer: str = "PU0,0;"
    points_per_command: int = 40  # split long PD runs so small cutter buffers cope
    units_per_mm: float = UNITS_PER_MM


def to_units(p: Point, units_per_mm: float = UNITS_PER_MM) -> Tuple[int, int]:
    return round(p[0] * units_per_mm), round(p[1] * units_per_mm)


def build(paths: Sequence[Sequence[Point]], *, dry_run: bool = False, closed: bool = True,
          options: HpglOptions = HpglOptions()) -> str:
    """HPGL for ``paths`` (mm, y up). Closed paths return to their first point.

    ``dry_run`` moves along exactly the same points with the knife up (PU only),
    so the head traces the cut without touching the film.
    """
    pen = "PU" if dry_run else "PD"
    n = max(1, int(options.points_per_command))
    out: List[str] = [options.header.strip()] if options.header.strip() else []
    for path in paths:
        pts = [to_units(p, options.units_per_mm) for p in path]
        # drop consecutive duplicates (they add nothing and some cutters stall on zero moves)
        clean = [pts[0]] if pts else []
        for q in pts[1:]:
            if q != clean[-1]:
                clean.append(q)
        if len(clean) < 2:
            continue
        if closed and clean[-1] != clean[0]:
            clean.append(clean[0])
        out.append(f"PU{clean[0][0]},{clean[0][1]};")
        rest = clean[1:]
        for i in range(0, len(rest), n):
            chunk = rest[i:i + n]
            out.append(pen + ",".join(f"{x},{y}" for x, y in chunk) + ";")
        out.append("PU;")
    if options.footer.strip():
        out.append(options.footer.strip())
    return "\n".join(out) + "\n"


def extent(paths: Sequence[Sequence[Point]]) -> Tuple[float, float, float, float]:
    xs = [p[0] for path in paths for p in path]
    ys = [p[1] for path in paths for p in path]
    if not xs:
        return (0.0, 0.0, 0.0, 0.0)
    return min(xs), min(ys), max(xs), max(ys)


def chunks(data: bytes, size: int) -> Iterator[bytes]:
    """Split on command boundaries (';'), or failing that after a comma, never inside a number."""
    size = max(16, int(size))
    start = 0
    while start < len(data):
        end = min(start + size, len(data))
        if end < len(data):
            cut = data.rfind(b";", start, end)
            if cut <= start:  # one long command: split between coordinate pairs instead
                cut = data.rfind(b",", start, end)
            if cut > start:
                end = cut + 1
        yield data[start:end]
        start = end
