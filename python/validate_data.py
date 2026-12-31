"""Kayıtları değiştirmeden doğrula ve pilot oturumlarını özetle."""
import argparse
import json
import re
import statistics
import zlib
from pathlib import Path

HEADER = (
    "session_id,scenario_id,sample_id,task_id,"
    "core_id,release_time_us,start_time_us,finish_time_us,"
    "deadline_us,absolute_deadline_us,response_time_us,start_delay_us,"
    "execution_elapsed_us,jitter_us,deadline_margin_us,cpu0_usage_percent,"
    "cpu1_usage_percent,total_cpu_usage_percent,core_load_difference_percent,cpu_measurement_start_us,"
    "cpu_measurement_end_us,feature_available_time_us,deadline_miss,overrun,"
    "period_us,backlog,lost_releases,queue_drops,"
    "cpu1_measurement_start_us,cpu1_measurement_end_us,cpu_valid,monitor_elapsed_us,"
    "load0_command_percent,load1_command_percent,crc32"
)
FIELDS = HEADER.split(",")
TEXT = {"session_id", "scenario_id", "task_id", "crc32"}
CPU = FIELDS[15:19]


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def parse_row(line):
    parts = line.rstrip("\r\n").split(",")
    require(len(parts) == len(FIELDS), "Alan sayısı")
    payload = ",".join(parts[:-1]).encode("ascii")
    require(parts[-1] == f"{zlib.crc32(payload):08x}", "CRC32")
    r = {}
    for key, value in zip(FIELDS, parts):
        if key in CPU:
            r[key] = float(value)
        elif key in TEXT:
            r[key] = value
        else:
            r[key] = int(value)
    require(re.fullmatch("[a-f0-9]{32}", r["session_id"]), "Oturum kimliği")
    require(re.fullmatch(r"S(0[0-9]|1[0-2])", r["scenario_id"]), "Senaryo")
    require(r["task_id"] == "target" and r["core_id"] == 0, "Görev/çekirdek")
    release, start, finish = (r[k] for k in FIELDS[5:8])
    period, deadline = r["period_us"], r["deadline_us"]
    require(0 < release <= start <= finish <= r["feature_available_time_us"], "Zaman sırası")
    require(0 < deadline <= period, "Periyot")
    absolute = release + deadline
    expected = dict(absolute_deadline_us=absolute, response_time_us=finish-release,
                    start_delay_us=start-release, execution_elapsed_us=finish-start,
                    deadline_margin_us=absolute-finish, deadline_miss=int(finish > absolute),
                    overrun=int(finish > release+period), backlog=(start-release)//period)
    for field, value in expected.items():
        require(r[field] == value, field)
    for field in ("sample_id", "lost_releases", "queue_drops", "monitor_elapsed_us"):
        require(r[field] >= 0, field)
    require(r["lost_releases"] + r["queue_drops"] <= r["sample_id"], "Kayıp sayacı")
    for core in (0, 1):
        require(0 <= r[f"load{core}_command_percent"] <= 90, "Yük komutu")
    require(r["cpu_valid"] in (0, 1), "CPU geçerliği")
    c0, c1, total, diff = (r[k] for k in CPU)
    if r["cpu_valid"]:
        for prefix in ("cpu", "cpu1"):
            begin, end = (r[f"{prefix}_measurement_{key}_us"] for key in ("start", "end"))
            require(0 < begin < end <= r["feature_available_time_us"], "CPU penceresi")
        require(0 <= c0 <= 100 and 0 <= c1 <= 100, "CPU aralığı")
        require(abs(total-(c0+c1)/2) < 0.0001 and abs(diff-abs(c0-c1)) < 0.0001, "CPU hesabı")
    else:
        require(all(r[k] == -1 for k in CPU), "Geçersiz CPU işareti")
    return r


def check_order(row, prev=None):
    i = row["sample_id"]
    if prev is None:
        if i == 0:
            require(row["jitter_us"] == 0, "İlk jitter")
        return i
    for field in ("session_id", "scenario_id", "period_us", "deadline_us"):
        require(row[field] == prev[field], field)
    step = i - prev["sample_id"]
    require(step > 0, "Tekrar veya sıra hatası")
    require(row["release_time_us"] - prev["release_time_us"] == step*row["period_us"], "Release kayması")
    require(row["start_time_us"] >= prev["feature_available_time_us"], "Çakışan çevrim")
    changes = [row[k] - prev[k] for k in ("lost_releases", "queue_drops")]
    require(min(changes) >= 0 and sum(changes) < step, "Sayaç tutarsızlığı")
    if step == 1:
        require(row["jitter_us"] == row["start_time_us"] - prev["start_time_us"] - row["period_us"],
                "Jitter")
    return step - 1


def opportunities(rows, length=30):
    """Kesintisiz geçmişten sonraki çevrim için karttaki zaman fırsatını say."""
    eligible = late = before_release = 0
    deadline_leads = []
    for i in range(length, len(rows)):
        history, target = rows[i-length:i], rows[i]
        if target["sample_id"] - history[0]["sample_id"] != length:
            continue
        if not all(r["cpu_valid"] for r in history):
            continue
        available = max(r["feature_available_time_us"] for r in history)
        if available >= target["start_time_us"]:
            late += 1
            continue
        eligible += 1
        before_release += available < target["release_time_us"]
        deadline_leads.append(target["absolute_deadline_us"] - available)
    return dict(eligible=eligible, late=late, before_release=before_release,
                before_deadline=sum(t > 0 for t in deadline_leads),
                min_deadline_lead_us=min(deadline_leads, default=None))


def window_diagnostics(rows):
    """Aynı CPU penceresinin art arda kullanıldığı ve atlandığı durumları say."""
    valid = [r for r in rows if r["cpu_valid"]]
    keys = ("cpu_measurement_start_us", "cpu_measurement_end_us",
            "cpu1_measurement_start_us", "cpu1_measurement_end_us")
    windows = {}
    for r in valid:
        key = tuple(r[k] for k in keys)
        pair = tuple(r[k] for k in CPU[:2])
        require(windows.setdefault(key, pair) == pair, "Aynı pencerede farklı CPU yükü")
    if not windows:
        return {"unique": 0, "repeated": 0, "coverage": None}
    coverage = []
    for i in (0, 2):
        intervals = [(k[i], k[i+1]) for k in windows]
        require(all(a[1] <= b[0] for a, b in zip(intervals, intervals[1:])),
                "CPU pencere sırası")
        duration = sum(end-start for start, end in intervals)
        coverage.append(duration/(intervals[-1][1]-intervals[0][0]))
    return dict(unique=len(windows), repeated=len(valid)-len(windows),
                coverage=round(min(coverage), 5))


def validate_intervals(meta, rows):
    """Son sayaç farkları yalnız oturum denetimi içindir, model girdisi olmaz."""
    if meta.get("protocol") != 2:
        return None, None
    device = meta["device"]
    enabled = device["monitor_enabled"]
    require(enabled == meta["monitor_enabled"] and device["shift_ms"] == meta["shift_ms"],
            "Komut ve cihaz ayarları uyuşmuyor")
    if not enabled:
        require(all(not r["cpu_valid"] and r["monitor_elapsed_us"] == 0 for r in rows),
                "Kapalı izleme oturumunda CPU ölçümü")
        require(not any(v for item in meta.get("cpu_interval", []) for v in item.values()),
                "Kapalı izleme sayaçları")
        return None, None
    lead = device["sample_lead_us"]
    require(0 < lead < device["period_us"], "Örnekleme konumu")
    for i, row in enumerate(rows):
        if not row["cpu_valid"]:
            continue
        release = row["release_time_us"]
        for core in ("cpu", "cpu1"):
            begin = row[f"{core}_measurement_start_us"]
            end = row[f"{core}_measurement_end_us"]
            require(release-lead <= end <= release and
                    release-lead-device["period_us"] <= begin <= release-device["period_us"],
                    "Yanlış çevrime bağlanmış CPU penceresi")
            if i and rows[i-1]["cpu_valid"] and rows[i-1]["sample_id"]+1 == row["sample_id"]:
                require(begin == rows[i-1][f"{core}_measurement_end_us"], "CPU pencere boşluğu")
    if not meta["complete"]:
        return None, None
    intervals = meta["cpu_interval"]
    require(len(intervals) == 2, "Oturum CPU sayaçları")
    first = device["epoch_us"] + meta["warmup"]*1_000_000
    last = first + meta["expected"]*device["period_us"]
    usage = []
    for c, item in zip(("cpu", "cpu1"), intervals):
        begin, end, idle = item["start_us"], item["end_us"], item["idle_us"]
        require(first-lead <= begin <= first and last-lead <= end <= last,
                "Oturum CPU zaman sınırı")
        require(0 <= idle <= end-begin, "Oturum idle farkı")
        if rows[0]["cpu_valid"]:
            require(begin == rows[0][f"{c}_measurement_end_us"], "Oturum başlangıç sayacı")
        usage.append(100*(1-idle/(end-begin)))
    return tuple(usage)


def lag_four(rows):
    # Hedef etiketine karşı yalnızca dört çevrim önceki gözlemi kullan.
    pairs = [(a["deadline_miss"], b["deadline_miss"]) for a, b in zip(rows, rows[4:])
             if b["sample_id"] - a["sample_id"] == 4]
    return dict(lag4_pairs=len(pairs), lag4_matches=sum(a == b for a, b in pairs),
                lag4_tp=sum(a == b == 1 for a, b in pairs),
                lag4_fp=sum(a == 1 and b == 0 for a, b in pairs),
                lag4_fn=sum(a == 0 and b == 1 for a, b in pairs))


def summarize(path):
    meta = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
    rows = []
    missing = 0
    with path.open(encoding="ascii") as source:
        require(source.readline().strip() == HEADER, "Şema hatası")
        for line in source:
            row = parse_row(line)
            require(row["session_id"] == meta["session_id"] and row["scenario_id"] == meta["scenario_id"],
                    "Metadata uyuşmazlığı")
            device = meta["device"]
            require(row["period_us"] == device["period_us"] and row["deadline_us"] == device["deadline_us"],
                    "Cihaz zaman ayarları")
            expected_release = device["epoch_us"] + meta["warmup"]*1_000_000 + row["sample_id"]*row["period_us"]
            require(row["release_time_us"] == expected_release, "Planlanan zaman")
            missing += check_order(row, rows[-1] if rows else None)
            rows.append(row)
    require(rows, "Boş oturum")
    c0, c1 = validate_intervals(meta, rows)
    missing += max(0, meta["expected"] - 1 - rows[-1]["sample_id"])
    valid = [r for r in rows if r["cpu_valid"]]
    def mean(field):
        return round(statistics.mean(r[field] for r in valid), 3) if valid else None
    return dict(session=meta["session_id"], scenario=meta["scenario_id"], rows=len(rows),
                seed=meta.get("seed"), shift_ms=meta.get("shift_ms", 0),
                monitor_enabled=meta["device"].get("monitor_enabled", 1),
                interval_cpu0=c0, interval_cpu1=c1,
                interval_total=(c0+c1)/2 if c0 is not None else None,
                **lag_four(rows),
                windows_30=opportunities(rows),
                cpu_windows=window_diagnostics(rows),
                missing=missing, invalid_cpu=len(rows)-len(valid),
                misses=sum(r["deadline_miss"] for r in rows),
                miss_rate=statistics.mean(r["deadline_miss"] for r in rows),
                near_deadline_50us=sum(abs(r["deadline_margin_us"]) <= 50 for r in rows),
                p95_response_us=round(statistics.quantiles(
                    [r["response_time_us"] for r in rows], n=100, method="inclusive")[94], 2)
                    if len(rows) > 1 else None,
                overruns=sum(r["overrun"] for r in rows),
                mean_execution_us=round(statistics.mean(r["execution_elapsed_us"] for r in rows), 2),
                mean_response_us=round(statistics.mean(r["response_time_us"] for r in rows), 2),
                mean_monitor_us=mean("monitor_elapsed_us"),
                mean_cpu0=mean(CPU[0]), mean_cpu1=mean(CPU[1]), mean_total=mean(CPU[2]),
                complete=meta["complete"] and not missing and len(rows) == meta["expected"] == meta["records"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, nargs="?", default=Path(__file__).resolve().parents[1]/"data/raw")
    path = parser.parse_args().path
    paths = sorted(path.glob("*.csv")) if path.is_dir() else [path]
    if not paths:
        parser.error("Oturum bulunamadı.")
    failed = False
    for file in paths:
        try:
            result = summarize(file)
            print(json.dumps(result, ensure_ascii=False))
            failed |= not result["complete"] or bool(result["monitor_enabled"] and result["invalid_cpu"])
        except (OSError, ValueError, KeyError) as exc:
            print(file, exc)
            failed = True
    raise SystemExit(int(failed))
