"""Eşikleri değiştirmeden test ve genelleme kümelerini ölç."""
import time
import json
import numpy as np
import pandas as pd
import torch
from sklearn.metrics import confusion_matrix, roc_auc_score, average_precision_score, precision_recall_curve, auc
from train import MODELS
from predict import load_model
from dataset import inputs
from main_experiment import read
from preprocess import PROCESSED, ROOT

RESULTS = ROOT/"results"


def ratio(a,b):
    return float(a/b) if b else None


def metrics(y, score, cut, lead, release, count):
    pred = score>=cut
    tn, fp, fn, tp = map(int,confusion_matrix(y,pred,labels=[0,1]).ravel())
    positive = pred & (y==1)
    out = dict(accuracy=ratio(tp+tn,len(y)), precision=ratio(tp,tp+fp), recall=ratio(tp,tp+fn),
               f1=ratio(2*tp,2*tp+fp+fn), fpr=ratio(fp,fp+tn), fnr=ratio(fn,fn+tp),
               tn=tn,fp=fp,fn=fn,tp=tp,roc_auc=None,pr_auc=None,ap=None,cut=cut,
               coverage=ratio(len(y),count),before_release=ratio((release>0).sum(),count),
               warning_tp_us=float(lead[positive].mean()) if tp else None,
               release_tp_us=float(release[positive].mean()) if tp else None)
    if len(np.unique(y))==2:
        p,r,_ = precision_recall_curve(y,score)
        out.update(roc_auc=roc_auc_score(y,score),pr_auc=auc(r,p),ap=average_precision_score(y,score))
    return out


def evaluate():
    meta = read(MODELS/"training.json")
    if read(PROCESSED/"scaler.json") != meta["scaler"]:
        raise ValueError("Ölçekleyici uyuşmazlığı")
    torch.set_num_threads(1)
    audit = pd.read_csv(PROCESSED/"sessions.csv")
    output = []
    for part in ("test","unseen"):
        data = dict(np.load(PROCESSED/f"{part}.npz"))
        df = pd.DataFrame({k:v for k,v in data.items() if k!="x"})
        count = int(audit.loc[audit.split==part,"candidates"].sum())
        for name, info in meta["models"].items():
            predict = load_model(name,meta)
            x = inputs(data["x"],name,meta["scaler"])
            scores = np.concatenate([predict(x[i:i+256]) for i in range(0,len(x),256)])
            df[name] = scores
            times = []
            for i in np.linspace(0,len(x)-1,100,dtype=int):
                t = time.perf_counter_ns()
                predict(x[i:i+1])
                times.append((time.perf_counter_ns()-t)/1000)
            for mode, cut in info["thresholds"].items():
                out = metrics(data["y"],scores,cut,data["lead"],data["release"],count)
                output.append(dict(split=part,model=name,mode=mode,inference_us=np.median(times),**out))
        output.append(dict(split=part,model="lag4",mode="f1",inference_us=None,
                           **metrics(data["y"],data["lag4"],.5,data["lead"],data["release"],count)))
        df.to_csv(RESULTS/f"predictions/{part}.csv",index=False)
    table = pd.DataFrame(output)
    table.to_csv(RESULTS/"metrics/models.csv", index=False)
    comparisons = {}
    for part in ("test","unseen"):
        matched = table[(table.split==part)&(table["mode"]=="matched")].set_index("model")
        core, total = matched.loc["core"],matched.loc["total"]
        gap = abs(core.recall-total.recall)
        comparisons[part] = dict(recall_gap=gap, relative_fpr_reduction=ratio(
            total.fpr-core.fpr,total.fpr) if gap<=meta["config"]["recall_tolerance"] else None)
    (RESULTS/"metrics/comparison.json").write_text(json.dumps(comparisons,indent=2),encoding="utf-8")
    print(table[table["mode"]=="f1"][["split","model","f1","recall","fpr","pr_auc","coverage"]].round(4))
    print(comparisons)


if __name__ == "__main__":
    evaluate()
