"""Minimal stand-in for the python-gphoto2 module, scriptable per test."""

from __future__ import annotations

import io
import threading

from PIL import Image, ImageDraw

GP_CAPTURE_IMAGE = 0
GP_FILE_TYPE_NORMAL = 1


class GPhoto2Error(Exception):
    def __init__(self, code: int):
        super().__init__(f"[{code}] fake error")
        self.code = code


def jpeg(bright: bool = True, size=(768, 512)) -> bytes:
    img = Image.new("RGB", size, (30, 30, 30) if not bright else (120, 140, 160))
    if bright:
        draw = ImageDraw.Draw(img)
        for x in range(0, size[0], 16):
            draw.line([(x, 0), (x, size[1])], fill="white", width=3)
    else:
        img = Image.new("RGB", size, (3, 3, 3))
    out = io.BytesIO()
    img.save(out, "JPEG")
    return out.getvalue()


class _File:
    def __init__(self, data: bytes):
        self._data = data

    def get_data_and_size(self):
        return memoryview(self._data)


class _Path:
    folder = "/"
    name = "capt0000.jpg"


class _Widget:
    def __init__(self, camera, name):
        self._camera, self._name = camera, name

    def set_value(self, value):
        if self._name in self._camera.missing_settings:
            raise GPhoto2Error(-2)
        self._camera.pending[self._name] = value


class _Config:
    def __init__(self, camera):
        self._camera = camera

    def get_child_by_name(self, name):
        return _Widget(self._camera, name)


class FakeCameraBehaviour:
    """Shared, test-controlled behaviour of all fake cameras."""

    def __init__(self):
        self.init_error: int | None = None
        self.capture_error: int | None = None
        self.preview_error: int | None = None
        self.preview_bright = True
        self.missing_settings: set[str] = set()
        self.log: list[tuple] = []
        self.settings: dict[str, object] = {}
        self.lock = threading.Lock()


class _Lookup(list):
    """CameraAbilitiesList / PortInfoList stand-in."""

    def load(self):
        pass

    def lookup_model(self, name):
        return self.index(name)

    def lookup_path(self, path):
        return self.index(path)


class FakeGPhoto2:
    """Module-like object: pass as `gp=` to GPhotoCamera."""

    GP_CAPTURE_IMAGE = GP_CAPTURE_IMAGE
    GP_FILE_TYPE_NORMAL = GP_FILE_TYPE_NORMAL
    GPhoto2Error = GPhoto2Error

    def __init__(self):
        self.behaviour = FakeCameraBehaviour()
        b = self.behaviour
        # Like on the device: our own stick with a DCIM folder is listed first
        b.detected = [("Mass Storage Camera", "disk:/media/pi/PHOTOBOX"),
                      ("Canon EOS 1000D", "usb:001,008")]

        class CameraFactory:
            def __call__(self_inner):
                return _FakeCamera(b)

            @staticmethod
            def autodetect():
                return list(b.detected)

        self.Camera = CameraFactory()

    @staticmethod
    def CameraAbilitiesList():  # noqa: N802
        return _Lookup(["Mass Storage Camera", "Canon EOS 1000D"])

    @staticmethod
    def PortInfoList():  # noqa: N802
        return _Lookup(["disk:/media/pi/PHOTOBOX", "usb:001,008"])


class _FakeCamera:
    def __init__(self, b: FakeCameraBehaviour):
        self._b = b
        self.pending: dict[str, object] = {}
        self.missing_settings = b.missing_settings

    def _log(self, *entry):
        with self._b.lock:
            self._b.log.append(entry)

    def set_abilities(self, abilities):
        self.abilities = abilities

    def set_port_info(self, port):
        self.port = port

    def init(self):
        self._log("init", getattr(self, "port", None))
        if self._b.init_error is not None:
            raise GPhoto2Error(self._b.init_error)

    def exit(self):
        self._log("exit")

    def get_config(self):
        self.pending = {}
        return _Config(self)

    def set_config(self, _config):
        for name, value in self.pending.items():
            self._b.settings[name] = value
            self._log("set", name, value)

    def capture_preview(self):
        if self._b.preview_error is not None:
            raise GPhoto2Error(self._b.preview_error)
        return _File(jpeg(self._b.preview_bright))

    def capture(self, _kind):
        self._log("capture", self._b.settings.get("viewfinder"))
        if self._b.capture_error is not None:
            raise GPhoto2Error(self._b.capture_error)
        return _Path()

    def file_get(self, _folder, _name, _kind):
        return _File(jpeg(True, (1944, 1296)))

    def file_delete(self, _folder, _name):
        self._log("delete")
