import time
from typing import Any
from .errors import RuntimeError_
from .led import Led

try:
    import serial
except ImportError:  # pragma: no cover
    serial = None

_SERIAL_ERRORS = (OSError, serial.SerialException) if serial is not None else (OSError,)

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

    def __init__(
        self,
        port: str | None = None,
        stream: Any = None,
        baudrate: int = 115200,
        timeout: float = 2.0,
    ) -> None:
        self.port = port
        self._stream = stream
        self._owns_stream = stream is None
        self.baudrate = baudrate
        self.timeout = timeout

    def connect(self) -> None:
        """Открывает порт и ждёт READY"""
        if self._stream is None:
            if not self.port:
                raise RuntimeError_(1, 1, "device port is not specified")
            try:
                if serial is not None:
                    self._stream = serial.Serial(
                        port=self.port,
                        baudrate=self.baudrate,
                        timeout=self.timeout,
                    )
                else:
                    self._stream = open(self.port, "r+b", buffering=0)
            except _SERIAL_ERRORS as exc:
                raise RuntimeError_(1, 1, f"cannot open port '{self.port}': {exc}") from exc

        # Пропускаем стартовый мусор с линии до прихода READY (или таймаута)
        deadline = time.monotonic() + self.timeout
        while time.monotonic() < deadline:
            greeting = self._readline()
            if not greeting or "READY" in greeting:
                break

    def send_frame(self, frame: str) -> None:
        """Отправляет кадр и ждёт OK"""
        if self._stream is None:
            raise RuntimeError_(1, 1, "device is not connected")
        try:
            self._stream.write((frame + "\n").encode("utf-8"))
            if hasattr(self._stream, "flush"):
                self._stream.flush()
        except _SERIAL_ERRORS as exc:
            raise RuntimeError_(1, 1, f"failed to write frame: {exc}") from exc

        reply = self._readline()
        while reply == "READY":
            reply = self._readline()
        if reply != "OK":
            raise RuntimeError_(1, 1, f"device returned {reply or 'no response'}")

    def _readline(self) -> str:
        """Читает одну строку из порта"""
        try:
            raw = self._stream.readline()
        except _SERIAL_ERRORS as exc:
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
