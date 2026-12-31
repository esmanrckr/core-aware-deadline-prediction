"""Pilot oturumlarını ayrı tutarak ölçüm ve kapsama denetimlerini CSV'ye aktar."""
import argparse
import csv
import json
from pathlib import Path

from validate_data import require, summarize


def session_metrics(path):
    result = summarize(path)
    meta = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
    require(result["misses"] == meta["misses"], f"{path} ihlal sayısı uyuşmuyor")
    require(result["invalid_cpu"] == meta["invalid_cpu"], f"{path} CPU sayacı uyuşmuyor")
    windows = result.pop("windows_30")
    cpu = result.pop("cpu_windows")
    return dict(started_utc=meta["started_utc"], **result,
                **{f"cpu_{key}": value for key, value in cpu.items()},
                **windows,
                **{key: meta.get(key) for key in
                   ("bad_lines", "lost_releases", "queue_drops", "tx_errors")},
                elf_prefix=meta["device"]["elf_prefix"])


def export(paths, output):
    metrics = sorted((session_metrics(path) for path in paths), key=lambda m: m["started_utc"])
    require(metrics, "Oturum bulunamadı")
    require(len({m["session"] for m in metrics}) == len(metrics), "Tekrarlı oturum")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8-sig", newline="") as dest:
        writer = csv.DictWriter(dest, fieldnames=metrics[0].keys())
        writer.writeheader()
        writer.writerows(metrics)
    print(f"{len(metrics)} oturum, {sum(m['rows'] for m in metrics)} satır, "
          f"{sum(m['misses'] for m in metrics)} ihlal")
    return all(m["complete"] and (not m["monitor_enabled"] or not m["invalid_cpu"]) for m in metrics)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", type=Path, nargs="+", help="CSV veya doğrudan CSV içeren klasör")
    parser.add_argument("--output", type=Path, required=True, help="Yeni CSV dosyası")
    args = parser.parse_args()
    files = [p for item in args.files for p in (item.glob("*.csv") if item.is_dir() else [item])]
    raise SystemExit(int(not export(files, args.output)))
