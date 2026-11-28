import io

from PIL import Image

from photobox.core.collage import PRINT_SIZE, compose
from photobox.core.events import CaptureDone, DeviceFailed, DeviceReady, PrintDone, SaveDone
from photobox.devices.sim.devices import SimCamera, SimPrinter, SimStorage
from photobox.devices.sim.faults import SIM_FAULTS, FaultSwitch


def make(cls, tmp_path=None, **kw):
    events = []
    faults = FaultSwitch()
    args = (events.append, faults) + ((tmp_path,) if tmp_path is not None else ())
    return cls(*args, delay=0, **kw), events, faults


def test_camera_ready_and_capture():
    cam, events, _ = make(SimCamera, preview_fps=0)
    cam.check()
    cam.capture(0)
    assert events[0] == DeviceReady("camera")
    assert isinstance(events[1], CaptureDone)
    assert Image.open(io.BytesIO(events[1].image)).size == SimCamera.CAPTURE_SIZE


def test_camera_fault_persists_until_fixed():
    cam, events, faults = make(SimCamera, preview_fps=0)
    faults.set("camera.hung", True)
    cam.check()
    cam.check()
    faults.set("camera.hung", False)
    cam.check()
    assert [type(e) for e in events] == [DeviceFailed, DeviceFailed, DeviceReady]


def test_printer_writes_output(tmp_path):
    printer, events, _ = make(SimPrinter, tmp_path, print_seconds=0)
    printer.print_image(b"jpeg-data")
    assert events == [PrintDone()]
    assert (tmp_path / "print-0001.jpg").read_bytes() == b"jpeg-data"


def test_printer_fault(tmp_path):
    printer, events, faults = make(SimPrinter, tmp_path, print_seconds=0)
    faults.set("printer.no_tray", True)
    printer.print_image(b"x")
    assert events == [DeviceFailed("printer", "printer.no_tray", "simulated")]


def test_storage_missing_and_config_dir(tmp_path):
    storage, events, faults = make(SimStorage, tmp_path)
    assert storage.config_dir() == tmp_path
    faults.set("storage.missing", True)
    storage.check()
    assert events[-1].error_id == "storage.missing"
    assert storage.config_dir() is None


def test_storage_saves_dcf(tmp_path):
    storage, events, _ = make(SimStorage, tmp_path)
    storage.save([b"a", b"b", b"c", b"d"], b"collage")
    assert events[-1] == SaveDone(1)
    assert [e.done for e in events[:-1]] == [1, 2, 3, 4, 5]  # one Progress per file
    assert (tmp_path / "DCIM" / "100PHOTO" / "PBOX0005.JPG").read_bytes() == b"collage"


def test_all_sim_faults_exist_in_catalog():
    from photobox.core.errors import CATALOG
    for _device, error_id, _label in SIM_FAULTS:
        assert error_id in CATALOG


def test_collage_has_print_size():
    cam, events, _ = make(SimCamera, preview_fps=0)
    for i in range(4):
        cam.capture(i)
    collage = compose([e.image for e in events])
    assert Image.open(io.BytesIO(collage)).size == PRINT_SIZE
