"""App settings, saved as config.json in the data folder and kept across restarts."""

from __future__ import annotations

import hashlib
import json
import os
import threading
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, Optional

from . import __version__
from .calibration import Calibration
from .hpgl import HpglOptions
from .paths import data_dir, shared_import_path

DEFAULT_PIN = "2468"
FLOW_CONTROLS = ("none", "rtscts", "xonxoff", "dsrdtr")
IMPORT_ON_START = "import-on-start.json"


def hash_pin(pin: str) -> str:
    return hashlib.sha256(("myopreva-cutter:" + str(pin)).encode()).hexdigest()


@dataclass
class SerialSettings:
    port: str = "auto"  # "auto" = first FTDI VID_0403/PID_6001 port, else e.g. "COM3"
    # Defaults match the vendor's SignMaster profile for the CUTTER-KX5-390C (listed there as
    # X390C): 38400 baud, hardware RTS/CTS flow control, 8 data bits, no parity, 1 stop bit.
    baudrate: int = 38400
    bytesize: int = 8
    parity: str = "N"
    stopbits: float = 1
    flow_control: str = "rtscts"
    chunk_size: int = 256  # bytes per write
    chunk_delay_ms: int = 20  # pause between chunks
    write_timeout_s: float = 10.0

    def validate(self) -> "SerialSettings":
        self.baudrate = int(self.baudrate)
        if self.baudrate not in (1200, 2400, 4800, 9600, 19200, 38400, 57600, 115200):
            raise ValueError(f"Unsupported baud rate {self.baudrate}")
        if self.flow_control not in FLOW_CONTROLS:
            raise ValueError(f"Flow control must be one of {FLOW_CONTROLS}")
        if self.parity not in ("N", "E", "O"):
            raise ValueError("Parity must be N, E or O")
        self.bytesize = int(self.bytesize)
        self.stopbits = float(self.stopbits)
        self.stopbits = int(self.stopbits) if self.stopbits in (1.0, 2.0) else self.stopbits
        self.chunk_size = max(16, min(4096, int(self.chunk_size)))
        self.chunk_delay_ms = max(0, min(2000, int(self.chunk_delay_ms)))
        self.write_timeout_s = max(1.0, float(self.write_timeout_s))
        self.port = str(self.port or "auto").strip() or "auto"
        return self


@dataclass
class AppConfig:
    language: str = "en"  # "en" or "zh"
    calibration: Calibration = field(default_factory=Calibration)
    serial: SerialSettings = field(default_factory=SerialSettings)
    hpgl: HpglOptions = field(default_factory=HpglOptions)
    watch_folder: str = ""
    watch_enabled: bool = False
    default_cut_offset: float = 0.0
    view: str = "wearer"
    engineer_pin_hash: str = field(default_factory=lambda: hash_pin(DEFAULT_PIN))
    device_id: str = ""
    # Calibration per physical cutter, keyed by the FTDI chip's USB serial number, so the
    # same cutter cuts the same way on any PC that has this file imported.
    cutter_profiles: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    shared_import_stamp: str = ""

    # ------------------------------------------------------------------ (de)serialise
    def to_dict(self, include_secret: bool = True) -> Dict[str, Any]:
        d = asdict(self)
        d["cutter_profiles"] = {k: dict(v) for k, v in self.cutter_profiles.items()}
        if not include_secret:
            d.pop("engineer_pin_hash", None)
        return d

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "AppConfig":
        cfg = cls()
        cfg.update(d)
        return cfg

    def update(self, d: Dict[str, Any]) -> None:
        """Merge a (partial) dict, validating as it goes. Unknown keys are ignored."""
        if "language" in d:
            if d["language"] not in ("en", "zh"):
                raise ValueError("language must be 'en' or 'zh'")
            self.language = d["language"]
        if "calibration" in d:
            merged = {**self.calibration.to_dict(), **(d["calibration"] or {})}
            self.calibration = Calibration.from_dict(merged)
        if "serial" in d:
            merged = {**asdict(self.serial), **(d["serial"] or {})}
            self.serial = SerialSettings(**{k: merged[k] for k in SerialSettings.__dataclass_fields__}).validate()
        if "hpgl" in d:
            merged = {**asdict(self.hpgl), **(d["hpgl"] or {})}

            def _opt_int(key: str) -> Optional[int]:
                v = merged.get(key)
                return None if v is None else int(v)

            self.hpgl = HpglOptions(
                arm=str(merged["arm"]), init=str(merged["init"]),
                force=_opt_int("force"), speed=_opt_int("speed"),
                feed_out=bool(merged["feed_out"]), footer=str(merged["footer"]),
                points_per_command=max(1, min(500, int(merged["points_per_command"]))),
                units_per_mm=float(merged["units_per_mm"]),
            )
        if "watch_folder" in d:
            self.watch_folder = str(d["watch_folder"] or "")
        if "watch_enabled" in d:
            self.watch_enabled = bool(d["watch_enabled"])
        if "default_cut_offset" in d:
            v = float(d["default_cut_offset"])
            if not -3 <= v <= 3:
                raise ValueError("Cut offset must be between -3 and 3 mm")
            self.default_cut_offset = v
        if "view" in d:
            if d["view"] not in ("wearer", "front"):
                raise ValueError("view must be 'wearer' or 'front'")
            self.view = d["view"]
        if "cutter_profiles" in d:
            profiles = {}
            for key, prof in (d["cutter_profiles"] or {}).items():
                key = str(key).strip()
                if not key or not isinstance(prof, dict):
                    continue
                cal = Calibration.from_dict(prof.get("calibration") or {})
                profiles[key] = {"label": str(prof.get("label") or key)[:60], "calibration": cal.to_dict(),
                                 "updated_at": str(prof.get("updated_at") or "")}
            self.cutter_profiles = profiles
        if d.get("engineer_pin_hash"):
            self.engineer_pin_hash = str(d["engineer_pin_hash"])
        if d.get("shared_import_stamp"):
            self.shared_import_stamp = str(d["shared_import_stamp"])
        if d.get("device_id"):
            self.device_id = str(d["device_id"])

    def calibration_for(self, cutter_serial: str) -> Calibration:
        prof = self.cutter_profiles.get(cutter_serial or "")
        return Calibration.from_dict(prof["calibration"]) if prof else self.calibration

    def check_pin(self, pin: str) -> bool:
        return hash_pin(pin) == self.engineer_pin_hash

    def set_pin(self, pin: str) -> None:
        pin = str(pin).strip()
        if not (4 <= len(pin) <= 12 and pin.isdigit()):
            raise ValueError("PIN must be 4 to 12 digits")
        self.engineer_pin_hash = hash_pin(pin)


class ConfigStore:
    """Thread-safe holder for the live config, persisted to ``config.json``."""

    def __init__(self, path: Optional[str] = None):
        self.path = path or os.path.join(data_dir(), "config.json")
        self._lock = threading.RLock()
        self.config = self._load()
        self.import_pending()

    def _load(self) -> AppConfig:
        cfg = AppConfig()
        if os.path.exists(self.path):
            try:
                with open(self.path, "r", encoding="utf-8") as f:
                    cfg = AppConfig.from_dict(json.load(f))
            except (OSError, ValueError, TypeError, KeyError):
                # keep a copy of the unreadable file and start from defaults
                try:
                    os.replace(self.path, self.path + ".bad")
                except OSError:
                    pass
                cfg = AppConfig()
        if not cfg.device_id:
            import uuid
            cfg.device_id = uuid.uuid4().hex
            self.config = cfg
            self.save()
        return cfg

    def save(self) -> None:
        with self._lock:
            tmp = self.path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.config.to_dict(), f, indent=2, ensure_ascii=False)
            os.replace(tmp, self.path)

    def update(self, d: Dict[str, Any]) -> AppConfig:
        with self._lock:
            trial = AppConfig.from_dict(self.config.to_dict())
            trial.update(d)  # raises before anything is changed
            self.config = trial
            self.save()
            return self.config

    # export / import of the machine settings (for cloning a calibrated install)
    def export_dict(self) -> Dict[str, Any]:
        d = self.config.to_dict()
        d.pop("device_id", None)
        d.pop("shared_import_stamp", None)
        return {"app": "MyoPREVA Cutter", "version": __version__, "config": d}

    def import_dict(self, data: Dict[str, Any]) -> AppConfig:
        """Apply an export from another PC. Cutter profiles are merged (incoming wins per cutter)."""
        if not isinstance(data, dict) or "config" not in data:
            raise ValueError("Not a MyoPREVA Cutter config export")
        incoming = dict(data["config"])
        incoming.pop("device_id", None)
        incoming.pop("shared_import_stamp", None)
        incoming.pop("watch_folder", None)  # folders differ between PCs
        incoming.pop("watch_enabled", None)
        if isinstance(incoming.get("serial"), dict):
            incoming["serial"] = {k: v for k, v in incoming["serial"].items() if k != "port"}  # COM numbers differ
        merged = {**self.config.cutter_profiles, **(incoming.get("cutter_profiles") or {})}
        incoming["cutter_profiles"] = merged
        return self.update(incoming)

    def import_pending(self) -> bool:
        """Import a config the installer left behind.

        - ``import-on-start.json`` in this user's data folder is imported once, then renamed.
        - ``import-on-start.json`` in the shared folder (%ProgramData%\MyoPREVA Cutter, written by
          the installer from a ``myopreva-cutter-config.json`` placed next to setup.exe) is
          imported once per user and per version of the file.
        """
        done = False
        own = os.path.join(os.path.dirname(self.path), IMPORT_ON_START)
        if os.path.exists(own):
            try:
                with open(own, "r", encoding="utf-8") as f:
                    self.import_dict(json.load(f))
                os.replace(own, own + ".imported")
                done = True
            except (OSError, ValueError, TypeError, KeyError):
                try:
                    os.replace(own, own + ".bad")
                except OSError:
                    pass
        shared = shared_import_path()
        if shared and os.path.exists(shared):
            try:
                stamp = str(os.path.getmtime(shared))
                if stamp != self.config.shared_import_stamp:
                    with open(shared, "r", encoding="utf-8") as f:
                        self.import_dict(json.load(f))
                    self.config.shared_import_stamp = stamp
                    self.save()
                    done = True
            except (OSError, ValueError, TypeError, KeyError):
                pass
        return done
