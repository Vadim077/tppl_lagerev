from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path
import socket
import struct
import threading
import time

AUTH_KEY = b"isu_pt"
AUTH_RESPONSE = b"granted"
GET_CMD = b"get"
DEFAULT_HOSTS = ("95.163.237.76", "84.237.21.36")
CONNECTIONS_PER_SERVER = 4
IO_TIMEOUT = 2.0
MAX_REPEATS = 4

SERVERS = (
    {
        "name": "server1",
        "port": 5123,
        "format": ">Qfh",
        "packet_size": 15,
        "filename": "temp_pressure.csv",
        "header": ("timestamp_us", "temperature", "pressure"),
        "hosts": DEFAULT_HOSTS,
    },
    {
        "name": "server2",
        "port": 5124,
        "format": ">Qiii",
        "packet_size": 21,
        "filename": "accel.csv",
        "header": ("timestamp_us", "x", "y", "z"),
        "hosts": DEFAULT_HOSTS,
    },
)


def recv_exact(sock: socket.socket, size: int) -> bytes:
    """Дочитать ровно ``size`` байт (или вернуть то, что пришло до закрытия)"""
    chunks: list[bytes] = []
    remaining = size
    while remaining > 0:
        chunk = sock.recv(remaining)
        if not chunk:
            break
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


def parse_packet(packet: bytes, cfg: dict) -> tuple[bytes, tuple] | None:
    """Проверить размер и контрольную сумму пакета"""
    if len(packet) != cfg["packet_size"]:
        return None
    payload = packet[:-1]
    if sum(payload) % 256 != packet[-1]:
        return None
    return payload, struct.unpack(cfg["format"], payload)


def is_reasonable_row(cfg: dict, row: tuple) -> bool:
    """Отфильтровать явные аномалии датчика"""
    if cfg["name"] == "server1":
        _, temp, pressure = row
        return math.isfinite(temp) and -50.0 <= temp <= 100.0 and 500 <= pressure <= 1500
    if cfg["name"] == "server2":
        _, x, y, z = row
        return all(-1000 <= v <= 1000 for v in (x, y, z))
    return True


class CsvWriter:
    """Потокобезопасная потоковая запись в CSV с фильтром дублей"""

    def __init__(self, path: Path, header: tuple[str, ...]) -> None:
        self._lock = threading.Lock()
        self._seen: set[bytes] = set()
        self.saved = 0
        self._file = path.open("w", encoding="utf-8", newline="")
        self._writer = csv.writer(self._file)
        self._writer.writerow(header)
        self._file.flush()

    def save(self, key: bytes, row: tuple) -> None:
        with self._lock:
            if key in self._seen:
                return
            self._seen.add(key)
            self._writer.writerow(row)
            self._file.flush()
            self.saved += 1

    def close(self) -> None:
        with self._lock:
            self._file.close()


def worker(
    cfg: dict,
    writer: CsvWriter,
    stats: dict[str, int],
    stats_lock: threading.Lock,
    stop_event: threading.Event,
    deadline: float,
) -> None:
    """Один TCP-поток опроса сервера с автоматическим переподключением"""
    hosts = cfg["hosts"]
    host_idx = 0
    backoff = 0.1

    def add_stat(*, valid: bool) -> None:
        with stats_lock:
            stats["received"] += 1
            if valid:
                stats["valid"] += 1

    def current_timeout() -> float:
        left = deadline - time.monotonic()
        if left <= 0:
            raise TimeoutError
        return min(IO_TIMEOUT, left)

    while not stop_event.is_set() and time.monotonic() < deadline:
        host = hosts[host_idx % len(hosts)]
        sock: socket.socket | None = None

        try:
            sock = socket.create_connection((host, cfg["port"]), timeout=current_timeout())
            sock.settimeout(current_timeout())
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)

            sock.sendall(AUTH_KEY)
            if recv_exact(sock, len(AUTH_RESPONSE)) != AUTH_RESPONSE:
                raise ConnectionError("Auth failed")

            backoff = 0.1
            last_key: bytes | None = None
            repeat_count = 0
            while not stop_event.is_set() and time.monotonic() < deadline:
                sock.settimeout(current_timeout())
                sock.sendall(GET_CMD)
                packet = recv_exact(sock, cfg["packet_size"])
                if not packet:
                    break
                if len(packet) != cfg["packet_size"]:
                    add_stat(valid=False)
                    break

                parsed = parse_packet(packet, cfg)
                if parsed is None:
                    add_stat(valid=False)
                    break

                key, row = parsed
                add_stat(valid=True)

                if key == last_key:
                    repeat_count += 1
                    if repeat_count >= MAX_REPEATS:
                        break
                else:
                    last_key = key
                    repeat_count = 1

                if is_reasonable_row(cfg, row):
                    writer.save(key, row)

        except (OSError, TimeoutError):
            host_idx += 1
            if not stop_event.is_set() and time.monotonic() < deadline:
                left = deadline - time.monotonic()
                stop_event.wait(min(backoff, max(0.0, left)))
                backoff = min(backoff * 2, 1.0)
        finally:
            if sock is not None:
                try:
                    sock.close()
                except OSError:
                    pass


def collect(
    duration: float,
    *,
    servers: tuple[dict, ...] = SERVERS,
    connections: int = CONNECTIONS_PER_SERVER,
    output_dir: Path | None = None,
) -> dict[str, tuple[int, int, int]]:
    """Запустить параллельный сбор и вернуть {сервер: (received, valid, saved)}"""
    base_dir = Path.cwd() if output_dir is None else output_dir
    stop_event = threading.Event()
    deadline = time.monotonic() + duration
    writers: dict[str, CsvWriter] = {}
    stats_map: dict[str, dict[str, int]] = {}
    threads: list[threading.Thread] = []

    for cfg in servers:
        name = cfg["name"]
        writer = CsvWriter(base_dir / cfg["filename"], cfg["header"])
        writers[name] = writer
        stats = {"received": 0, "valid": 0}
        stats_map[name] = stats
        stats_lock = threading.Lock()

        for _ in range(connections):
            t = threading.Thread(
                target=worker,
                args=(cfg, writer, stats, stats_lock, stop_event, deadline),
            )
            threads.append(t)
            t.start()

    try:
        while not stop_event.is_set():
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            stop_event.wait(min(remaining, 0.25))
    except KeyboardInterrupt:
        pass
    finally:
        stop_event.set()
        for t in threads:
            t.join()
        for writer in writers.values():
            writer.close()

    return {
        cfg["name"]: (
            stats_map[cfg["name"]]["received"],
            stats_map[cfg["name"]]["valid"],
            writers[cfg["name"]].saved,
        )
        for cfg in servers
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Сбор показаний с двух TCP-серверов",
    )
    parser.add_argument(
        "--duration",
        type=float,
        default=60.0,
        help="Продолжительность сбора в секундах (по умолчанию: 60).",
    )
    args = parser.parse_args()
    if args.duration <= 0:
        parser.error("--duration должен быть больше 0")

    results = collect(args.duration)
    for name, (received, valid, saved) in results.items():
        print(f"{name}: received={received}, valid={valid}, saved={saved}")


if __name__ == "__main__":
    main()
