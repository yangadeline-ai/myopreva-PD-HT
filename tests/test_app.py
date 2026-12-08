"""Tests for the MyoPREVA Cutter desktop app (calibration, HPGL, serial, storage, service, HTTP)."""

import json
import os
import time
import urllib.request

import pytest

from myopreva_app.calibration import Calibration
from myopreva_app.config import AppConfig, ConfigStore, SerialSettings
from myopreva_app.cutter import Cutter, CutterError, resolve_port
from myopreva_app.history import History
from myopreva_app.hpgl import HpglOptions, build, chunks
from myopreva_app.patterns import calibration_pattern
from myopreva_app.watcher import FolderWatcher

W, H = 193.1, 110.0
JOB = {"source": {"kind": "catalogue", "frame_id": "generic-panto-50-20"},
       "pd_right": 32, "pd_left": 32, "height_right": 20, "height_left": 20, "order_no": "A-100", "notes": "test"}
JOB_OUT = {**JOB, "source": {"kind": "catalogue", "frame_id": "generic-wayfarer-52-18"},
           "pd_right": 31, "pd_left": 29, "height_right": 28, "height_left": 28}


@pytest.fixture
def datadir(tmp_path, monkeypatch):
    monkeypatch.setenv("MYOPREVA_DATA_DIR", str(tmp_path / "data"))
    return tmp_path


# ---------------------------------------------------------------- calibration
def corners(cal):
    return [cal.apply_point(p, W, H) for p in [(0, 0), (W, 0), (W, H), (0, H)]]


def test_identity_is_one_to_one():
    cal = Calibration()
    assert cal.is_identity
    assert cal.apply_point((12.3, 45.6), W, H) == (12.3, 45.6)


@pytest.mark.parametrize("rot,size", [(0, (W, H)), (90, (H, W)), (180, (W, H)), (270, (H, W))])
def test_rotation_keeps_sheet_on_origin(rot, size):
    cal = Calibration(rotation=rot)
    pts = corners(cal)
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    assert min(xs) == pytest.approx(0) and min(ys) == pytest.approx(0)
    assert max(xs) == pytest.approx(size[0]) and max(ys) == pytest.approx(size[1])
    assert cal.sheet_size(W, H) == pytest.approx(size)


def test_rotation_direction_is_ccw():
    # a point near the sheet's bottom-right goes to the top-right after 90 deg CCW
    x, y = Calibration(rotation=90).apply_point((W - 1, 1), W, H)
    assert (x, y) == pytest.approx((H - 1, W - 1))


def test_mirror_scale_offset_order():
    cal = Calibration(mirror_x=True, scale_x=1.01, scale_y=0.99, offset_x=5, offset_y=7)
    x, y = cal.apply_point((10, 20), W, H)
    assert x == pytest.approx((W - 10) * 1.01 + 5)
    assert y == pytest.approx(20 * 0.99 + 7)
    x, y = Calibration(mirror_y=True).apply_point((10, 20), W, H)
    assert (x, y) == pytest.approx((10, H - 20))


def test_calibration_validation():
    with pytest.raises(ValueError):
        Calibration(rotation=45).validate()
    with pytest.raises(ValueError):
        Calibration(scale_x=1.5).validate()
    assert Calibration.from_dict({"rotation": "90", "unknown": 1}).rotation == 90


# ---------------------------------------------------------------- HPGL
def test_hpgl_absolute_40_units_closed():
    out = build([[(0, 0), (10, 0), (10, 5)]], options=HpglOptions(points_per_command=2))
    lines = out.strip().split("\n")
    # vendor X390C startup: arm motors, plot-absolute, force, speed
    assert lines[0] == "JKARMS;IN;PA;FS120;VS40;"
    assert lines[1] == "PU0,0;"
    assert lines[2] == "PD400,0,400,200;"
    assert lines[3] == "PD0,0;"  # closes back to the start
    assert lines[4] == "PU;"
    assert lines[-1] == "PU0,0;"  # return home, no PG so the film sheet stays put


def test_hpgl_header_matches_vendor_and_is_tunable():
    assert HpglOptions().header_commands() == "JKARMS;IN;PA;FS120;VS40;"
    # per-cutter force/speed flow into the header
    assert HpglOptions(force=200, speed=60).header_commands() == "JKARMS;IN;PA;FS200;VS60;"
    # omitting force/speed (None) drops those commands; empty arm skips the arm command
    assert HpglOptions(arm="", force=None, speed=None).header_commands() == "IN;PA;"


def test_hpgl_feed_out_optional():
    path = [(1, 1), (20, 1), (20, 20)]
    assert "PG;" not in build([path])  # default keeps the film in the cutter
    assert build([path], options=HpglOptions(feed_out=True)).strip().endswith("PG;")


def test_hpgl_dry_run_never_lowers_knife():
    path = [(1, 1), (20, 1), (20, 20), (1, 20)]
    cut, dry = build([path]), build([path], dry_run=True)
    assert "PD" in cut and "PD" not in dry
    # same coordinates, only the pen command changes
    assert cut.replace("PD", "PU") == dry


def test_hpgl_open_paths_and_duplicates():
    out = build([[(0, 0), (0, 0), (5, 0)]], closed=False)
    assert "PD200,0;" in out and "PD200,0,0,0" not in out


def test_chunks_split_on_commands():
    data = build([[(i, i) for i in range(300)]]).encode()
    parts = list(chunks(data, 64))
    assert b"".join(parts) == data
    assert all(p.endswith((b";", b",")) for p in parts[:-1])
    assert max(len(p) for p in parts) <= 64


def test_pattern_inside_sheet():
    for path in calibration_pattern():
        for x, y in path:
            assert 0 < x < W and 0 < y < H


# ---------------------------------------------------------------- serial
class FakePort:
    def __init__(self, fail_after=None):
        self.data = b""
        self.closed = False
        self.fail_after = fail_after

    def write(self, b):
        if self.fail_after is not None and len(self.data) >= self.fail_after:
            raise OSError("device disconnected")
        self.data += b
        return len(b)

    def flush(self):
        pass

    def close(self):
        self.closed = True


def test_cutter_sends_all_bytes_in_chunks():
    port = FakePort()
    c = Cutter(opener=lambda p, s: port)
    s = SerialSettings(port="COM9", chunk_size=32, chunk_delay_ms=0)
    data = build([[(0, 0), (50, 0), (50, 50)]])
    p = c.start(data, s, wait=True)
    assert p.state == "sent" and p.sent == p.total == len(data)
    assert port.data.decode() == data and port.closed


def test_cutter_reports_disconnect():
    c = Cutter(opener=lambda p, s: FakePort(fail_after=40))
    p = c.start(build([[(i, 0) for i in range(100)]]), SerialSettings(port="COM9", chunk_size=32, chunk_delay_ms=0), wait=True)
    assert p.state == "error" and p.error_code == "disconnected"


def test_cutter_open_failure():
    def boom(p, s):
        raise OSError("access denied")
    p = Cutter(opener=boom).start("IN;", SerialSettings(port="COM9"), wait=True)
    assert p.state == "error" and p.error_code == "open_failed"


def test_real_pyserial_loopback():
    # exercises the real pyserial open path with its loop:// handler
    p = Cutter().start(build([[(0, 0), (5, 5)]]), SerialSettings(port="loop://", chunk_delay_ms=0), wait=True)
    assert p.state == "sent"


def test_auto_port_without_cutter(monkeypatch):
    monkeypatch.setattr("myopreva_app.cutter.list_ports", lambda: [])
    with pytest.raises(CutterError) as e:
        resolve_port("auto")
    assert e.value.code == "no_cutter"
    assert resolve_port("COM4") == "COM4"


# ---------------------------------------------------------------- config / history / watcher
def test_config_persist_export_import(datadir):
    store = ConfigStore()
    assert store.config.check_pin("2468")
    store.update({"calibration": {"offset_x": 3.5, "rotation": 180}, "serial": {"baudrate": 19200}})
    again = ConfigStore()
    assert again.config.calibration.offset_x == 3.5 and again.config.calibration.rotation == 180
    assert again.config.serial.baudrate == 19200
    exported = again.export_dict()
    assert "device_id" not in exported["config"]
    other = ConfigStore(str(datadir / "other.json"))
    other.import_dict(json.loads(json.dumps(exported)))
    assert other.config.calibration.rotation == 180
    with pytest.raises(ValueError):
        other.update({"calibration": {"rotation": 45}})
    assert other.config.calibration.rotation == 180  # unchanged after a bad update
    with pytest.raises(ValueError):
        other.import_dict({"nope": 1})


def test_bad_config_file_falls_back(datadir):
    path = str(datadir / "c.json")
    with open(path, "w") as f:
        f.write("{not json")
    assert ConfigStore(path).config.language == "en"
    assert os.path.exists(path + ".bad")


def test_history_add_search_get(datadir):
    h = History(device_id="dev1")
    a = h.add(JOB, frame_label="Generic Panto 50-20", channel="serial", status="sending", calibration={})
    h.add({**JOB, "order_no": "B-200"}, frame_label="Square", channel="usb", status="exported", calibration={})
    h.set_status(a, "sent")
    assert [j["order_no"] for j in h.search()] == ["B-200", "A-100"]
    assert [j["order_no"] for j in h.search("panto")] == ["A-100"]
    full = h.get(a)
    assert full["status"] == "sent" and full["request"]["pd_right"] == 32 and full["device_id"] == "dev1"
    assert full["uuid"] and full["synced_at"] is None
    h.delete(a)
    assert len(h.search()) == 1


def test_watcher_reports_new_stable_files(tmp_path):
    (tmp_path / "old.OMA").write_text("x")
    w = FolderWatcher(interval=0.05)
    w.folder = str(tmp_path)
    w._seen = w._scan()
    assert w.poll_once() == []
    (tmp_path / "new.OMA").write_text("REQ=FIL\n")
    (tmp_path / "ignore.txt").write_text("x")
    assert w.poll_once() == []  # first sighting: wait for the size to settle
    ready = w.poll_once()
    assert [os.path.basename(p) for p in ready] == ["new.OMA"]
    assert [e["name"] for e in w.events_since(0)] == ["new.OMA"]
    assert w.poll_once() == []


# ---------------------------------------------------------------- service + HTTP
@pytest.fixture
def service(datadir, monkeypatch):
    from myopreva_app.service import AppService
    port = FakePort()
    svc = AppService(cutter=Cutter(opener=lambda p, s: port))
    svc.store.update({"serial": {"port": "COM7", "chunk_delay_ms": 0}})
    svc._fake_port = port
    return svc


def wait_sent(svc):
    for _ in range(200):
        if not svc.cutter.busy:
            return
        time.sleep(0.01)


def test_service_cut_records_history(service):
    r = service.cut(JOB, "cut")
    wait_sent(service)
    assert service.cut_status()["state"] == "sent"
    sent = service._fake_port.data.decode()
    assert sent.startswith("JKARMS;IN;PA;") and "PD" in sent
    assert service.history_get(r["job_id"])["status"] == "sent"


def test_service_out_of_film_locks_cut_but_allows_dry_run(service):
    from myopreva_app.service import ServiceError
    prev = service.preview(JOB_OUT)
    assert not prev["can_cut"] and prev["errors"][0]["code"] == "out_of_film"
    with pytest.raises(ServiceError) as e:
        service.cut(JOB_OUT, "cut")
    assert e.value.code == "locked"
    r = service.cut(JOB_OUT, "dry_run")
    wait_sent(service)
    assert "PD" not in service._fake_port.data.decode()
    assert service.history_get(r["job_id"])["channel"] == "dry_run"


def test_service_applies_calibration(service):
    plain = service.plt_text(JOB)
    service.store.update({"calibration": {"offset_x": 10}})
    moved = service.plt_text(JOB)
    first = lambda t: [int(v) for v in t.split("\n")[1][2:-1].split(",")]
    assert first(moved)[0] - first(plain)[0] == 400 and first(moved)[1] == first(plain)[1]


def test_service_negative_coords_rejected(service):
    from myopreva_app.service import ServiceError
    service.store.update({"calibration": {"offset_x": -50}})
    with pytest.raises(ServiceError) as e:
        service.plt_text(JOB)
    assert e.value.code == "negative_coords"


def test_usb_export(service, tmp_path, monkeypatch):
    usb = tmp_path / "USB"
    usb.mkdir()
    monkeypatch.setenv("MYOPREVA_USB_DIRS", str(usb))
    assert [d["path"] for d in service.usb_drives()] == [str(usb)]
    r1 = service.usb_export(JOB, str(usb))
    r2 = service.usb_export(JOB, str(usb))
    assert os.path.basename(r1["path"]) == "A-100.plt" and os.path.basename(r2["path"]) == "A-100_2.plt"
    assert open(r1["path"]).read().startswith("JKARMS;IN;PA;")
    assert service.history_get(r1["job_id"])["channel"] == "usb"


def test_file_source_oma(service):
    oma = os.path.join(os.path.dirname(__file__), "..", "filmcut", "data", "traces", "146987.OMA")
    text = open(oma, encoding="latin-1").read()
    r = service.preview({**JOB, "source": {"kind": "file", "name": "146987.OMA", "text": text}})
    assert r["frame"]["a"] > 30


def test_engineer_pin(service):
    from myopreva_app.service import ServiceError
    with pytest.raises(ServiceError):
        service.unlock("0000")
    tok = service.unlock("2468")
    service.check_engineer(tok)
    with pytest.raises(ServiceError):
        service.check_engineer("nope")
    service.set_pin("13579")
    assert service.unlock("13579")


def test_http_requires_token(service):
    from myopreva_app.server import AppServer
    srv = AppServer(service, token="t0k")
    srv.start()
    try:
        def call(path, body=None, token="t0k", extra=None):
            req = urllib.request.Request(srv.url.rstrip("/") + path, data=None if body is None else json.dumps(body).encode(),
                                         headers={"X-App-Token": token, "Content-Type": "application/json", **(extra or {})})
            try:
                with urllib.request.urlopen(req) as r:
                    return r.status, r.read()
            except urllib.error.HTTPError as e:
                return e.code, e.read()
        assert call("/api/state", token="wrong")[0] == 403
        code, body = call("/api/state")
        assert code == 200 and json.loads(body)["version"]
        code, body = call("/api/preview", JOB)
        assert code == 200 and json.loads(body)["can_cut"]
        code, body = call("/")
        assert code == 200 and b"t0k" in body
        assert call("/api/engineer")[0] == 403
        tok = json.loads(call("/api/engineer/unlock", {"pin": "2468"})[1])["token"]
        assert call("/api/engineer", extra={"X-Engineer-Token": tok})[0] == 200
        assert call("/api/preview", {**JOB, "pd_right": 99})[0] == 400
    finally:
        srv.stop()


# ---------------------------------------------------------------- calibration per cutter (any PC)
def fake_ports(monkeypatch, serial_number):
    from myopreva_app.cutter import PortInfo
    ports = [] if serial_number is None else [PortInfo("COM5", "USB Serial Port", 0x0403, 0x6001, serial_number)]
    monkeypatch.setattr("myopreva_app.service.list_ports", lambda: ports)
    monkeypatch.setattr("myopreva_app.cutter.list_ports", lambda: ports)


def test_calibration_follows_the_cutter_to_another_pc(datadir, monkeypatch, tmp_path):
    from myopreva_app.service import AppService
    # PC 1: calibrate cutter A
    fake_ports(monkeypatch, "FTA001")
    pc1 = AppService(config=ConfigStore(str(tmp_path / "pc1.json")), history=History(str(tmp_path / "h1.db")))
    pc1.store.update({"serial": {"port": "auto"}})
    d = pc1.engineer_update({"calibration": {"offset_x": 12.5, "rotation": 90}})
    assert d["active_profile"] == "FTA001" and d["calibration"]["offset_x"] == 12.5
    assert pc1.cfg.calibration.offset_x == 0  # default untouched
    exported = pc1.export_config()

    # PC 2: fresh install, config dropped next to the installer -> imported on first start
    pc2_dir = tmp_path / "pc2"
    pc2_dir.mkdir()
    (pc2_dir / "import-on-start.json").write_text(json.dumps(exported))
    store2 = ConfigStore(str(pc2_dir / "config.json"))
    assert "FTA001" in store2.config.cutter_profiles
    assert (pc2_dir / "import-on-start.json.imported").exists()
    pc2 = AppService(config=store2, history=History(str(tmp_path / "h2.db")))
    cal, key = pc2.active_calibration()
    assert key == "FTA001" and cal.offset_x == 12.5 and cal.rotation == 90

    # a different cutter on PC 2 gets the default calibration
    fake_ports(monkeypatch, "FTB999")
    pc2._cutter_cache = None
    cal, key = pc2.active_calibration()
    assert key == "" and cal.offset_x == 0

    # no cutter plugged in (USB-drive export) and one profile -> that profile
    fake_ports(monkeypatch, None)
    pc2._cutter_cache = None
    assert pc2.active_calibration()[1] == "FTA001"


def test_import_keeps_local_port_and_folder(datadir, tmp_path):
    a = ConfigStore(str(tmp_path / "a.json"))
    a.update({"serial": {"port": "COM3"}, "watch_folder": "C:/scanner", "watch_enabled": True})
    b = ConfigStore(str(tmp_path / "b.json"))
    b.update({"serial": {"port": "COM9"}})
    b.import_dict(a.export_dict())
    assert b.config.serial.port == "COM9" and b.config.watch_folder == ""


def test_shared_import_once_per_file(datadir, tmp_path, monkeypatch):
    shared = tmp_path / "shared"
    shared.mkdir()
    monkeypatch.setenv("MYOPREVA_SHARED_DIR", str(shared))
    src = ConfigStore(str(tmp_path / "src.json"))
    src.update({"cutter_profiles": {"FTX1": {"label": "Store 1", "calibration": {"offset_x": 4}}}})
    (shared / "import-on-start.json").write_text(json.dumps(src.export_dict()))
    user1 = ConfigStore(str(tmp_path / "u1.json"))
    assert user1.config.cutter_profiles["FTX1"]["calibration"]["offset_x"] == 4
    user1.update({"cutter_profiles": {}})  # a later local change is not overwritten on restart
    assert ConfigStore(str(tmp_path / "u1.json")).config.cutter_profiles == {}


def test_probe_sends_knife_up_square_without_saving(service):
    r = service.probe(57600, "rtscts")
    wait_sent(service)
    sent = service._fake_port.data.decode()
    assert "PD" not in sent and "PU800,800" in sent
    # probe must not persist: cfg keeps the default 38400 (the confirmed KX5-390C baud)
    assert r["baudrate"] == 57600 and service.cfg.serial.baudrate == 38400
    assert len(service.probe_sequence()) == 18
