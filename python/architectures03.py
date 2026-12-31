"""Compact paired architecture, CPU feature and data comparisons."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
import torch
from torch import nn
from sklearn.metrics import f1_score
from optimize import load_split, tensor, infer, features
from train import thresholds
from main_experiment import read, digest, ROOT, OUT
from sessions03 import DATA, plan
from fresh_sessions import FRESH
from validate_data import require
from evaluate import metrics, RESULTS

SAVE = ROOT/"models/architectures03"
CONFIG = dict(length=20,derived=False,phase=False)
RUNS = [("LSTM","core",False),("LSTM","timing",True),("LSTM","total",True),
        ("LSTM","core",True),("GRU","core",True),("CNN","core",True),("CNN-LSTM","core",True)]


class Model(nn.Module):
    def __init__(self,kind,width):
        super().__init__()
        self.conv = self.rnn = None
        if kind.startswith("CNN"):
            self.conv = nn.Sequential(nn.Conv1d(width,32,3,padding=1),nn.ReLU(),
                                      nn.Conv1d(32,32,3,padding=1),nn.ReLU())
            width=32
        if kind!="CNN":
            unit = nn.GRU if kind=="GRU" else nn.LSTM
            self.rnn=unit(width,32,num_layers=2,batch_first=True,dropout=.2)
        self.head=nn.Sequential(nn.Dropout(.2),nn.Linear(32,1))

    def forward(self,x):
        if self.conv is not None:
            x=self.conv(x.transpose(1,2)).transpose(1,2)
        z=self.rnn(x)[0][:,-1] if self.rnn is not None else x.mean(1)
        return self.head(z).squeeze(-1)


def combine(a,b):
    return {k:np.concatenate([a[k],b[k]]) for k in a}


def fit(kind,name,extra,train,val):
    key=kind+"_"+name+("" if extra else "_original")
    torch.manual_seed(602)
    order=torch.Generator().manual_seed(602)
    raw,cols=features(train,name,CONFIG)
    mean=raw.mean((0,1),dtype=float)
    sd=raw.std((0,1),dtype=float).clip(1e-6)
    x=tensor(raw,mean,sd)
    v=tensor(features(val,name,CONFIG)[0],mean,sd)
    y=torch.tensor(train["y"],dtype=torch.float32)
    model=Model(kind,len(cols))
    loss=nn.BCEWithLogitsLoss(pos_weight=((1-y.mean())/y.mean()).sqrt())
    optimizer=torch.optim.Adam(model.parameters(),lr=.003)
    best=-1
    for epoch in range(1,11):
        model.train()
        for ix in torch.randperm(len(x),generator=order).split(256):
            optimizer.zero_grad()
            loss(model(x[ix]),y[ix]).backward()
            nn.utils.clip_grad_norm_(model.parameters(),1.)
            optimizer.step()
        score=infer(model,v)
        cuts=thresholds(val["y"],score,.85)
        f=float(f1_score(val["y"],score>=cuts["f1"]))
        if f>best:
            best=f
            info=dict(kind=kind,name=name,extra=extra,columns=cols,mean=mean.tolist(),
                      sd=sd.tolist(),cuts=cuts,epoch=epoch,val_f1=f,n=len(x),
                      params=sum(p.numel() for p in model.parameters()))
            torch.save(model.state_dict(),SAVE/(key+".pt"))
    info["sha"]=digest(SAVE/(key+".pt"))
    print(key,round(best,4),flush=True)
    return key,info


def main(test=False):
    torch.set_num_threads(3)
    require(plan()==read(DATA/"plan.json"),"Plan")
    seeds=[j["seed"] for j in plan()["jobs"]]
    require(len({(j["seed"],j["split"]) for j in plan()["jobs"]})==len(set(seeds)) and not set(seeds)&{
        j["seed"] for root in (OUT,FRESH) for j in read(root/"plan.json")["jobs"]},"Seed")
    SAVE.mkdir(exist_ok=True)
    lock=SAVE/"locked.json"
    code=digest(Path(__file__))
    if not test:
        require(not lock.exists(),"Seçim zaten yapıldı")
        a,b=load_split(OUT,"train",50)
        c,d=load_split(DATA,"train",50)
        e,f=load_split(OUT,"validation",50)
        g,h=load_split(DATA,"validation",50)
        ids=[s["session"] for s in b+d+f+h]
        require(len(set(ids))==len(ids),"Oturum ayrımı")
        train,val=combine(a,c),combine(e,g)
        runs=dict(fit(k,n,u,train if u else a,val) for k,n,u in RUNS)
        chosen=max((k for k,r in runs.items() if r["extra"] and r["name"]=="core"),
                   key=lambda k:runs[k]["val_f1"])
        lock.write_text(json.dumps(dict(runs=runs,selected=chosen,sessions=ids,code=code,
                                        config=CONFIG),indent=2),encoding="utf-8")
        return
    meta=read(lock)
    require(meta["code"]==code,"Kod değişti")
    used=set(meta["sessions"])
    rows,errors,audits=[],[],[]
    for part in ("test","unseen"):
        data,audit=load_split(DATA,part,50)
        audits.extend(audit)
        ids={s["session"] for s in audit}
        require(not ids&used,"Oturum tekrarı")
        used.update(ids)
        count=sum(s["candidates"] for s in audit)
        pred=pd.DataFrame({k:v for k,v in data.items() if v.ndim==1})
        for key,r in meta["runs"].items():
            path=SAVE/(key+".pt")
            require(digest(path)==r["sha"],"Model değişti")
            x,cols=features(data,r["name"],CONFIG)
            require(cols==r["columns"],"Girdi sırası")
            model=Model(r["kind"],len(cols))
            model.load_state_dict(torch.load(path,weights_only=True,map_location="cpu"))
            score=infer(model,tensor(x,np.array(r["mean"]),np.array(r["sd"])))
            pred[key]=score
            for mode,cut in r["cuts"].items():
                m=metrics(data["y"],score,cut,data["lead"],data["release"],count)
                rows.append(dict(split=part,model=key,mode=mode,val=r["val_f1"],**m))
            for scenario,idx in pred.groupby("scenario").groups.items():
                y=data["y"][idx]
                alarm=score[idx]>=r["cuts"]["f1"]
                errors.append(dict(split=part,model=key,scenario=scenario,n=len(idx),
                    positives=int(y.sum()),fp=int((alarm&(y==0)).sum()),fn=int((~alarm&(y==1)).sum())))
        pred.to_csv(RESULTS/f"predictions/architectures03_{part}.csv",index=False)
    for suffix,records in [("",rows),("_errors",errors),("_sessions",audits)]:
        pd.DataFrame(records).to_csv(RESULTS/f"metrics/architectures03{suffix}.csv",index=False)
    print("Selected",meta["selected"])


if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument("--test",action="store_true")
    main(p.parse_args().test)
