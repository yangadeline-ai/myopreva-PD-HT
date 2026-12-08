"""Local SQLite job history with one-click re-cut.

Each row stores the full job request (frame source, including the text of
an uploaded or auto-imported shape file) so a job can be rebuilt exactly.
The uuid / device_id / updated_at / synced_at / deleted columns are reserved
for a later cloud sync and are filled in now.
"""

from __future__ import annotations

import json
import os
import sqlite3
import threading
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from .paths import data_dir

SCHEMA_VERSION = 1

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    uuid        TEXT NOT NULL UNIQUE,
    created_at  TEXT NOT NULL,
    updated_at  TEXT NOT NULL,
    order_no    TEXT NOT NULL DEFAULT '',
    notes       TEXT NOT NULL DEFAULT '',
    frame_label TEXT NOT NULL DEFAULT '',
    pd_right    REAL, pd_left REAL, ht_right REAL, ht_left REAL,
    cut_offset  REAL NOT NULL DEFAULT 0,
    channel     TEXT NOT NULL DEFAULT '',   -- serial | usb | dry_run
    status      TEXT NOT NULL DEFAULT '',   -- sent | exported | error | cancelled | sending
    detail      TEXT NOT NULL DEFAULT '',
    request     TEXT NOT NULL,              -- JSON job request, enough to rebuild the job
    calibration TEXT NOT NULL DEFAULT '{}', -- JSON calibration used
    device_id   TEXT NOT NULL DEFAULT '',
    synced_at   TEXT,
    deleted     INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS jobs_created ON jobs(created_at);
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
"""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class History:
    def __init__(self, path: Optional[str] = None, device_id: str = ""):
        self.path = path or os.path.join(data_dir(), "history.db")
        self.device_id = device_id
        self._lock = threading.Lock()
        self._db = sqlite3.connect(self.path, check_same_thread=False)
        self._db.row_factory = sqlite3.Row
        with self._db:
            self._db.executescript(SCHEMA)
            self._db.execute("INSERT OR IGNORE INTO meta(key, value) VALUES ('schema_version', ?)", (str(SCHEMA_VERSION),))

    def close(self) -> None:
        self._db.close()

    def add(self, request: Dict[str, Any], *, frame_label: str, channel: str, status: str,
            calibration: Dict[str, Any], detail: str = "") -> int:
        now = _now()
        with self._lock, self._db:
            cur = self._db.execute(
                """INSERT INTO jobs (uuid, created_at, updated_at, order_no, notes, frame_label, pd_right, pd_left,
                   ht_right, ht_left, cut_offset, channel, status, detail, request, calibration, device_id)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (uuid.uuid4().hex, now, now, str(request.get("order_no", ""))[:100], str(request.get("notes", ""))[:500],
                 frame_label, _f(request.get("pd_right")), _f(request.get("pd_left")), _f(request.get("height_right")),
                 _f(request.get("height_left")), _f(request.get("cut_offset")) or 0.0, channel, status, detail,
                 json.dumps(request, ensure_ascii=False), json.dumps(calibration), self.device_id),
            )
            return int(cur.lastrowid)

    def set_status(self, job_id: int, status: str, detail: str = "") -> None:
        with self._lock, self._db:
            self._db.execute("UPDATE jobs SET status=?, detail=?, updated_at=? WHERE id=?", (status, detail, _now(), job_id))

    def get(self, job_id: int) -> Dict[str, Any]:
        row = self._db.execute("SELECT * FROM jobs WHERE id=? AND deleted=0", (job_id,)).fetchone()
        if row is None:
            raise KeyError(f"No job {job_id}")
        return _row(row, full=True)

    def search(self, query: str = "", limit: int = 200, offset: int = 0) -> List[Dict[str, Any]]:
        sql = "SELECT * FROM jobs WHERE deleted=0"
        args: List[Any] = []
        for word in query.split():
            like = f"%{word}%"
            sql += " AND (order_no LIKE ? OR notes LIKE ? OR frame_label LIKE ? OR created_at LIKE ?)"
            args += [like, like, like, like]
        sql += " ORDER BY id DESC LIMIT ? OFFSET ?"
        args += [int(limit), int(offset)]
        return [_row(r) for r in self._db.execute(sql, args).fetchall()]

    def delete(self, job_id: int) -> None:
        with self._lock, self._db:
            self._db.execute("UPDATE jobs SET deleted=1, updated_at=? WHERE id=?", (_now(), job_id))


def _f(v: Any) -> Optional[float]:
    try:
        return None if v in (None, "") else float(v)
    except (TypeError, ValueError):
        return None


def _row(row: sqlite3.Row, full: bool = False) -> Dict[str, Any]:
    d = dict(row)
    req = json.loads(d.pop("request") or "{}")
    d["calibration"] = json.loads(d.get("calibration") or "{}")
    if full:
        d["request"] = req
    else:
        d["source_kind"] = req.get("source", {}).get("kind", "")
    return d
