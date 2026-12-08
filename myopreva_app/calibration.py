"""Per-machine calibration applied to cut paths just before HPGL output.

Paths come in as sheet millimetres with the origin at the film sheet's
bottom-left corner and y up (the same frame filmcut's PLT writer uses).
The engineer panel sets, in this order:

1. rotation 0 / 90 / 180 / 270 degrees (counter-clockwise), after which the
   rotated sheet is moved back so its corner sits on the origin again;
2. mirror X (flip left-right) and / or mirror Y (flip top-bottom) within
   the (rotated) sheet;
3. scale X / scale Y, a fine factor around 1.0 for machine drift;
4. origin offset X / Y in mm, where the sheet's corner sits on the cutter.

No other step moves or scales the paths, so output stays 1:1 apart from
these values.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Dict, List, Sequence, Tuple

Point = Tuple[float, float]
Path = List[Point]

ROTATIONS = (0, 90, 180, 270)


@dataclass
class Calibration:
    offset_x: float = 0.0  # mm
    offset_y: float = 0.0  # mm
    rotation: int = 0  # degrees CCW, one of ROTATIONS
    mirror_x: bool = False
    mirror_y: bool = False
    scale_x: float = 1.0
    scale_y: float = 1.0

    def validate(self) -> "Calibration":
        if int(self.rotation) not in ROTATIONS:
            raise ValueError(f"Rotation must be one of {ROTATIONS}, not {self.rotation}")
        self.rotation = int(self.rotation)
        for name in ("scale_x", "scale_y"):
            v = float(getattr(self, name))
            if not 0.8 <= v <= 1.2:
                raise ValueError(f"{name} must be between 0.8 and 1.2 (got {v})")
            setattr(self, name, v)
        for name in ("offset_x", "offset_y"):
            v = float(getattr(self, name))
            if not -500 <= v <= 500:
                raise ValueError(f"{name} must be between -500 and 500 mm (got {v})")
            setattr(self, name, v)
        self.mirror_x = bool(self.mirror_x)
        self.mirror_y = bool(self.mirror_y)
        return self

    @classmethod
    def from_dict(cls, d: Dict) -> "Calibration":
        known = {k: d[k] for k in cls.__dataclass_fields__ if k in d}
        return cls(**known).validate()

    def to_dict(self) -> Dict:
        return asdict(self)

    @property
    def is_identity(self) -> bool:
        return self == Calibration()

    def apply_point(self, p: Point, sheet_w: float, sheet_h: float) -> Point:
        x, y = p
        r = self.rotation
        if r == 90:
            x, y = sheet_h - y, x
            w, h = sheet_h, sheet_w
        elif r == 180:
            x, y = sheet_w - x, sheet_h - y
            w, h = sheet_w, sheet_h
        elif r == 270:
            x, y = y, sheet_w - x
            w, h = sheet_h, sheet_w
        else:
            w, h = sheet_w, sheet_h
        if self.mirror_x:
            x = w - x
        if self.mirror_y:
            y = h - y
        return (x * self.scale_x + self.offset_x, y * self.scale_y + self.offset_y)

    def apply(self, paths: Sequence[Sequence[Point]], sheet_w: float, sheet_h: float) -> List[Path]:
        return [[self.apply_point(p, sheet_w, sheet_h) for p in path] for path in paths]

    def sheet_size(self, sheet_w: float, sheet_h: float) -> Tuple[float, float]:
        """Footprint of the sheet on the cutter bed after rotation and scale (mm)."""
        w, h = (sheet_h, sheet_w) if self.rotation in (90, 270) else (sheet_w, sheet_h)
        return w * self.scale_x, h * self.scale_y
