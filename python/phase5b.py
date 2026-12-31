"""Aynı açılışta karşı dengelenmiş sabit, değişken ve izlemesiz pilot oturumları."""
import argparse
import json
from pathlib import Path
import time

import serial

from collect_data import ROOT, collect
from validate_data import require, summarize


def schedule(plan):
    for block, seed in enumerate(plan["seeds"]):
        sessions = []
        for scenario in plan["fixed_on"]:
            sessions.append((scenario, 0, True))
            if scenario in plan["fixed_off"]:
                sessions.append((scenario, 0, False))
        sessions.extend((s, plan["shift_ms"], True) for s in plan["variable_on"])
        if block % 2:
            sessions.reverse()
        for scenario, shift, monitor in sessions:
            yield scenario, seed, shift, monitor, plan["seconds"]
    for scenario in plan["stress"]:
        yield scenario, plan["seeds"][0], plan["shift_ms"], True, 12


def run(port, output, plan, profiles, start=1):
    jobs = list(schedule(plan))
    require(1 <= start <= len(jobs), "Başlangıç sırası")
    output.mkdir(parents=True, exist_ok=False)
    print(f"{len(jobs)} oturum, {output}")
    calibration = None
    for i, (scenario, seed, shift, monitor, seconds) in enumerate(jobs):
        if i+1 < start:
            continue
        if i:
            time.sleep(plan["cooldown"])
        print(f"{i+1}/{len(jobs)} {scenario} seed={seed} sınır=±{shift} ms izleme={int(monitor)}")
        path = collect(port, output, scenario, profiles[scenario], seconds,
                       plan["warmup"], seed, shift_ms=shift, monitor=monitor)
        meta = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
        device = meta["device"]
        identity = (device["elf_prefix"], device["iterations"], device["calibration_us"])
        require(meta["protocol"] == 2 and device["firmware"] == "0.2.0", "Firmware sürümü")
        require(calibration is None or calibration == identity, "Derleme veya kalibrasyon değişti")
        calibration = identity
        result = summarize(path)
        require(result["complete"], "Eksik oturum")
        if monitor:
            windows = result["cpu_windows"]
            require(windows["unique"] == result["rows"] and windows["coverage"] == 1,
                    f"CPU pencereleri incelenmeli {path}")
        else:
            require(result["invalid_cpu"] == result["rows"], "İzlemesiz kontrol hatası")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", required=True)
    parser.add_argument("--start", type=int, default=1)
    parser.add_argument("--out", type=Path, required=True, help="Yeni dizin")
    args = parser.parse_args()
    plan = json.loads((ROOT/"configs/phase5b.json").read_text(encoding="utf-8"))
    cfg = json.loads((ROOT/"configs/experiments.json").read_text(encoding="utf-8"))
    with serial.Serial(args.port, 115200, timeout=.3, write_timeout=2) as port:
        time.sleep(1.5)
        run(port, args.out, plan, cfg["scenarios"], args.start)
