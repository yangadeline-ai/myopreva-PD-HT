"""Standard HPGL output for plotter cutters (40 plotter units per mm, absolute)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterator, List, Optional, Sequence, Tuple

Point = Tuple[float, float]

UNITS_PER_MM = 40.0  # 0.025 mm per unit: command resolution, not cutting accuracy


@dataclass
class HpglOptions:
    """HPGL framing for the CUTTER-KX5-390C (vendor model X390C, profile ccdmm_com_base).

    The vendor's SignMaster profile does not send a bare ``IN;``. It arms the motors
    (``JKARMS;``) first, then initialises with plot-absolute (``IN;PA;``) and sets the
    cutting force (``FS``) and speed (``VS``). Without the arm command the carriage servo
    can stay disengaged, so only the film-feed roller moves. We deliberately omit the
    vendor's trailing ``PG;`` (page advance): on a roll it nudges the media, but on a small
    MyoPREVA film sheet it ejects the whole piece. ``feed_out`` re-enables ``PG;`` if wanted.
    """
    arm: str = "JKARMS;"            # engage the motors; empty string to skip
    init: str = "IN;PA;"           # reset + plot-absolute
    force: Optional[int] = 120      # FS<force>; cutting force (g), per-cutter tunable
    speed: Optional[int] = 40       # VS<speed>; blade speed, per-cutter tunable
    feed_out: bool = False          # True appends PG; to advance/eject the finished piece
    footer: str = "PU0,0;"         # return the carriage to the origin
    points_per_command: int = 40    # split long PD runs so small cutter buffers cope
    units_per_mm: float = UNITS_PER_MM

    def header_commands(self) -> str:
        """The startup string: arm, init, force and speed, as the vendor profile sends it."""
        parts = [self.arm.strip(), self.init.strip()]
        if self.force is not None:
            parts.append(f"FS{int(self.force)};")
        if self.speed is not None:
            parts.append(f"VS{int(self.speed)};")
        return "".join(p for p in parts if p)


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
    header = options.header_commands()
    out: List[str] = [header] if header else []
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
    if options.feed_out:
        out.append("PG;")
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
