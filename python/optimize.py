"""Yalnız eski eğitim/doğrulama oturumları ile eşit bütçeli LSTM karşılaştırması."""
import json
from pathlib import Path
import time
import numpy as np
import pandas as pd
import torch
from torch import nn
from sklearn.metrics import f1_score, average_precision_score
from features import FEATURES, LSTMS, INPUTS
from main_experiment import read, digest, verify, OUT, ROOT
from train import thresholds
from validate_data import require

CFG = ROOT/"configs/optimization.json"
DEST = ROOT/"models/optimized02"


def load_split(root, split, start):
    plan = read(root/"plan.json")
    blocks, audit = [], []
    for i, job in enumerate(plan["jobs"], 1):
        if job["split"] != split:
            continue
        folder = root/f"{i:03d}"
        info = read(folder/"accepted.json")
        path = folder/info["file"]
        require(digest(path)==info["sha256"], "Ham veri değişmiş")
        stats = verify(path,job,plan["config"])
        df = pd.read_csv(path,dtype={"session_id":str})
        t = np.arange(start,len(df))
        ready = df.feature_available_time_us.to_numpy()[t-1]
        lead = df.absolute_deadline_us.to_numpy()[t]-ready
        delay = df.release_time_us.to_numpy()[t]-ready
        ok = (lead>0) & (ready<df.start_time_us.to_numpy()[t])
        audit.append(dict(session=stats["session"],scenario=job["scenario"],seed=job["seed"],
                          split=split,rows=len(df),candidates=len(t),eligible=int(ok.sum()),
                          excluded_positive=int(df.deadline_miss.to_numpy()[t[~ok]].sum()),
                          cpu=stats["interval_total"]))
        t = t[ok]
        # Yalnız t-50 ... t-1; zamanlama fazı da geçmiş release anından çıkarılır.
        pos = t[:,None] + np.arange(-start,0)
        phase = ((df.release_time_us.to_numpy()-df.release_time_us.iloc[0]) % 40000)/40000
        blocks.append(dict(x=df[FEATURES].to_numpy()[pos], phase=phase[pos],
                           y=df.deadline_miss.to_numpy()[t], sample=t,
                           lead=lead[ok], release=delay[ok],session=np.full(len(t),stats["session"]),
                           scenario=np.full(len(t),job["scenario"])))
    require(blocks and len(set(m["session"] for m in audit))==len(audit),"Oturum ayrımı")
    return {k:np.concatenate([b[k] for b in blocks]) for k in blocks[0]}, audit


def rolling(a,n):
    sums = np.cumsum(a,axis=1,dtype=float)
    sums[:,n:] -= sums[:,:-n].copy()
    return sums/np.minimum(np.arange(1,a.shape[1]+1),n)


def features(data, name, cfg):
    length = cfg["length"]
    raw = data["x"][:,-length:]
    cols = {k:raw[:,:,FEATURES.index(k)] for k in INPUTS[name]}
    if cfg["derived"]:
        margin = cols["deadline_margin_us"]
        cols["elapsed"] = cols["response_time_us"]-cols["start_delay_us"]
        cols["past_miss"] = (margin<0).astype(float)
        channels = ["deadline_margin_us"] + INPUTS[name][4:]
        if name=="core":
            cols["gap"] = np.abs(cols["cpu0_usage_percent"]-cols["cpu1_usage_percent"])
            channels.append("gap")
        for key in channels:
            a = cols[key]
            cols[key+"_delta"] = np.diff(a,axis=1,prepend=a[:,:1])
            for n in (5,10):
                avg = rolling(a,n)
                cols[key+f"_mean{n}"] = avg
                cols[key+f"_sd{n}"] = np.sqrt(np.maximum(rolling(a*a,n)-avg*avg,0))
        for n in (5,10):
            cols[f"miss_rate{n}"] = rolling(cols["past_miss"],n)
    if cfg["phase"]:
        angle = 2*np.pi*data["phase"][:,-length:]
        cols.update(phase_sin=np.sin(angle),phase_cos=np.cos(angle))
    return np.stack(list(cols.values()),axis=-1).astype(np.float32),list(cols)


class Network(nn.Module):
    def __init__(self, size, cfg):
        super().__init__()
        h=cfg["hidden"]
        self.encoder=nn.LSTM(size,h,2,dropout=cfg["dropout"],batch_first=True)
        self.pool=nn.Linear(h,1) if cfg["attention"] else None
        self.head=nn.Sequential(nn.Dropout(cfg["dropout"]),nn.Linear(h*(2 if self.pool else 1),1))

    def forward(self,x):
        z,_=self.encoder(x)
        last=z[:,-1]
        if self.pool is not None:
            context=(self.pool(z).softmax(dim=1)*z).sum(1)
            last=torch.cat((last,context),dim=1)
        return self.head(last).squeeze(-1)


def tensor(a, mean, sd):
    return torch.from_numpy(np.ascontiguousarray((a-mean)/sd,dtype=np.float32))


@torch.inference_mode()
def infer(model,x):
    model.eval()
    return torch.cat([model(b).sigmoid() for b in x.split(512)]).cpu().numpy()


def fit(train,val,name,cfg,opt,directory):
    torch.manual_seed(opt["seed"])
    order = torch.Generator().manual_seed(opt["seed"])
    raw,columns=features(train,name,cfg)
    mean=raw.mean((0,1),dtype=float)
    sd=np.maximum(raw.std((0,1),dtype=float),1e-6)
    x=tensor(raw,mean,sd)
    xt=tensor(features(val,name,cfg)[0],mean,sd)
    y=torch.tensor(train["y"],dtype=torch.float32)
    model=Network(len(columns),cfg)
    adam=torch.optim.Adam(model.parameters(),lr=cfg["lr"])
    weight=((1-y.mean())/y.mean())**cfg["class_exponent"]
    best=-1
    history=[]
    for epoch in range(1,opt["epochs"]+1):
        model.train()
        for ix in torch.randperm(len(y),generator=order).split(opt["batch"]):
            adam.zero_grad(set_to_none=True)
            logits=model(x[ix])
            bce=nn.functional.binary_cross_entropy_with_logits(logits,y[ix],reduction="none")
            loss=bce*(1+(weight-1)*y[ix])*(1-(-bce).exp()).pow(cfg["gamma"])
            loss.mean().backward()
            nn.utils.clip_grad_norm_(model.parameters(),1.)
            adam.step()
        score=infer(model,xt)
        cuts=thresholds(val["y"],score,opt["target_recall"])
        f1=float(f1_score(val["y"],score>=cuts["f1"]))
        history.append([epoch,f1,float(average_precision_score(val["y"],score))])
        if f1>best:
            best, best_epoch, chosen = f1,epoch,cuts
            torch.save(model.state_dict(),directory/f"{name}.pt")
        if epoch-best_epoch>=opt["patience"]:
            break
    info=dict(cfg=cfg,columns=columns,mean=mean.tolist(),sd=sd.tolist(),thresholds=chosen,
              epoch=best_epoch,f1=best,history=history,weight=float(weight),
              parameters=sum(p.numel() for p in model.parameters()))
    (directory/f"{name}.json").write_text(json.dumps(info),encoding="utf-8")
    return info


def optimize():
    opt=read(CFG)
    torch.set_num_threads(opt["threads"])
    train,a=load_split(OUT,"train",opt["common_start"])
    val,b=load_split(OUT,"validation",opt["common_start"])
    require(not set(train["session"]) & set(val["session"]),"Ortak oturum")
    require(not {s["seed"] for s in a}&{s["seed"] for s in b},"Ortak seed")
    DEST.mkdir(exist_ok=True)
    source=dict(config=opt, plan=digest(OUT/"plan.json"),code=digest(Path(__file__)),torch=str(torch.__version__))
    manifest=DEST/"design.json"
    if not manifest.exists():
        manifest.write_text(json.dumps(source,indent=2),encoding="utf-8")
    require(source==read(manifest),"Arama planı değişti")
    results=[]
    for idx,params in enumerate(opt["trials"]):
        cfg=dict(zip(opt["fields"],params))
        folder=DEST/f"trial{idx}"
        folder.mkdir(exist_ok=True)
        for name in LSTMS:
            started=time.monotonic()
            path=folder/f"{name}.json"
            info=read(path) if path.exists() else fit(train,val,name,cfg,opt,folder)
            results.append(dict(trial=idx,model=name,f1=info["f1"],epoch=info["epoch"],**cfg))
            print(idx,name,round(info["f1"],5),info["epoch"],round(time.monotonic()-started),flush=True)
    df=pd.DataFrame(results)
    df.to_csv(DEST/"validation.csv",index=False)
    # Ortak ayarı üç ağın ortalama doğrulama F1'i belirler.
    selected=int(df.groupby("trial").f1.mean().idxmax())
    folder=DEST/f"trial{selected}"
    locked=dict(selected=selected,files={p.name:digest(p) for p in folder.iterdir()},
                config_hash=digest(CFG),sessions=[s["session"] for s in a+b])
    (DEST/"locked.json").write_text(json.dumps(locked,indent=2),encoding="utf-8")
    print("Seçilen",selected)


if __name__=="__main__":
    optimize()
