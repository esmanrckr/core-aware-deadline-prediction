"""Tüm sanal seri verileri geçici bir klasörle sınırlıdır."""
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"python"))
from collect_data import collect, command
from pilot_summary import export
from validate_data import HEADER, check_order, opportunities, parse_row, summarize, window_diagnostics


def row(sid="a"*32, i=0, miss=0, cpu_end=None):
    release = 2_000_000 + i*50000
    end = cpu_end or release
    data = [sid, "S00", i, "target", 0, release, release+1, release+5001, 25000,
            release+25000, 5001, 1, 5000, 0, 19999, 10, 2, 6, 8, release-50000,
            end, release+5010, miss, 0, 50000, 0, 0, 0, release-49999, release+1,
            1, 12, 0, 0]
    body = ",".join(map(str, data))
    return f"{body},{zlib.crc32(body.encode()):08x}"


class FakeSerial:
    port = "TEST"
    baudrate = 115200

    def __init__(self, fault=None):
        self.fault = fault
        self.stopped = False

    def reset_input_buffer(self):
        self.lines = []

    def write(self, value):
        if value == b"PING\n":
            self.lines.append("#READY,1")
        elif value == b"STOP\n":
            self.stopped = True
        else:
            sid = value.decode().split()[1]
            crc = zlib.crc32(value.strip())
            self.lines = [f"#BEGIN,{sid},S00,50000,25000,1,5000,1000000,test,idf,40000,50,1,{crc:08x},00000000", HEADER]
            self.lines += [row(sid, i) for i in range(20)]
            self.lines.append(f"#END,{sid},20,0,0,0")
            if self.fault == "bad":
                self.lines[8] = "corrupt"
            if self.fault == "disconnect":
                self.lines = self.lines[:5]
            if self.fault == "tail":
                self.lines.pop(-2)
            if self.fault == "wdt":
                self.lines[3] = "Task watchdog got triggered"
            if self.fault == "counter":
                self.lines[-1] = f"#END,{sid},20,0,1,0"

    def read_until(self, size):
        if not self.lines:
            raise OSError("disconnect")
        return (self.lines.pop(0)+"\n").encode()


class TestCollection(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def capture(self, port):
        return collect(port, self.folder, "S00", [0, 0, "constant", "constant"], 1, 1, 602)

    def test_schema_matches_firmware(self):
        code = (ROOT/"firmware/main/logger.c").read_text(encoding="utf-8")
        header = code.split("char header[] =")[1].split(";")[0]
        self.assertEqual("".join(re.findall(r'"([^"]+)"', header)).removesuffix("\\n"), HEADER)

    def test_crc_and_missing(self):
        for text in (row()+"0", row().replace("target", "targat"), "1,2,3"):
            with self.assertRaises(ValueError):
                parse_row(text)

    def test_label_and_future_cpu(self):
        with self.assertRaisesRegex(ValueError, "deadline_miss"):
            parse_row(row(miss=1))
        with self.assertRaisesRegex(ValueError, "CPU"):
            parse_row(row(cpu_end=3000000))

    def test_order_and_gap(self):
        first = parse_row(row())
        self.assertEqual(check_order(parse_row(row(i=3)), first), 2)
        with self.assertRaises(ValueError):
            check_order(first, first)
        with self.assertRaises(ValueError):
            check_order(parse_row(row("b"*32, 1)), first)

    def test_full_session(self):
        summary = summarize(self.capture(FakeSerial()))
        self.assertTrue(summary["complete"])
        self.assertEqual(summary["rows"], 20)
        self.assertEqual(summary["mean_total"], 6)

    def test_fragmented_serial(self):
        class SplitPort(FakeSerial):
            pending = b""

            def read_until(self, size):
                if self.pending:
                    data, self.pending = self.pending, b""
                    return data
                data = super().read_until(size)
                if len(data) > 10:
                    self.pending = data[1:]
                    return data[:1]
                return data
        self.assertTrue(summarize(self.capture(SplitPort()))["complete"])

    def test_v2_end(self):
        from collect_data import parse_end
        m = dict(protocol=2, session_id="test", records=160, expected=160, bad_lines=0)
        payload = b"#END,test,160,0,0,0,100,200,30,110,210,20"
        line = payload + f",{zlib.crc32(payload):08x}\n".encode()
        parse_end(line, m)
        self.assertTrue(m["complete"])
        self.assertEqual(m["cpu_interval"][1]["idle_us"], 20)
        with self.assertRaises(ValueError):
            parse_end(line.replace(b",30,", b",31,"), m)

    def test_opportunity_uses_history_only(self):
        rows = [parse_row(row(i=i)) for i in range(31)]
        rows[-1]["cpu_valid"] = 0
        self.assertEqual(opportunities(rows), dict(eligible=1, late=0, before_release=1,
                                                   before_deadline=1, min_deadline_lead_us=69990))
        rows[-1]["start_time_us"] = rows[-1]["absolute_deadline_us"] + 50
        rows[-2]["feature_available_time_us"] = rows[-1]["absolute_deadline_us"] + 10
        self.assertEqual(opportunities(rows)["before_deadline"], 0)
        rows[-2]["feature_available_time_us"] = rows[-1]["start_time_us"]
        self.assertEqual(opportunities(rows)["late"], 1)
        rows[10]["cpu_valid"] = 0
        self.assertEqual(opportunities(rows)["late"], 0)
        self.assertEqual(opportunities(rows[:30])["eligible"], 0)

    def test_shared_and_skipped_cpu_windows(self):
        first = parse_row(row())
        third = parse_row(row(i=2))
        stats = window_diagnostics([first, first.copy(), third])
        self.assertEqual(stats, dict(unique=2, repeated=1, coverage=0.66667))
        with self.assertRaises(ValueError):
            window_diagnostics([first, dict(first, cpu0_usage_percent=0)])
        self.assertIsNone(window_diagnostics([dict(first, cpu_valid=0)])["coverage"])

    def test_pilot_export(self):
        path = self.capture(FakeSerial())
        dest = self.folder/"report.csv"
        self.assertTrue(export([path], dest))
        self.assertIn("before_deadline", dest.read_text(encoding="utf-8-sig"))
        with self.assertRaises(FileExistsError):
            export([path], dest)
        with self.assertRaises(ValueError):
            export([path, path], self.folder/"duplicate.csv")

    def test_faults(self):
        for fault in ("bad", "tail", "wdt", "counter", "disconnect"):
            with self.subTest(fault=fault):
                prev = set(self.folder.glob("*.json"))
                port = FakeSerial(fault)
                with self.assertRaises((RuntimeError, OSError)):
                    self.capture(port)
                path, = set(self.folder.glob("*.json")) - prev
                meta = json.loads(path.read_text(encoding="utf-8"))
                self.assertFalse(meta["complete"])
                if fault in ("bad", "tail"):
                    self.assertEqual(meta["missing"], 1)
                if fault == "bad":
                    self.assertIn("corrupt", path.with_suffix(".log").read_text(encoding="utf-8"))
                if fault == "disconnect":
                    self.assertTrue(port.stopped)
                    self.assertEqual(meta["records"], 3)

    def test_scenarios(self):
        cfg = json.loads((ROOT/"configs/experiments.json").read_text(encoding="utf-8"))
        for n in range(13):
            key = f"S{n:02d}"
            msg = command(dict(session_id="f"*32, scenario_id=key, seconds=30, warmup=3,
                               profile=cfg["scenarios"][key], seed=602))
            self.assertLess(len(msg), 128)
            self.assertEqual(len(msg.split()), 10)
