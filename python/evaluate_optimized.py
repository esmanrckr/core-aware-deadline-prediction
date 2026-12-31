"""Sabit modelleri aynı bağımsız oturumlarda karşılaştır."""
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import optimize
from dataset import inputs
from evaluate import RESULTS, metrics
from features import LSTMS
from fresh_sessions import FRESH, new_plan
from main_experiment import read, digest, OUT
from optimize import CFG, DEST, load_split, features, tensor, Network, infer
from predict import load_model
from train import MODELS
from validate_data import require


def frozen():
    lock = read(DEST/"locked.json")
    design = read(DEST/"design.json")
    require(design["code"] == digest(Path(optimize.__file__)), "Eğitim kodu farklı")
    require(design["plan"] == digest(OUT/"plan.json"), "İlk plan farklı")
    require(lock["config_hash"] == digest(CFG), "Ayarlar farklı")
    folder = DEST/f"trial{lock['selected']}"
    for name in LSTMS:
        for ext in ("pt","json"):
            file = f"{name}.{ext}"
            require(digest(folder/file) == lock["files"][file], "Model veya eşik farklı")
    return folder, set(lock["sessions"])


def compare(data, name, old, folder):
    x = inputs(data["x"][:,-old["scaler"]["length"]:],name,old["scaler"])
    predictor = load_model(name,old)
    scores = np.concatenate([predictor(x[i:i+512]) for i in range(0,len(x),512)])
    yield "main01", scores, old["models"][name]["thresholds"]
    info = read(folder/f"{name}.json")
    raw, columns = features(data,name,info["cfg"])
    require(columns == info["columns"], "Özellik sırası")
    x = tensor(raw,np.array(info["mean"]),np.array(info["sd"]))
    model = Network(len(columns),info["cfg"])
    model.load_state_dict(torch.load(folder/f"{name}.pt",map_location="cpu",weights_only=True))
    yield "optimized02", infer(model,x), info["thresholds"]


def reduction(total, core, tolerance):
    if abs(total["recall"]-core["recall"]) > tolerance or not total["fpr"]:
        return None
    return 1-core["fpr"]/total["fpr"]


def evaluate():
    folder, used = frozen()
    cfg = read(CFG)
    require(new_plan() == read(FRESH/"plan.json"), "Bağımsız plan uyuşmuyor")
    torch.set_num_threads(cfg["threads"])
    old = read(MODELS/"training.json")
    rows, audits = [], []
    for part in ("test","unseen"):
        data, audit = load_split(FRESH,part,cfg["common_start"])
        sessions = {s["session"] for s in audit}
        require(not sessions & used,"Oturum tekrarı")
        used.update(sessions)
        audits.extend(audit)
        count = sum(s["candidates"] for s in audit)
        predictions = pd.DataFrame({k:v for k,v in data.items() if v.ndim==1})
        for name in LSTMS:
            for version, scores, cuts in compare(data,name,old,folder):
                predictions[f"{version}_{name}"] = scores
                for mode, cut in cuts.items():
                    result = metrics(data["y"],scores,cut,data["lead"],data["release"],count)
                    rows.append(dict(split=part,version=version,model=name,mode=mode,**result))
        predictions.to_csv(RESULTS/f"predictions/optimized02_{part}.csv",index=False)
    df = pd.DataFrame(rows)
    df.to_csv(RESULTS/"metrics/optimized02.csv",index=False)
    pd.DataFrame(audits).to_csv(RESULTS/"metrics/optimized02_sessions.csv",index=False)
    matched = df.query("split=='test' and version=='optimized02' and mode=='matched'").set_index("model")
    print("FPR azalma",reduction(matched.loc["total"],matched.loc["core"],cfg["recall_tolerance"]))
    print(df.query("mode=='f1' or (split=='test' and model!='timing')")[
        ["split","version","model","mode","precision","f1","recall","fpr","warning_tp_us","coverage"]
    ].round(5).to_string(index=False))


if __name__=="__main__":
    evaluate()
