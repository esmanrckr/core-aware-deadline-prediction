"""Planla eşleşen oturumları doğrula, özetle ve karşılaştır."""
import argparse
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from phase5b import schedule, ROOT
from pilot_summary import export
from validate_data import require


def verified_paths(folders):
    jobs = list(schedule(json.loads((ROOT/"configs/phase5b.json").read_text())))
    found = {}
    for folder in folders:
        for path in folder.glob("*.csv"):
            meta = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
            if not meta["complete"]:
                print("Eksik oturum dışarıda", path.stem)
                continue
            key = tuple(meta[k] for k in ("scenario_id","seed","shift_ms","monitor_enabled","seconds"))
            require(key in jobs and key not in found, f"Beklenmeyen veya çift kayıt {path}")
            found[key] = path
    require(len(found) == len(jobs), f"Eksik plan {set(jobs)-set(found)}")
    return [found[job] for job in jobs]


def plot(df, dest):
    subset = df[df.monitor_enabled.eq(1) & df.scenario.isin(["S02","S03","S04"])].copy()
    subset["Yük zamanlaması"] = subset.shift_ms.map({0:"Sabit", 9:"Değişken"})
    subset["İhlal oranı (%)"] = 100*subset.miss_rate
    subset["4 çevrim önceki etiketle eşleşme (%)"] = 100*subset.lag4_matches/subset.lag4_pairs
    sns.set_theme(style="whitegrid", font_scale=0.95)
    fig, axes = plt.subplots(1, 2, figsize=(11,4.8))
    for ax, column in zip(axes, subset.columns[-2:]):
        sns.barplot(data=subset, x="scenario", y=column, hue="Yük zamanlaması",
                    hue_order=["Sabit","Değişken"], order=["S02","S03","S04"],
                    palette=["#206583","#d8752e"], errorbar=None, ax=ax)
        ax.set(xlabel="", ylim=(0,115), yticks=range(0,101,20))
        for bars in ax.containers:
            ax.bar_label(bars, fmt="%.1f", padding=3, fontsize=9)
        ax.get_legend().remove()
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=2, frameon=False)
    fig.suptitle("ESP32-S3   /   Yük zamanlamasının etkisi", weight="bold")
    fig.tight_layout(rect=(0,0.08,1,0.98))
    for ext in ("png","svg"):
        fig.savefig(dest.with_suffix("."+ext), dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", type=Path, nargs="+")
    parser.add_argument("--name", default="phase5b")
    args = parser.parse_args()
    csv = ROOT/"results/metrics"/(args.name+".csv")
    require(export(verified_paths(args.folders), csv), "Veri denetimi başarısız")
    frame = pd.read_csv(csv)
    plot(frame, ROOT/"results/figures"/args.name)
    print(frame.groupby(["scenario","shift_ms","monitor_enabled"])[
        ["rows","misses","lag4_matches","lag4_pairs","cpu_repeated"]].sum().to_string())
