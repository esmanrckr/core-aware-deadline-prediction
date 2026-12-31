"""Yalnız tamamlanmış geçmiş çevrimlerin özellikleri."""
TIMING = ["response_time_us", "start_delay_us", "jitter_us", "deadline_margin_us"]
TOTAL = TIMING + ["total_cpu_usage_percent"]
CORE = TIMING + ["cpu0_usage_percent", "cpu1_usage_percent"]
FEATURES = TOTAL + CORE[-2:]
INPUTS = {"threshold": TIMING, "forest": CORE, "timing": TIMING, "total": TOTAL, "core": CORE}
LSTMS = ("timing", "total", "core")


def select(x, model):
    return x[:, :, [FEATURES.index(name) for name in INPUTS[model]]]
