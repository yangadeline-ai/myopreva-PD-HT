"""USB serial link to the cutter (FTDI FT232R virtual COM port, standard HPGL).

The CUTTER-KX5-390C exposes an FTDI FT232R (USB VID 0x0403, PID 0x6001)
as a COM port. Speed and blade pressure are set on the machine panel; the
machine sends no completion status, so a successful send means only that
every command left the PC ("commands sent"), not that the cut finished.
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from typing import Callable, List, Optional

from .config import SerialSettings
from .hpgl import chunks

FTDI_VID = 0x0403
FTDI_PID = 0x6001


class CutterError(RuntimeError):
    """A send failed; ``code`` is a short key the UI translates."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


@dataclass
class PortInfo:
    device: str
    description: str
    vid: Optional[int]
    pid: Optional[int]
    serial_number: Optional[str] = None

    @property
    def is_cutter(self) -> bool:
        return self.vid == FTDI_VID and self.pid == FTDI_PID

    def to_dict(self) -> dict:
        return {"device": self.device, "description": self.description,
                "vid": f"{self.vid:04X}" if self.vid is not None else None,
                "pid": f"{self.pid:04X}" if self.pid is not None else None,
                "serial_number": self.serial_number, "is_cutter": self.is_cutter}


def list_ports() -> List[PortInfo]:
    try:
        from serial.tools import list_ports as lp
    except ImportError:  # pragma: no cover
        return []
    ports = [PortInfo(p.device, p.description or "", p.vid, p.pid, p.serial_number) for p in lp.comports()]
    ports.sort(key=lambda p: (not p.is_cutter, p.device))
    return ports


def resolve_port(setting: str) -> str:
    """The port to open: the configured one, or the first FTDI 0403:6001 port for "auto"."""
    if setting and setting != "auto":
        return setting
    for p in list_ports():
        if p.is_cutter:
            return p.device
    raise CutterError("no_cutter", "No cutter found (FTDI VID_0403 / PID_6001). Check the USB cable and power, "
                                   "or choose the COM port in Settings.")


@dataclass
class SendProgress:
    sent: int = 0
    total: int = 0
    state: str = "idle"  # idle | sending | sent | cancelled | error
    error_code: str = ""
    error: str = ""
    port: str = ""
    dry_run: bool = False
    started: float = 0.0
    finished: float = 0.0
    job_id: Optional[int] = None

    def to_dict(self) -> dict:
        return {k: getattr(self, k) for k in self.__dataclass_fields__}


def _open(port: str, s: SerialSettings):
    import serial

    parity = {"N": serial.PARITY_NONE, "E": serial.PARITY_EVEN, "O": serial.PARITY_ODD}[s.parity]
    kw = dict(baudrate=s.baudrate, bytesize=s.bytesize, parity=parity, stopbits=s.stopbits,
              timeout=1, write_timeout=s.write_timeout_s,
              rtscts=s.flow_control == "rtscts", xonxoff=s.flow_control == "xonxoff",
              dsrdtr=s.flow_control == "dsrdtr")
    if "://" in port:  # pyserial URL handlers, e.g. loop:// in tests
        return serial.serial_for_url(port, **kw)
    return serial.Serial(port, **kw)


class Cutter:
    """Sends HPGL in the background, one job at a time, reporting progress."""

    def __init__(self, opener: Callable = _open):
        self._opener = opener
        self._lock = threading.Lock()
        self._cancel = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self.progress = SendProgress()
        self.on_done: Optional[Callable[[SendProgress], None]] = None

    @property
    def busy(self) -> bool:
        return self.progress.state == "sending"

    def test_connection(self, s: SerialSettings) -> str:
        """Open and close the port. Returns the port name."""
        port = resolve_port(s.port)
        try:
            conn = self._opener(port, s)
            conn.close()
        except CutterError:
            raise
        except Exception as exc:  # serial.SerialException, OSError
            raise CutterError("open_failed", f"Could not open {port}: {exc}") from exc
        return port

    def start(self, data: str, s: SerialSettings, *, dry_run: bool = False, job_id: Optional[int] = None,
              wait: bool = False) -> SendProgress:
        with self._lock:
            if self.busy:
                raise CutterError("busy", "The cutter is still receiving the previous job")
            port = resolve_port(s.port)
            payload = data.encode("ascii")
            self._cancel.clear()
            self.progress = SendProgress(0, len(payload), "sending", port=port, dry_run=dry_run,
                                         started=time.time(), job_id=job_id)
            self._thread = threading.Thread(target=self._run, args=(port, payload, s), daemon=True)
            self._thread.start()
        if wait:
            self._thread.join()
        return self.progress

    def cancel(self) -> None:
        self._cancel.set()

    def _run(self, port: str, payload: bytes, s: SerialSettings) -> None:
        p = self.progress
        conn = None
        final = "error"
        try:
            try:
                conn = self._opener(port, s)
            except Exception as exc:
                raise CutterError("open_failed", f"Could not open {port}: {exc}") from exc
            for chunk in chunks(payload, s.chunk_size):
                if self._cancel.is_set():
                    # leave the knife up if we stop part way
                    try:
                        conn.write(b"PU;")
                        conn.flush()
                    except Exception:
                        pass
                    final = "cancelled"
                    return
                try:
                    conn.write(chunk)
                    conn.flush()
                except Exception as exc:
                    code = "timeout" if "timeout" in type(exc).__name__.lower() or "timeout" in str(exc).lower() else "disconnected"
                    raise CutterError(code, f"Sending stopped after {p.sent} of {p.total} bytes: {exc}") from exc
                p.sent += len(chunk)
                if s.chunk_delay_ms:
                    time.sleep(s.chunk_delay_ms / 1000.0)
            final = "sent"
        except CutterError as exc:
            p.error_code, p.error = exc.code, str(exc)
        except Exception as exc:  # pragma: no cover - defensive
            p.error_code, p.error = "unknown", str(exc)
        finally:
            p.finished = time.time()
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass
            # record the outcome (history) before the UI can see the job as finished
            if self.on_done:
                try:
                    self.on_done(SendProgress(**{**p.to_dict(), "state": final}))
                except Exception:
                    pass
            p.state = final
