"""Application service: everything the UI can do, independent of HTTP."""

from __future__ import annotations

import os
import secrets
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from filmcut.fitting import FilmSheet
from filmcut.library import DEFAULT_CATALOGUE, Catalogue
from filmcut.shapes import SHAPE_NAMES, library_frame

from . import __version__
from .calibration import Calibration
from .config import ConfigStore
from .cutter import Cutter, CutterError, SendProgress, list_ports
from .history import History
from .hpgl import build as build_hpgl, extent
from .jobs import JobError, build_job, frame_thumbnail_svg, load_frame
from .patterns import calibration_pattern, pattern_preview_svg
from .usbdrive import list_removable, write_plt
from .watcher import FolderWatcher

SHEET = FilmSheet()


class ServiceError(Exception):
    def __init__(self, code: str, message: str, status: int = 400, **extra):
        super().__init__(message)
        self.code, self.status, self.extra = code, status, extra


class AppService:
    def __init__(self, config: Optional[ConfigStore] = None, history: Optional[History] = None,
                 catalogue_path: str = DEFAULT_CATALOGUE, cutter: Optional[Cutter] = None):
        self.store = config or ConfigStore()
        self.history = history or History(device_id=self.store.config.device_id)
        self.catalogue = Catalogue.load(catalogue_path)
        self.cutter = cutter or Cutter()
        self.cutter.on_done = self._send_done
        self.watcher = FolderWatcher()
        self._engineer_tokens: Dict[str, float] = {}
        self._thumbs: Dict[str, str] = {}
        self._cutter_cache: Optional[Tuple[float, Optional[Dict[str, Any]]]] = None
        cfg = self.store.config
        if cfg.watch_enabled and cfg.watch_folder:
            try:
                self.watcher.start(cfg.watch_folder)
            except OSError:
                pass

    # ------------------------------------------------------------------ helpers
    @property
    def cfg(self):
        return self.store.config

    def _job(self, req: Dict[str, Any]):
        try:
            return build_job(req, self.catalogue, view=self.cfg.view, sheet=SHEET)
        except JobError as exc:
            raise ServiceError(exc.code, str(exc), field=exc.field) from exc

    # -- which cutter is plugged in, and which calibration applies to it
    def connected_cutter(self) -> Optional[Dict[str, Any]]:
        """The first FTDI 0403:6001 port, or the configured port if it is listed."""
        now = time.time()
        if self._cutter_cache and now - self._cutter_cache[0] < 2.0:
            return self._cutter_cache[1]
        ports = list_ports()
        want = self.cfg.serial.port
        found = None
        for p in ports:
            if (want != "auto" and p.device == want) or (want == "auto" and p.is_cutter):
                found = p.to_dict()
                break
        self._cutter_cache = (now, found)
        return found

    def active_calibration(self) -> Tuple[Calibration, str]:
        """(calibration, profile key). Uses the plugged-in cutter's profile; with no cutter
        plugged in and exactly one profile saved, that one (USB-drive export); else the default."""
        cutter = self.connected_cutter()
        sn = (cutter or {}).get("serial_number") or ""
        profiles = self.cfg.cutter_profiles
        if sn and sn in profiles:
            return self.cfg.calibration_for(sn), sn
        if not cutter and len(profiles) == 1:
            key = next(iter(profiles))
            return self.cfg.calibration_for(key), key
        return self.cfg.calibration, ""

    def _hpgl(self, paths, *, dry_run: bool, closed: bool = True) -> str:
        cal, _ = self.active_calibration()
        moved = cal.apply(paths, SHEET.width, SHEET.height)
        x0, y0, _, _ = extent(moved)
        if x0 < -0.01 or y0 < -0.01:
            raise ServiceError("negative_coords", "After calibration the cut path has negative coordinates; "
                                                  "increase the origin offset in the engineer panel")
        return build_hpgl(moved, dry_run=dry_run, closed=closed, options=self.cfg.hpgl)

    def _send_done(self, p: SendProgress) -> None:
        if p.job_id is not None:
            status = {"sent": "sent", "cancelled": "cancelled"}.get(p.state, "error")
            self.history.set_status(p.job_id, status, p.error)

    # ------------------------------------------------------------------ read
    def state(self) -> Dict[str, Any]:
        cfg = self.cfg.to_dict(include_secret=False)
        return {
            "version": __version__,
            "config": cfg,
            "sheet": {"width": SHEET.width, "height": SHEET.height, "film_diameter": SHEET.film_diameter},
            "watch": {"running": self.watcher.running, "folder": self.watcher.folder, "error": self.watcher.error},
            "cutter": self.cutter.progress.to_dict(),
            "profiles": len(self.cfg.cutter_profiles),
            "shapes": SHAPE_NAMES,
        }

    def frames(self, query: str = "") -> List[Dict[str, Any]]:
        out = []
        for m in self.catalogue.search(query):
            if m.id not in self._thumbs:
                try:
                    self._thumbs[m.id] = frame_thumbnail_svg(m.frame())
                except Exception:
                    self._thumbs[m.id] = ""
            out.append({"id": m.id, "label": m.label, "brand": m.brand, "model": m.model, "eye": m.eye,
                        "bridge": m.bridge, "temple": m.temple, "height": m.height, "shape": m.shape,
                        "thumb": self._thumbs[m.id]})
        return out

    def frame_thumb(self, source: Dict[str, Any]) -> Dict[str, Any]:
        try:
            frame = load_frame(source, self.catalogue)
        except JobError as exc:
            raise ServiceError(exc.code, str(exc), field=exc.field) from exc
        return {"thumb": frame_thumbnail_svg(frame), "name": frame.name, "a": round(frame.a("R"), 2),
                "b": round(frame.b("R"), 2), "dbl": round(frame.dbl, 2), "notes": frame.notes}

    def shape_thumb(self, shape: str, eye: float = 50, bridge: float = 18) -> str:
        return frame_thumbnail_svg(library_frame(shape, eye, bridge))

    def preview(self, req: Dict[str, Any]) -> Dict[str, Any]:
        return self._job(req).to_dict()

    def plt_text(self, req: Dict[str, Any], dry_run: bool = False) -> str:
        job = self._job(req)
        return self._hpgl(job.cut_paths(), dry_run=dry_run)

    # ------------------------------------------------------------------ cut
    def cut(self, req: Dict[str, Any], mode: str = "cut") -> Dict[str, Any]:
        if mode not in ("cut", "dry_run"):
            raise ServiceError("bad_mode", "mode must be cut or dry_run")
        job = self._job(req)
        dry = mode == "dry_run"
        if not dry and not job.can_cut:
            raise ServiceError("locked", "Cutting is locked: " + "; ".join(e["message"] for e in job.errors),
                               errors=job.errors)
        data = self._hpgl(job.cut_paths(), dry_run=dry)
        if self.cutter.busy:
            raise ServiceError("busy", "The cutter is still receiving the previous job", 409)
        job_id = self.history.add(req, frame_label=job.to_dict()["frame"]["name"],
                                  channel="dry_run" if dry else "serial", status="sending",
                                  calibration=self.active_calibration()[0].to_dict())
        try:
            p = self.cutter.start(data, self.cfg.serial, dry_run=dry, job_id=job_id)
        except CutterError as exc:
            self.history.set_status(job_id, "error", str(exc))
            raise ServiceError(exc.code, str(exc), 409 if exc.code == "busy" else 400) from exc
        return {"job_id": job_id, "progress": p.to_dict(), "bytes": len(data)}

    def cut_status(self) -> Dict[str, Any]:
        return self.cutter.progress.to_dict()

    def cancel(self) -> Dict[str, Any]:
        self.cutter.cancel()
        return self.cutter.progress.to_dict()

    def usb_drives(self) -> List[Dict[str, Any]]:
        return [d.to_dict() for d in list_removable()]

    def usb_export(self, req: Dict[str, Any], drive: str) -> Dict[str, Any]:
        job = self._job(req)
        if not job.can_cut:
            raise ServiceError("locked", "Export is locked: " + "; ".join(e["message"] for e in job.errors),
                               errors=job.errors)
        if drive not in [d.path for d in list_removable()]:
            raise ServiceError("no_drive", "That USB drive is no longer connected")
        data = self._hpgl(job.cut_paths(), dry_run=False)
        name = req.get("order_no") or time.strftime("cut_%Y%m%d_%H%M%S")
        try:
            path = write_plt(drive, str(name), data)
        except OSError as exc:
            raise ServiceError("write_failed", f"Could not write to {drive}: {exc}") from exc
        job_id = self.history.add(req, frame_label=job.to_dict()["frame"]["name"], channel="usb", status="exported",
                                  calibration=self.active_calibration()[0].to_dict(), detail=path)
        return {"job_id": job_id, "path": path}

    # ------------------------------------------------------------------ history
    def history_list(self, query: str = "") -> List[Dict[str, Any]]:
        return self.history.search(query)

    def history_get(self, job_id: int) -> Dict[str, Any]:
        try:
            return self.history.get(job_id)
        except KeyError as exc:
            raise ServiceError("not_found", str(exc), 404) from exc

    def history_delete(self, job_id: int) -> None:
        self.history.delete(job_id)

    # ------------------------------------------------------------------ settings (store staff)
    def ports(self) -> List[Dict[str, Any]]:
        return [p.to_dict() for p in list_ports()]

    def update_settings(self, d: Dict[str, Any]) -> Dict[str, Any]:
        allowed = {}
        if "language" in d:
            allowed["language"] = d["language"]
        if "port" in d:
            allowed["serial"] = {"port": d["port"]}
        if "watch_folder" in d:
            allowed["watch_folder"] = d["watch_folder"]
        if "watch_enabled" in d:
            allowed["watch_enabled"] = d["watch_enabled"]
        try:
            self.store.update(allowed)
        except (ValueError, TypeError) as exc:
            raise ServiceError("bad_setting", str(exc)) from exc
        self._sync_watcher()
        return self.state()

    def _sync_watcher(self) -> None:
        cfg = self.cfg
        if cfg.watch_enabled and cfg.watch_folder:
            if not self.watcher.running or self.watcher.folder != cfg.watch_folder:
                try:
                    self.watcher.start(cfg.watch_folder)
                except OSError as exc:
                    self.watcher.stop()
                    raise ServiceError("watch_folder", str(exc)) from exc
        else:
            self.watcher.stop()

    def test_serial(self) -> Dict[str, Any]:
        try:
            port = self.cutter.test_connection(self.cfg.serial)
        except CutterError as exc:
            raise ServiceError(exc.code, str(exc)) from exc
        return {"port": port}

    def watch_events(self, since: int) -> List[Dict[str, Any]]:
        return self.watcher.events_since(since)

    def watch_load(self, seq: int) -> Dict[str, Any]:
        for e in self.watcher.events_since(seq - 1):
            if e["seq"] == seq:
                with open(e["path"], "r", encoding="latin-1") as f:
                    return {"name": e["name"], "text": f.read()}
        raise ServiceError("not_found", "That file is no longer in the list", 404)

    # ------------------------------------------------------------------ engineer
    def unlock(self, pin: str) -> str:
        if not self.cfg.check_pin(str(pin)):
            time.sleep(0.5)
            raise ServiceError("bad_pin", "Wrong PIN", 403)
        token = secrets.token_hex(16)
        self._engineer_tokens[token] = time.time()
        return token

    def check_engineer(self, token: str) -> None:
        t = self._engineer_tokens.get(token or "")
        if t is None or time.time() - t > 8 * 3600:
            raise ServiceError("locked_engineer", "Engineer panel is locked", 403)

    def engineer_get(self) -> Dict[str, Any]:
        d = self.cfg.to_dict(include_secret=False)
        self._cutter_cache = None
        cal, key = self.active_calibration()
        cutter = self.connected_cutter()
        d["calibration"] = cal.to_dict()  # what the panel edits: the plugged-in cutter's calibration
        d["active_profile"] = key
        d["cutter"] = cutter
        d["pattern_svg"] = pattern_preview_svg(SHEET)
        d["ports"] = self.ports()
        d["config_path"] = self.store.path
        d["history_path"] = self.history.path
        w, h = cal.sheet_size(SHEET.width, SHEET.height)
        d["footprint"] = {"width": round(w, 2), "height": round(h, 2)}
        return d

    def engineer_update(self, d: Dict[str, Any]) -> Dict[str, Any]:
        allowed = {k: d[k] for k in ("calibration", "serial", "hpgl", "default_cut_offset", "view") if k in d}
        if "calibration" in allowed:
            # Save the calibration with the plugged-in cutter (by its USB serial number), so the
            # same cutter is calibrated on every PC that imports this config. With no identifiable
            # cutter plugged in it becomes the default for cutters that have no profile yet.
            self._cutter_cache = None
            cutter = self.connected_cutter() or {}
            sn = cutter.get("serial_number") or ""
            if sn:
                try:
                    cal = Calibration.from_dict({**self.cfg.calibration_for(sn).to_dict(), **allowed.pop("calibration")})
                except (ValueError, TypeError) as exc:
                    raise ServiceError("bad_setting", str(exc)) from exc
                profiles = dict(self.cfg.cutter_profiles)
                profiles[sn] = {"label": d.get("cutter_label") or (profiles.get(sn) or {}).get("label") or f"Cutter {sn}",
                                "calibration": cal.to_dict(),
                                "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
                allowed["cutter_profiles"] = profiles
        try:
            self.store.update(allowed)
        except (ValueError, TypeError, KeyError) as exc:
            raise ServiceError("bad_setting", str(exc)) from exc
        return self.engineer_get()

    def delete_profile(self, key: str) -> Dict[str, Any]:
        profiles = dict(self.cfg.cutter_profiles)
        profiles.pop(key, None)
        self.store.update({"cutter_profiles": profiles})
        return self.engineer_get()

    def set_pin(self, pin: str) -> None:
        try:
            self.cfg.set_pin(pin)
        except ValueError as exc:
            raise ServiceError("bad_pin_format", str(exc)) from exc
        self.store.save()

    def export_config(self) -> Dict[str, Any]:
        return self.store.export_dict()

    def import_config(self, data: Dict[str, Any]) -> Dict[str, Any]:
        try:
            self.store.import_dict(data)
        except (ValueError, TypeError, KeyError) as exc:
            raise ServiceError("bad_import", str(exc)) from exc
        try:
            self._sync_watcher()
        except ServiceError:
            pass
        return self.engineer_get()

    def pattern(self, mode: str, drive: str = "") -> Dict[str, Any]:
        paths = calibration_pattern(SHEET)
        if mode == "usb":
            if drive not in [d.path for d in list_removable()]:
                raise ServiceError("no_drive", "That USB drive is no longer connected")
            data = self._hpgl(paths, dry_run=False, closed=False)
            return {"path": write_plt(drive, "calibration_test", data)}
        if mode not in ("cut", "dry_run"):
            raise ServiceError("bad_mode", "mode must be cut, dry_run or usb")
        data = self._hpgl(paths, dry_run=mode == "dry_run", closed=False)
        try:
            p = self.cutter.start(data, self.cfg.serial, dry_run=mode == "dry_run")
        except CutterError as exc:
            raise ServiceError(exc.code, str(exc)) from exc
        return {"progress": p.to_dict(), "bytes": len(data)}

    # -- finding the cutter's serial settings when its panel menu is not available
    PROBE_SEQUENCE = [(b, f) for f in ("none", "rtscts", "xonxoff")
                      for b in (9600, 38400, 57600, 115200, 19200, 4800)]

    def probe(self, baudrate: int, flow_control: str) -> Dict[str, Any]:
        """Send a small knife-up square (10 mm, near the origin) with trial serial settings.

        Nothing is saved: the person watches the head and saves the combination that moved it.
        """
        from dataclasses import replace

        try:
            trial = replace(self.cfg.serial, baudrate=int(baudrate), flow_control=str(flow_control)).validate()
        except (ValueError, TypeError) as exc:
            raise ServiceError("bad_setting", str(exc)) from exc
        square = [[(20, 20), (30, 20), (30, 30), (20, 30), (20, 20)]]
        data = build_hpgl(square, dry_run=True, closed=False, options=self.cfg.hpgl)
        try:
            p = self.cutter.start(data, trial, dry_run=True)
        except CutterError as exc:
            raise ServiceError(exc.code, str(exc)) from exc
        return {"progress": p.to_dict(), "baudrate": trial.baudrate, "flow_control": trial.flow_control}

    def probe_sequence(self) -> List[Dict[str, Any]]:
        return [{"baudrate": b, "flow_control": f} for b, f in self.PROBE_SEQUENCE]

    def pattern_plt(self) -> str:
        return self._hpgl(calibration_pattern(SHEET), dry_run=False, closed=False)
