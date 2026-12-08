"""Find removable USB drives and write .plt files to them (fallback when serial is unavailable)."""

from __future__ import annotations

import os
import re
import string
import sys
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class Drive:
    path: str
    label: str
    free_bytes: Optional[int] = None

    def to_dict(self) -> dict:
        return {"path": self.path, "label": self.label, "free_bytes": self.free_bytes}


def _windows_drives() -> List[Drive]:  # pragma: no cover - Windows only
    import ctypes

    k32 = ctypes.windll.kernel32
    DRIVE_REMOVABLE = 2
    drives = []
    mask = k32.GetLogicalDrives()
    for i, letter in enumerate(string.ascii_uppercase):
        if not mask & (1 << i):
            continue
        root = f"{letter}:\\"
        if k32.GetDriveTypeW(ctypes.c_wchar_p(root)) != DRIVE_REMOVABLE:
            continue
        name = ctypes.create_unicode_buffer(261)
        ok = k32.GetVolumeInformationW(ctypes.c_wchar_p(root), name, 261, None, None, None, None, 0)
        if not ok:  # no media in the slot
            continue
        free = ctypes.c_ulonglong(0)
        k32.GetDiskFreeSpaceExW(ctypes.c_wchar_p(root), None, None, ctypes.byref(free))
        drives.append(Drive(root, name.value or "USB", free.value))
    return drives


def _posix_drives() -> List[Drive]:
    roots = []
    user = os.environ.get("USER", "")
    for base in ("/media", f"/media/{user}", f"/run/media/{user}", "/Volumes"):
        if os.path.isdir(base):
            for name in sorted(os.listdir(base)):
                p = os.path.join(base, name)
                if os.path.ismount(p) and p != "/Volumes/Macintosh HD":
                    roots.append(Drive(p, name))
    return roots


def list_removable() -> List[Drive]:
    override = os.environ.get("MYOPREVA_USB_DIRS")  # tests / unusual setups: path list
    if override:
        return [Drive(p, os.path.basename(p.rstrip("/\\")) or p) for p in override.split(os.pathsep) if os.path.isdir(p)]
    if sys.platform == "win32":
        return _windows_drives()
    return _posix_drives()


def safe_name(name: str) -> str:
    name = re.sub(r"[^A-Za-z0-9_\-]+", "_", name).strip("_")
    return (name or "job")[:40]


def write_plt(drive_path: str, base_name: str, data: str) -> str:
    """Write ``data`` as <base_name>.plt in the drive root, never overwriting. Returns the file path."""
    if not os.path.isdir(drive_path):
        raise FileNotFoundError(f"Drive {drive_path} is not available")
    stem = safe_name(base_name)
    path = os.path.join(drive_path, stem + ".plt")
    n = 2
    while os.path.exists(path):
        path = os.path.join(drive_path, f"{stem}_{n}.plt")
        n += 1
    with open(path, "w", encoding="ascii", newline="\n") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    return path
