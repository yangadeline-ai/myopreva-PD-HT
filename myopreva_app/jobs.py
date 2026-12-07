"""Turn a job request from the UI into a filmcut layout, preview and cut paths.

Request (JSON)::

    {
      "source": {"kind": "catalogue", "frame_id": "generic-wayfarer-52-18"}
              | {"kind": "shape", "shape": "panto", "eye": 50, "bridge": 20, "lens_height": null}
              | {"kind": "file", "name": "job.OMA", "text": "...", "side": "R", "bridge": null},
      "pd_right": 31, "pd_left": 29, "height_right": 28, "height_left": 28,
      "cut_offset": 0, "order_no": "", "notes": ""
    }

The filmcut algorithms are only called, never changed.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from filmcut.fitting import SIDE_NAME, FilmSheet, Layout, Measurements, build_layout
from filmcut.geometry import bounds
from filmcut.library import Catalogue
from filmcut.shapes import SHAPE_NAMES, FrameShape, library_frame
from filmcut.sources import load_shape_text
from filmcut.writers import preview_svg

PD_RANGE = (18.0, 40.0)  # monocular PD, mm
HT_RANGE = (5.0, 45.0)  # fitting height, mm
SIZE_RANGE = {"eye": (30.0, 70.0), "bridge": (10.0, 30.0), "lens_height": (15.0, 60.0)}
OFFSET_RANGE = (-3.0, 3.0)
MAX_FILE_CHARS = 2_000_000

Point = Tuple[float, float]


class JobError(ValueError):
    def __init__(self, code: str, message: str, field: str = ""):
        super().__init__(message)
        self.code = code
        self.field = field


@dataclass
class JobResult:
    layout: Layout
    frame: FrameShape
    request: Dict[str, Any]
    errors: List[Dict[str, str]] = field(default_factory=list)  # block cutting
    warnings: List[Dict[str, str]] = field(default_factory=list)  # shown, do not block

    @property
    def can_cut(self) -> bool:
        return not self.errors

    def cut_paths(self) -> List[List[Point]]:
        """Both lens outlines in sheet mm, origin bottom-left, y up (left film first)."""
        h = self.layout.sheet.height
        return [[(x, h - y) for x, y in p.outline] for p in self.layout.placements]

    def to_dict(self) -> Dict[str, Any]:
        lay = self.layout
        return {
            "can_cut": self.can_cut,
            "errors": self.errors,
            "warnings": self.warnings,
            "preview_svg": preview_svg(lay),
            "report": lay.report(),
            "frame": {
                "name": self.frame.name or os.path.basename(self.frame.source or ""),
                "a": round(self.frame.a("R"), 2), "b": round(self.frame.b("R"), 2),
                "dbl": round(self.frame.dbl, 2), "frame_pd": round(lay.frame_pd, 2),
            },
            "lenses": [
                {"side": p.side, "slot": p.slot, "fits": p.fits, "max_radius": round(p.max_radius, 2),
                 "inset": round(p.inset, 2), "vertical": round(p.vertical, 2),
                 "shift_x": round(p.shift_x, 2), "shift_y": round(p.shift_y, 2)}
                for p in lay.placements
            ],
            "film_radius": lay.sheet.film_diameter / 2.0,
        }


def _num(req: Dict[str, Any], key: str, required: bool = True) -> Optional[float]:
    v = req.get(key)
    if v in (None, ""):
        if required:
            raise JobError("missing", f"{key} is required", key)
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        raise JobError("not_number", f"{key} must be a number", key) from None


def _in_range(value: float, rng: Tuple[float, float], key: str) -> None:
    if not rng[0] <= value <= rng[1]:
        raise JobError("out_of_range", f"{key} must be between {rng[0]:g} and {rng[1]:g} mm (got {value:g})", key)


def load_frame(source: Dict[str, Any], catalogue: Catalogue) -> FrameShape:
    kind = (source or {}).get("kind")
    sizes = {}
    for k in ("eye", "bridge", "lens_height"):
        v = _num(source, k, required=False)
        if v is not None:
            _in_range(v, SIZE_RANGE[k], k)
        sizes[k] = v
    try:
        if kind == "catalogue":
            try:
                model = catalogue.get(str(source.get("frame_id", "")))
            except KeyError:
                raise JobError("unknown_frame", f"Frame {source.get('frame_id')!r} is not in the catalogue", "frame_id") from None
            return model.frame(sizes["eye"], sizes["bridge"], sizes["lens_height"])
        if kind == "shape":
            shape = source.get("shape")
            if shape not in SHAPE_NAMES:
                raise JobError("unknown_shape", f"Unknown shape {shape!r}", "shape")
            if sizes["eye"] is None or sizes["bridge"] is None:
                raise JobError("missing_size", "Enter the eye size and bridge", "eye")
            return library_frame(shape, sizes["eye"], sizes["bridge"], sizes["lens_height"])
        if kind == "file":
            text = source.get("text") or ""
            if not text or len(text) > MAX_FILE_CHARS:
                raise JobError("bad_file", "The shape file is empty or too large", "file")
            name = str(source.get("name") or "shape.oma")
            ext = os.path.splitext(name)[1]
            frame = load_shape_text(text, ext, side=source.get("side", "R"), bridge=sizes["bridge"],
                                    input_view=source.get("file_view", "front"), name=name)
            frame.name = frame.name or name
            return frame
    except JobError:
        raise
    except (ValueError, KeyError, IndexError, ZeroDivisionError) as exc:
        raise JobError("bad_file", f"Could not read the frame shape: {exc}", "file") from exc
    raise JobError("no_frame", "Choose a frame from the library, upload a shape file or enter a standard size", "source")


def build_job(req: Dict[str, Any], catalogue: Catalogue, *, view: str = "wearer",
              sheet: Optional[FilmSheet] = None) -> JobResult:
    sheet = sheet or FilmSheet()
    values = {}
    for key, rng in (("pd_right", PD_RANGE), ("pd_left", PD_RANGE), ("height_right", HT_RANGE), ("height_left", HT_RANGE)):
        values[key] = _num(req, key)
        _in_range(values[key], rng, key)
    cut_offset = _num(req, "cut_offset", required=False) or 0.0
    _in_range(cut_offset, OFFSET_RANGE, "cut_offset")
    frame = load_frame(req.get("source") or {}, catalogue)
    m = Measurements(values["pd_right"], values["pd_left"], values["height_right"], values["height_left"])
    layout = build_layout(frame, m, sheet, view=view, frame_pd=_num(req, "frame_pd", False),
                          frame_height=_num(req, "frame_height", False), cut_offset=cut_offset)
    result = JobResult(layout, frame, req)
    r = sheet.film_diameter / 2.0
    for p in layout.placements:
        if not p.fits:
            result.errors.append({"code": "out_of_film", "side": p.side,
                                  "message": f"{SIDE_NAME[p.side]} lens outline reaches {p.max_radius:.1f} mm from the "
                                             f"film centre, beyond the {r:.1f} mm film radius",
                                  "value": f"{p.max_radius:.1f}", "limit": f"{r:.1f}"})
        x0, y0, x1, y1 = bounds(p.outline)
        if x0 < 0 or y0 < 0 or x1 > sheet.width or y1 > sheet.height:
            result.errors.append({"code": "off_sheet", "side": p.side,
                                  "message": f"{SIDE_NAME[p.side]} lens outline runs off the film sheet"})
        ht = m.height(p.side)
        if ht <= 0 or ht >= frame.b(p.side):
            result.errors.append({"code": "height_outside_lens", "side": p.side,
                                  "message": f"{SIDE_NAME[p.side]} fitting height {ht:g} mm is outside the lens "
                                             f"(lens height B = {frame.b(p.side):.1f} mm)",
                                  "value": f"{ht:g}", "limit": f"{frame.b(p.side):.1f}"})
    for note in frame.notes:
        result.warnings.append({"code": "frame_note", "message": note})
    return result


def frame_thumbnail_svg(frame: FrameShape, stroke: str = "#163f8a") -> str:
    """Both lenses side by side (front view), sized to fit a small card."""
    r, l = frame.outlines["R"], frame.outlines["L"]
    gap = frame.dbl
    ar = frame.a("R")
    al = frame.a("L")
    # right lens on the left of the picture in front view
    pts_r = [(x - (gap / 2 + ar / 2), -y) for x, y in r]
    pts_l = [(x + (gap / 2 + al / 2), -y) for x, y in l]
    x0, y0, x1, y1 = bounds(pts_r + pts_l)
    pad = 3
    vb = f"{x0 - pad:.1f} {y0 - pad:.1f} {x1 - x0 + 2 * pad:.1f} {y1 - y0 + 2 * pad:.1f}"

    def d(pts):
        return "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts[::4]) + " Z"

    top = min(y for _, y in pts_r + pts_l)
    bridge = (f'<path d="M{-gap / 2 - 1:.1f},{top + 6:.1f} Q0,{top + 1:.1f} {gap / 2 + 1:.1f},{top + 6:.1f}" '
              f'fill="none" stroke="{stroke}" stroke-width="2.4" stroke-linecap="round"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}">'
            f'<path d="{d(pts_r)}" fill="#eef4fc" stroke="{stroke}" stroke-width="2.4"/>'
            f'<path d="{d(pts_l)}" fill="#eef4fc" stroke="{stroke}" stroke-width="2.4"/>{bridge}</svg>')
