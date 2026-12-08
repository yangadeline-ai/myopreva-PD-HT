"""Where the app keeps its files (config.json, history.db, exports)."""

from __future__ import annotations

import os
import sys

from . import APP_NAME


def data_dir() -> str:
    """Per-user writable folder: %APPDATA%\\MyoPREVA Cutter on Windows.

    ``MYOPREVA_DATA_DIR`` overrides it (tests, portable installs).
    """
    override = os.environ.get("MYOPREVA_DATA_DIR")
    if override:
        path = override
    elif sys.platform == "win32":
        path = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"), APP_NAME)
    else:
        path = os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), "myopreva-cutter")
    os.makedirs(path, exist_ok=True)
    return path


def resource_dir() -> str:
    """Read-only bundled files (static UI). Works from source and from a PyInstaller build."""
    base = getattr(sys, "_MEIPASS", None)
    if base:
        return os.path.join(base, "myopreva_app")
    return os.path.dirname(os.path.abspath(__file__))


def shared_import_path() -> str:
    """Config the installer copies in for every user (Windows: %ProgramData%\\MyoPREVA Cutter)."""
    override = os.environ.get("MYOPREVA_SHARED_DIR")
    if override:
        return os.path.join(override, "import-on-start.json")
    if sys.platform == "win32" and os.environ.get("PROGRAMDATA"):
        return os.path.join(os.environ["PROGRAMDATA"], APP_NAME, "import-on-start.json")
    return ""
