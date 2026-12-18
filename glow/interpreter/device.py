from typing import Any
from .errors import RuntimeError_
from .led import Led

DEVICE_LED_COUNT = 8
FRAME_LENGTH = 49  # 'F' + 8 * 6 hex-символов


def build_frame(leds: list[Led]) -> str:
    """Собирает кадр из 49 символов"""
    if len(leds) > DEVICE_LED_COUNT:
        raise RuntimeError_(1, 1, f"device supports at most {DEVICE_LED_COUNT} LEDs, got {len(leds)}")

    colors = [led.effective_hex() for led in leds]
    while len(colors) < DEVICE_LED_COUNT:
        colors.append("000000")
    return "F" + "".join(colors)


class SerialDevice:
    """Обмен кадрами с устройством"""

    def __init__(self, port: str | None = None, stream: Any = None) -> None:
        self.port = port
        self._stream = stream
        self._owns_stream = stream is None

    def connect(self) -> None:
        """Открывает порт и ждёт READY"""
        if self._stream is None:
            if not self.port:
                raise RuntimeError_(1, 1, "device port is not specified")
            try:
                self._stream = open(self.port, "r+b", buffering=0)
            except OSError as exc:
                raise RuntimeError_(1, 1, f"cannot open port '{self.port}': {exc}") from exc

        greeting = self._readline()
        if greeting != "READY":
            raise RuntimeError_(1, 1, f"expected READY from device, got {greeting!r}")

    def send_frame(self, frame: str) -> None:
        """Отправляет кадр и ждёт OK"""
        if self._stream is None:
            raise RuntimeError_(1, 1, "device is not connected")
        try:
            self._stream.write((frame + "\n").encode("utf-8"))
            if hasattr(self._stream, "flush"):
                self._stream.flush()
        except OSError as exc:
            raise RuntimeError_(1, 1, f"failed to write frame: {exc}") from exc

        reply = self._readline()
        if reply != "OK":
            raise RuntimeError_(1, 1, f"device returned {reply or 'no response'}")

    def _readline(self) -> str:
        """Читает одну строку из порта"""
        try:
            raw = self._stream.readline()
        except OSError as exc:
            raise RuntimeError_(1, 1, f"failed to read from device: {exc}") from exc
        if isinstance(raw, bytes):
            return raw.decode("utf-8", errors="replace").strip()
        return str(raw).strip()

    def close(self) -> None:
        """Закрывает порт"""
        if self._owns_stream and self._stream is not None:
            self._stream.close()
            self._stream = None

    def __enter__(self) -> "SerialDevice":
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()
