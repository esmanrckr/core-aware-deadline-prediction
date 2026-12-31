"""ESP32-S3 pilot oturumlarını CSV, metadata ve hata günlüğüyle kaydet."""
import argparse
from contextlib import suppress
from datetime import datetime, timezone
import json
from pathlib import Path
import time
import uuid
import zlib

import serial
from serial.tools import list_ports

from validate_data import HEADER, check_order, parse_row, require

ROOT = Path(__file__).resolve().parents[1]
MODES = ("constant", "ramp", "step", "burst", "random", "periodic")
BEGIN = ("session_id", "scenario_id", "period_us", "deadline_us", "iterations",
         "calibration_us", "epoch_us", "firmware", "idf", "frame_us", "monitor_ms", "monitor_enabled",
         "command_crc", "elf_prefix")


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def handshake(port):
    port.reset_input_buffer()
    for _ in range(12):
        port.write(b"PING\n")
        limit = time.monotonic() + 0.5
        while time.monotonic() < limit:
            reply = port.read_until(size=1024).strip()
            if reply in (b"#READY,1", b"#READY,2"):
                return int(reply[-1:])
            if reply == b"#BUSY":
                raise RuntimeError("Kartta etkin bir oturum var.")
    raise TimeoutError("Kart yanıt vermedi. Firmware, port ve seri konsol türünü kontrol edin.")


def command(meta):
    a, b, first, second = meta["profile"]
    require(all(type(x) is int and 0 <= x <= 90 for x in (a, b)), "Yük aralığı 0–90")
    require(1 <= meta["seconds"] <= 3600 and 1 <= meta["warmup"] <= 120, "Süre aralığı")
    require(0 <= meta["seed"] < 2**32, "Seed aralığı")
    scenario = meta["scenario_id"]
    require(scenario in [f"S{i:02d}" for i in range(13)], "Senaryo")
    shift = meta.get("shift_ms", 0)
    monitor = meta.get("monitor_enabled", 1)
    require(type(shift) is int and 0 <= shift <= 9 and monitor in (0, 1), "Zamanlama ayarı")
    v2 = meta.get("protocol", 1) == 2
    require(v2 or (shift == 0 and monitor == 1), "Bu deney firmware 0.2.0 gerektirir")
    suffix = f" {shift} {int(monitor)}" if v2 else ""
    return (f"START {meta['session_id']} {scenario[1:]} {meta['seconds']} {meta['warmup']} "
            f"{a} {b} {MODES.index(first)} {MODES.index(second)} {meta['seed']}{suffix}\n").encode("ascii")


def parse_end(raw, meta):
    parts = raw.decode("ascii").strip().split(",")
    v2 = meta.get("protocol") == 2
    require(len(parts) == (13 if v2 else 6) and parts[1] == meta["session_id"], "Oturum sonu")
    if v2:
        payload = ",".join(parts[:-1]).encode("ascii")
        require(parts[-1] == f"{zlib.crc32(payload):08x}", "Bitiş CRC32")
        meta["cpu_interval"] = [
            dict(zip(("start_us", "end_us", "idle_us"), map(int, parts[i:i+3])))
            for i in (6, 9)]
    total, lost, drops, tx = map(int, parts[2:6])
    meta.update(device_count=total, lost_releases=lost, queue_drops=drops, tx_errors=tx)
    meta["complete"] = (total == meta["expected"] == meta["records"]
                        and lost == drops == tx == meta["bad_lines"] == 0)


def read_session(port, meta, csv, errors):
    prev = None
    header = False
    limit = time.monotonic() + meta["seconds"] + meta["warmup"] + 12
    idle = time.monotonic() + 5
    pending = b""
    while time.monotonic() < min(limit, idle):
        raw = pending + port.read_until(size=1024-len(pending))
        if not raw.endswith(b"\n") and len(raw) < 1024:
            pending = raw
            continue
        pending = b""
        if b"watchdog" in raw.lower() or b"guru meditation" in raw.lower():
            errors.write(f"{timestamp()} {raw!r}\n")
            raise RuntimeError("Watchdog veya işlemci hatası")
        if raw.startswith((b"#ERROR", b"#BUSY")):
            raise RuntimeError(repr(raw))
        if raw.startswith(b"#BEGIN,"):
            parts = raw.decode("ascii").strip().split(",")[1:]
            keys = BEGIN + (("shift_ms", "sample_lead_us") if meta["protocol"] == 2 else ())
            require(len(parts) == len(keys) and "device" not in meta, "Oturum başlangıcı")
            device = dict(zip(keys, parts))
            for key in keys:
                if key not in ("session_id", "scenario_id", "firmware", "idf", "command_crc", "elf_prefix"):
                    device[key] = int(device[key])
            require(device["command_crc"] == f"{zlib.crc32(command(meta).strip()):08x}", "Komut CRC32")
            require(all(device[k] == meta[k] for k in BEGIN[:2]), "Oturum kimliği yanıtı")
            require(device.get("shift_ms", 0) == meta["shift_ms"] and
                    device["monitor_enabled"] == meta["monitor_enabled"], "Yük veya izleme ayarı")
            require(0 < device["deadline_us"] <= device["period_us"], "Kart zaman ayarları")
            meta["device"] = device
            meta["expected"] = meta["seconds"] * 1_000_000 // device["period_us"]
            idle = time.monotonic() + meta["warmup"] + 5
            continue
        if raw.startswith(b"#END,"):
            require(header, "Başlık alınmadı")
            parse_end(raw, meta)
            return
        try:
            require(raw.endswith(b"\n"), "Kesik satır")
            line = raw.decode("ascii").rstrip("\r\n")
            if line == HEADER:
                require("device" in meta and not header, "Başlık sırası")
                header = True
                continue
            require(header, "Başlık alınmadı")
            row = parse_row(line)
            device = meta["device"]
            require(all(row[k] == device[k] for k in BEGIN[:4]), "Oturum parametreleri")
            release = device["epoch_us"] + meta["warmup"]*1_000_000 + row["sample_id"]*row["period_us"]
            require(row["release_time_us"] == release and row["sample_id"] < meta["expected"], "Release")
            check_order(row, prev)
        except ValueError as exc:
            errors.write(f"{timestamp()} {exc} {raw!r}\n")
            meta["bad_lines"] += 1
            continue
        csv.write(line + "\n")
        prev = row
        idle = time.monotonic() + 5
        meta["records"] += 1
        meta["misses"] += row["deadline_miss"]
        meta["invalid_cpu"] += 1 - row["cpu_valid"]
        if meta["records"] % 100 == 0:
            print(f"{meta['scenario_id']}  kayıt {meta['records']}  ihlal {meta['misses']}")
    if pending:
        errors.write(f"{timestamp()} Kesik satır {pending!r}\n")
        meta["bad_lines"] += 1
    raise TimeoutError("Veri akışı kesildi veya bitiş mesajı alınamadı.")


def collect(port, folder, scenario, profile, seconds, warmup, seed, *, shift_ms=0, monitor=True):
    session = uuid.uuid4().hex
    meta = dict(session_id=session, scenario_id=scenario, profile=profile, seconds=seconds,
                warmup=warmup, seed=seed, started_utc=timestamp(), port=port.port, baud=port.baudrate,
                records=0, misses=0, invalid_cpu=0, bad_lines=0, complete=False,
                shift_ms=shift_ms, monitor_enabled=int(monitor), protocol=handshake(port))
    start = command(meta)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{scenario}_{session}"
    with path.with_suffix(".csv").open("x", encoding="ascii", newline="", buffering=1) as csv, \
         path.with_suffix(".log").open("x", encoding="utf-8", buffering=1) as errors:
        csv.write(HEADER + "\n")
        try:
            port.write(start)
            read_session(port, meta, csv, errors)
        except (Exception, KeyboardInterrupt) as exc:
            meta["error"] = repr(exc)
            errors.write(f"{timestamp()} {exc!r}\n")
            with suppress(OSError, serial.SerialException):
                port.write(b"STOP\n")
            raise
        finally:
            meta["ended_utc"] = timestamp()
            meta["missing"] = meta["expected"] - meta["records"] if "expected" in meta else None
            path.with_suffix(".json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
            print(f"{path.name}  kayıt {meta['records']}  ihlal {meta['misses']}  "
                  f"kayıp {meta['missing']}  bozuk {meta['bad_lines']}  geçersiz CPU {meta['invalid_cpu']}")
    if not meta["complete"]:
        raise RuntimeError("Eksik oturum. JSON ve log dosyalarını inceleyin.")
    if meta["invalid_cpu"] and meta["device"]["monitor_enabled"]:
        print("Uyarı: Geçersiz CPU pencerelerini inceleyin.")
    return path.with_suffix(".csv")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--port")
    parser.add_argument("--baud", type=int, default=115200)
    parser.add_argument("--config", type=Path, default=ROOT/"configs/experiments.json")
    parser.add_argument("--out", type=Path, default=ROOT/"data/raw")
    parser.add_argument("--seconds", type=int)
    parser.add_argument("--shift-ms", type=int, choices=range(10), default=0)
    parser.add_argument("--monitor-off", action="store_true", help="Yalnız zamanlama kontrolü")
    parser.add_argument("--repeat", type=int, default=1)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--scenario", default="S00")
    group.add_argument("--pilot", action="store_true")
    args = parser.parse_args()
    if args.list:
        for item in list_ports.comports():
            print(item.device, item.description, item.hwid)
        return
    if not args.port or args.repeat < 1:
        parser.error("--port ve pozitif tekrar sayısı gerekli.")
    cfg = json.loads(args.config.read_text(encoding="utf-8-sig"))
    scenarios = cfg["pilot"] if args.pilot else [args.scenario]
    seconds = cfg["seconds"] if args.seconds is None else args.seconds
    with serial.Serial(args.port, args.baud, timeout=.3, write_timeout=2) as port:
        time.sleep(1.5)
        for repeat in range(args.repeat):
            for index, scenario in enumerate(scenarios):
                if repeat or index:
                    time.sleep(cfg["cooldown"])
                collect(port, args.out, scenario, cfg["scenarios"][scenario],
                        seconds, cfg["warmup"], cfg["seed"] + repeat,
                        shift_ms=args.shift_ms, monitor=not args.monitor_off)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        raise SystemExit("Toplama durduruldu.")
    except (OSError, ValueError, RuntimeError, KeyError, serial.SerialException) as exc:
        raise SystemExit(f"Toplama hatası: {exc}")
