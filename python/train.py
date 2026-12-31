"""Eğitim ve doğrulama dışında veri açmaz."""
import argparse
import json
import random
import numpy as np
import torch
import sklearn
import joblib
from sklearn.metrics import precision_recall_curve, f1_score
from torch.utils.data import DataLoader

from preprocess import PROCESSED, ROOT
from main_experiment import read
from dataset import dataset, inputs
from features import INPUTS, LSTMS
from lstm_model import DeadlineLSTM
from baselines import dynamic_score, forest

MODELS = ROOT/"models/main01"


def thresholds(y, score, target):
    precision, recall, cut = precision_recall_curve(y, score)
    f1 = 2*precision*recall/(precision+recall+1e-12)
    return dict(f1=float(cut[np.argmax(f1[:-1])]), matched=float(cut[np.flatnonzero(recall[:-1]>=target)[-1]]))


def fit(name, cfg, scaler, train, val, device, folder):
    torch.manual_seed(cfg["seed"])
    random.seed(cfg["seed"])
    np.random.seed(cfg["seed"])
    model = DeadlineLSTM(len(INPUTS[name]), cfg).to(device)
    opt = getattr(torch.optim, cfg["optimizer"])(model.parameters(), lr=cfg["lr"])
    y = train["y"]
    weight = float((y==0).sum()/(y==1).sum())
    loss = getattr(torch.nn, cfg["loss"])(pos_weight=torch.tensor(weight,device=device))
    batches = DataLoader(dataset(train,name,scaler), batch_size=cfg["batch"], shuffle=True)
    validation = DataLoader(dataset(val,name,scaler), batch_size=cfg["batch"])
    best, best_epoch, history = float("inf"), 0, []
    for epoch in range(1,cfg["epochs"]+1):
        model.train()
        total = 0
        for x, labels in batches:
            opt.zero_grad(set_to_none=True)
            value = loss(model(x.to(device)),labels.to(device))
            value.backward()
            opt.step()
            total += value.item()*len(x)
        model.eval()
        scores, total_val = [], 0
        with torch.inference_mode():
            for x, labels in validation:
                logits = model(x.to(device))
                total_val += loss(logits,labels.to(device)).item()*len(x)
                scores.append(logits.sigmoid().cpu().numpy())
        s = np.concatenate(scores)
        error = total_val/len(s)
        history.append(dict(epoch=epoch,train=total/len(y),validation=error,
                            f1=f1_score(val["y"],s>=.5)))
        if error < best:
            best, best_epoch, best_scores = error, epoch, s
            torch.save(model.state_dict(),folder/f"{name}.pt")
        print(name,epoch,round(error,5),flush=True)
        if epoch-best_epoch >= cfg["patience"]:
            break
    return best_scores, dict(parameters=sum(p.numel() for p in model.parameters()),
                             history=history, best_epoch=best_epoch, pos_weight=weight)


def train_all(folder=MODELS):
    cfg = read(ROOT/"configs/model.json")
    scaler = read(PROCESSED/"scaler.json")
    train, val = (dict(np.load(PROCESSED/f"{part}.npz")) for part in ("train","validation"))
    if any(len(np.unique(data["y"]))<2 for data in (train,val)):
        raise ValueError("Eğitim ve doğrulamada iki sınıf gerekli")
    device = "cuda" if torch.cuda.is_available() else "cpu"
    torch.set_num_threads(cfg["threads"])
    folder.mkdir(parents=True,exist_ok=False)
    meta = dict(config=cfg, scaler=scaler, device=device, torch=torch.__version__, sklearn=sklearn.__version__,
                models={}, train_sessions=np.unique(train["session"]).tolist(),
                validation_sessions=np.unique(val["session"]).tolist())
    for name, columns in INPUTS.items():
        extra = {}
        if name in LSTMS:
            score, extra = fit(name,cfg,scaler,train,val,device,folder)
        elif name == "forest":
            model = forest(inputs(train["x"],name,scaler),train["y"],cfg)
            joblib.dump(model,folder/"forest.joblib")
            score = model.predict_proba(inputs(val["x"],name,scaler).reshape(len(val["y"]),-1))[:,1]
        else:
            score = dynamic_score(inputs(val["x"],name,scaler))
        cuts = thresholds(val["y"],score,cfg["recall_target"])
        meta["models"][name] = dict(features=columns, thresholds=cuts, **extra)
    (folder/"training.json").write_text(json.dumps(meta,indent=2),encoding="utf-8")


if __name__ == "__main__":
    train_all()
