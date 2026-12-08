"""Watch a folder for new .OMA files written by a frame tracer (polling, no extra dependencies)."""

from __future__ import annotations

import os
import threading
import time
from collections import deque
from typing import Callable, Deque, Dict, List, Optional, Tuple

EXTENSIONS = (".oma",)


class FolderWatcher:
    """Polls ``folder`` every ``interval`` seconds.

    Files already there when watching starts are ignored. A new file is
    reported once its size has stayed the same for one poll, so a tracer
    that is still writing it is not read half way.
    """

    def __init__(self, interval: float = 1.5, on_new: Optional[Callable[[str], None]] = None):
        self.interval = interval
        self.on_new = on_new
        self.folder = ""
        self._seen: Dict[str, Tuple[float, int]] = {}
        self._pending: Dict[str, int] = {}
        self._events: Deque[dict] = deque(maxlen=50)
        self._seq = 0
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self.error = ""

    def _scan(self) -> Dict[str, Tuple[float, int]]:
        out = {}
        for name in os.listdir(self.folder):
            if name.lower().endswith(EXTENSIONS):
                p = os.path.join(self.folder, name)
                try:
                    st = os.stat(p)
                except OSError:
                    continue
                if os.path.isfile(p):
                    out[p] = (st.st_mtime, st.st_size)
        return out

    def start(self, folder: str) -> None:
        self.stop()
        if not folder or not os.path.isdir(folder):
            raise FileNotFoundError(f"Folder not found: {folder}")
        self.folder = folder
        self._seen = self._scan()
        self._pending = {}
        self.error = ""
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=self.interval * 2 + 1)
        self._thread = None

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def poll_once(self) -> List[str]:
        """One scan; returns files that became ready. Public for tests."""
        ready: List[str] = []
        try:
            now = self._scan()
            self.error = ""
        except OSError as exc:
            self.error = str(exc)
            return ready
        for path, (mtime, size) in now.items():
            if self._seen.get(path) == (mtime, size):
                continue
            if self._pending.get(path) == size and size > 0:
                self._seen[path] = (mtime, size)
                self._pending.pop(path, None)
                ready.append(path)
            else:
                self._pending[path] = size
        for path in ready:
            with self._lock:
                self._seq += 1
                self._events.append({"seq": self._seq, "path": path, "name": os.path.basename(path), "time": time.time()})
            if self.on_new:
                self.on_new(path)
        return ready

    def _loop(self) -> None:
        while not self._stop.wait(self.interval):
            self.poll_once()

    def events_since(self, seq: int) -> List[dict]:
        with self._lock:
            return [e for e in self._events if e["seq"] > seq]
