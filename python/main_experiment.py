"""Deney planını sabitle ve yalnız doğrulanmış oturumları kabul et."""
import argparse
import hashlib
import json
import random
import time
from pathlib import Path
import serial
from collect_data import ROOT, collect
from validate_data import require, summarize

OUT = ROOT/"data/raw/main01"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def make_plan():
    cfg = read(ROOT/"configs/main.json")
    profiles = read(ROOT/"configs/experiments.json")["scenarios"]
    rng = random.Random(cfg["order_seed"])
    jobs = []
    for split in ("train", "validation", "test", "unseen"):
        for seed in cfg[split]:
            for scenario in cfg["held_profiles" if split == "unseen" else "profiles"]:
                jobs.append(dict(split=split, scenario=scenario, profile=profiles[scenario], seed=seed))
    rng.shuffle(jobs)
    controls = [dict(split="control", seed=k, scenario="S02", profile=profiles["S02"], monitor=m)
                for k, pair in [(6301,[True,False]),(6302,[False,True])] for m in pair]
    return dict(config=cfg, jobs=controls+jobs)


def verify(path, job, cfg):
    m = read(path.with_suffix(".json"))
    device = m["device"]
    monitor = job.get("monitor", True)
    require(device["elf_prefix"] == cfg["elf_prefix"] and device["period_us"] == 50000
            and device["deadline_us"] == 25000 and m["profile"] == job["profile"]
            and m["seed"] == job["seed"] and m["scenario_id"] == job["scenario"]
            and m["shift_ms"] == cfg["shift_ms"] and m["monitor_enabled"] == monitor
            and m["warmup"] == cfg["warmup"] and m["seconds"] == cfg["seconds"], "Plan uyuşmazlığı")
    s = summarize(path)
    require(s["complete"] and s["rows"] == cfg["seconds"]*20 and not s["missing"]
            and m["device_count"] == s["rows"] and s["misses"] == m["misses"]
            and not any(m[k] for k in ["queue_drops","bad_lines","tx_errors","lost_releases"]), "Eksik kayıt")
    if monitor:
        require(s["cpu_windows"]["unique"] == s["rows"] and s["cpu_windows"]["coverage"] == 1,
                "CPU sürekliliği")
    else:
        require(s["invalid_cpu"] == s["rows"], "Kontrol ölçümü")
    return s


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(port_name, out, plan=None):
    if plan is None:
        plan = make_plan()
    out.mkdir(parents=True, exist_ok=True)
    manifest = out/"plan.json"
    if not manifest.exists():
        manifest.write_text(json.dumps(plan, indent=2), encoding="utf-8")
    require(read(manifest) == plan, "Başlatılan plan değişti")
    cfg = plan["config"]
    with serial.Serial(port_name, 115200, timeout=.3, write_timeout=2) as port:
        time.sleep(1.5)
        for i, job in enumerate(plan["jobs"], 1):
            folder = out / f"{i:03d}"
            receipt = folder/"accepted.json"
            if receipt.exists():
                saved = read(receipt)
                path = folder/saved["file"]
                require(digest(path) == saved["sha256"], "Ham veri değişti")
                verify(path, job, cfg)
                continue
            print(f"{i}/{len(plan['jobs'])}", job["split"], job["scenario"], job["seed"])
            for attempt in range(3):
                time.sleep(cfg["cooldown"])
                try:
                    path = collect(port, folder, job["scenario"], job["profile"], cfg["seconds"],
                                   cfg["warmup"], job["seed"], shift_ms=cfg["shift_ms"],
                                   monitor=job.get("monitor", True))
                    verify(path, job, cfg)
                except (RuntimeError, ValueError, TimeoutError) as exc:
                    print("Kalite denetimi", exc)
                    if attempt == 2 or "Watchdog" in str(exc) or "Plan" in str(exc):
                        raise
                    time.sleep(2)
                    continue
                receipt.write_text(json.dumps(dict(file=path.name, sha256=digest(path))), encoding="utf-8")
                break


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", required=True)
    run(parser.parse_args().port, OUT)
