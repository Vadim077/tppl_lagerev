import io
import pytest

from interpreter.device import FRAME_LENGTH, SerialDevice, build_frame
from interpreter.errors import RuntimeError_
from interpreter.led import Led


class FakeStream:
    """Имитация последовательного порта для тестов без железа"""

    def __init__(self, responses: list[bytes]) -> None:
        self.responses = list(responses)
        self.written: list[str] = []
        self.closed = False

    def readline(self) -> bytes:
        return self.responses.pop(0) if self.responses else b""

    def write(self, data: bytes) -> int:
        self.written.append(data.decode("utf-8"))
        return len(data)

    def flush(self) -> None:
        pass

    def close(self) -> None:
        self.closed = True


def test_build_frame_padding_and_brightness():
    leds = [Led(is_on=True, color="#FF0000", brightness=50), Led(is_on=False, color="#00FF00", brightness=100)]
    frame = build_frame(leds)
    assert len(frame) == FRAME_LENGTH
    # ceil(255 * 50 / 100) = 128 = 0x80; второй выключен -> 000000; остальные 6 -> 000000
    assert frame == "F800000" + "000000" * 7


def test_build_frame_too_many_leds():
    with pytest.raises(RuntimeError_):
        build_frame([Led() for _ in range(9)])


def test_serial_device_protocol_success():
    stream = FakeStream([b"READY\n", b"OK\n"])
    with SerialDevice(stream=stream) as dev:
        frame = "F" + "000000" * 8
        dev.send_frame(frame)
    assert stream.written == ["F" + "000000" * 8 + "\n"]


def test_serial_device_skips_startup_garbage():
    stream = FakeStream([b"\xff\xfegarbage\n", b"\x00READY\n", b"OK\n"])
    with SerialDevice(stream=stream) as dev:
        dev.send_frame("F" + "000000" * 8)
    assert stream.written == ["F" + "000000" * 8 + "\n"]


def test_serial_device_errors():
    with pytest.raises(RuntimeError_):
        SerialDevice().connect()

    with pytest.raises(RuntimeError_):
        SerialDevice(port="non_existent_port_xyz").connect()

    dev = SerialDevice(stream=FakeStream([b"READY\n", b"ERR\n"]))
    dev.connect()
    with pytest.raises(RuntimeError_):
        dev.send_frame("F" + "000000" * 8)

    with pytest.raises(RuntimeError_):
        SerialDevice(stream=FakeStream([])).send_frame("F" + "000000" * 8)
