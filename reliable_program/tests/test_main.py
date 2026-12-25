import csv
from pathlib import Path
import socket
import struct
import sys
import tempfile
import threading
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from main import (
    AUTH_KEY,
    AUTH_RESPONSE,
    GET_CMD,
    SERVERS,
    CsvWriter,
    collect,
    is_reasonable_row,
    parse_packet,
)

SERVER1, SERVER2 = SERVERS


def make_packet(fmt: str, *values) -> bytes:
    payload = struct.pack(fmt, *values)
    return payload + bytes([sum(payload) % 256])


def start_mock_server(responses: list[bytes]) -> tuple[int, threading.Event, threading.Thread]:
    """Локальный TCP-сервер для проверки протокола, битых пакетов и дубликатов."""
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", 0))
    srv.listen(8)
    srv.settimeout(0.2)
    port = srv.getsockname()[1]
    stop_event = threading.Event()
    lock = threading.Lock()
    state = {"i": 0}

    def handle(conn: socket.socket) -> None:
        with conn:
            conn.settimeout(0.5)
            try:
                if conn.recv(len(AUTH_KEY)) != AUTH_KEY:
                    return
                conn.sendall(AUTH_RESPONSE)
                while not stop_event.is_set():
                    if conn.recv(len(GET_CMD)) != GET_CMD:
                        break
                    with lock:
                        if state["i"] >= len(responses):
                            break
                        data = responses[state["i"]]
                        state["i"] += 1
                    conn.sendall(data)
            except OSError:
                pass

    def serve() -> None:
        workers: list[threading.Thread] = []
        with srv:
            while not stop_event.is_set():
                try:
                    conn, _ = srv.accept()
                except TimeoutError:
                    continue
                except OSError:
                    break
                t = threading.Thread(target=handle, args=(conn,), daemon=True)
                workers.append(t)
                t.start()
        for t in workers:
            t.join(timeout=1.0)

    thread = threading.Thread(target=serve, daemon=True)
    thread.start()
    return port, stop_event, thread


class ReliableProgramTests(unittest.TestCase):
    def test_parse_valid_packets(self) -> None:
        p1 = make_packet(">Qfh", 1765358400123456, 21.5, 1013)
        res1 = parse_packet(p1, SERVER1)
        self.assertIsNotNone(res1)
        assert res1 is not None
        ts, temp, pressure = res1[1]
        self.assertEqual(ts, 1765358400123456)
        self.assertAlmostEqual(temp, 21.5, places=4)
        self.assertEqual(pressure, 1013)

        p2 = make_packet(">Qiii", 1765358400999999, -100, 0, 981)
        res2 = parse_packet(p2, SERVER2)
        self.assertIsNotNone(res2)
        assert res2 is not None
        self.assertEqual(res2[1], (1765358400999999, -100, 0, 981))

    def test_parse_rejects_bad_packet(self) -> None:
        bad = bytearray(make_packet(">Qiii", 10, 1, 2, 3))
        bad[-1] = (bad[-1] + 1) % 256
        self.assertIsNone(parse_packet(bytes(bad), SERVER2))

        short = make_packet(">Qfh", 10, 20.0, 1000)[:-1]
        self.assertIsNone(parse_packet(short, SERVER1))

    def test_csv_writer_deduplicates(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "temp_pressure.csv"
            writer = CsvWriter(path, ("timestamp_us", "temperature", "pressure"))
            writer.save(b"k1", (100, 21.5, 1000))
            writer.save(b"k1", (100, 21.5, 1000))
            writer.save(b"k2", (101, 22.0, 1001))
            writer.close()

            self.assertEqual(writer.saved, 2)
            with path.open("r", encoding="utf-8", newline="") as f:
                rows = list(csv.reader(f))
            self.assertEqual(rows[0], ["timestamp_us", "temperature", "pressure"])
            self.assertEqual(len(rows), 3)

    def test_collect_with_mock_server(self) -> None:
        good1 = make_packet(">Qfh", 1000, 20.5, 1010)
        dup1 = make_packet(">Qfh", 1000, 20.5, 1010)
        bad = bytearray(make_packet(">Qfh", 1001, 21.0, 1011))
        bad[-1] = (bad[-1] + 1) % 256
        good2 = make_packet(">Qfh", 1002, 22.0, 1012)

        port, srv_stop, srv_thread = start_mock_server([good1, dup1, bytes(bad), good2])
        try:
            cfg = {**SERVER1, "port": port, "hosts": ("127.0.0.1",)}
            with tempfile.TemporaryDirectory() as tmp:
                results = collect(0.4, servers=(cfg,), connections=2, output_dir=Path(tmp))
                self.assertEqual(results["server1"], (4, 3, 2))
                with (Path(tmp) / "temp_pressure.csv").open("r", encoding="utf-8", newline="") as f:
                    rows = list(csv.reader(f))
                self.assertEqual(len(rows), 3)
        finally:
            srv_stop.set()
            srv_thread.join(timeout=1.0)

    def test_filters_anomalies_and_reconnects_on_repeats(self) -> None:
        self.assertTrue(is_reasonable_row(SERVER1, (1, 21.5, 1013)))
        self.assertFalse(is_reasonable_row(SERVER1, (1, 999.99, -500)))
        self.assertTrue(is_reasonable_row(SERVER2, (1, -10, 0, 45)))
        self.assertFalse(is_reasonable_row(SERVER2, (1, 3584, 3328, 3713)))

        dup = make_packet(">Qfh", 1000, 20.5, 1010)
        anomaly = make_packet(">Qfh", 1001, 999.99, -500)
        good2 = make_packet(">Qfh", 1002, 22.0, 1012)
        # 4 одинаковых пакета подряд должны вызвать переподключение,
        # после чего поток получит аномалию (отбросит её) и good2 (сохранит).
        responses = [dup, dup, dup, dup, anomaly, good2]

        port, srv_stop, srv_thread = start_mock_server(responses)
        try:
            cfg = {**SERVER1, "port": port, "hosts": ("127.0.0.1",)}
            with tempfile.TemporaryDirectory() as tmp:
                results = collect(0.5, servers=(cfg,), connections=1, output_dir=Path(tmp))
                self.assertEqual(results["server1"], (6, 6, 2))
                with (Path(tmp) / "temp_pressure.csv").open("r", encoding="utf-8", newline="") as f:
                    rows = list(csv.reader(f))
                self.assertEqual([r[0] for r in rows[1:]], ["1000", "1002"])
        finally:
            srv_stop.set()
            srv_thread.join(timeout=1.0)


if __name__ == "__main__":
    unittest.main()
