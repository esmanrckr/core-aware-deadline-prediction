"""Yalnız dondurulmuş ana plandaki ve doğrulanmış oturumları işle."""
import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler

from features import FEATURES
from main_experiment import OUT, digest, read, verify
from validate_data import require

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT/"data/processed/main01"


def sessions(root):
    plan = read(root/"plan.json")
    seen, seeds, profiles = set(), {}, {}
    for i, job in enumerate(plan["jobs"], 1):
        folder = root/f"{i:03d}"
        receipt = read(folder/"accepted.json")
        path = folder/receipt["file"]
        require(digest(path) == receipt["sha256"], "Ham veri özeti")
        stats = verify(path, job, plan["config"])
        split = job["split"]
        require(stats["session"] not in seen, "Tekrarlı oturum")
        seen.add(stats["session"])
        if split != "control":
            require(seeds.setdefault(job["seed"], split) == split, "Seed sızıntısı")
            unseen = split == "unseen"
            require(profiles.setdefault(job["scenario"], unseen) == unseen, "Profil sızıntısı")
        yield split, path, stats


def windows(df, length):
    require(len(df) > length and df.session_id.nunique() == 1, "Pencere sınırı")
    require((np.diff(df.sample_id) == 1).all() and df.cpu_valid.eq(1).all(), "Kesintili seri")
    # İlk hedef length numaralı satır. Son geçmiş satır daima hedeften bir önceki.
    positions = np.arange(len(df)-length)[:, None] + np.arange(length)
    ready = df.feature_available_time_us.to_numpy()[positions].max(1)
    target = df.iloc[length:]
    return dict(x=df[FEATURES].to_numpy(dtype=np.float64)[positions],
                y=target.deadline_miss.to_numpy(dtype=np.int64),
                sample=target.sample_id.to_numpy(), session=target.session_id.to_numpy(dtype=str),
                scenario=target.scenario_id.to_numpy(dtype=str),
                lag4=df.deadline_miss.to_numpy()[length-4:-4],
                release=target.release_time_us.to_numpy()-ready,
                start=target.start_time_us.to_numpy()-ready,
                lead=target.absolute_deadline_us.to_numpy()-ready)


def prepare(root, dest, length):
    require(length >= 4, "Dört çevrimlik referans için en az dört kayıt gerekli")
    parts, audit, train = {}, [], []
    for split, path, stats in sessions(root):
        row = dict(split=split, **stats)
        audit.append(row)
        if split == "control":
            continue
        df = pd.read_csv(path, dtype={"session_id":str})
        w = windows(df, length)
        # Tahmin anında bir sonraki planlı deadline bilinir. Geç örnekler kapsam paydasında kalır.
        valid = (w["start"] > 0) & (w["lead"] > 0)
        row.update(candidates=len(valid), usable=int(valid.sum()), late_start=int((w["start"]<=0).sum()),
                   late_deadline=int((w["lead"]<=0).sum()), missed_without_lead=int(w["y"][~valid].sum()))
        if split == "train":
            train.append(df[FEATURES].iloc[:-1].to_numpy())
        parts.setdefault(split, []).append({k:v[valid] for k,v in w.items()})
    require(set(parts)=={"train","validation","test","unseen"}, "Eksik veri ayrımı")
    scale = StandardScaler().fit(np.concatenate(train))
    dest.mkdir(parents=True, exist_ok=False)
    pd.DataFrame(audit).to_csv(dest/"sessions.csv", index=False)
    info = dict(features=FEATURES, length=length, mean=scale.mean_.tolist(), scale=scale.scale_.tolist(),
                plan=digest(root/"plan.json"), train_rows=int(scale.n_samples_seen_))
    (dest/"scaler.json").write_text(json.dumps(info,indent=2), encoding="utf-8")
    for split, blocks in parts.items():
        data = {k:np.concatenate([b[k] for b in blocks]) for k in blocks[0]}
        np.savez_compressed(dest/f"{split}.npz", **data)
        print(split, len(blocks), len(data["y"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=OUT)
    parser.add_argument("--out", type=Path, default=PROCESSED)
    args = parser.parse_args()
    prepare(args.input, args.out, read(ROOT/"configs/model.json")["length"])
