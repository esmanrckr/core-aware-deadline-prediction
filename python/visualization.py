"""Ana verinin ve kilitlenmiş modellerin rapor grafikleri."""
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics import roc_curve, precision_recall_curve
from main_experiment import OUT, read
from preprocess import ROOT
from train import MODELS
from features import LSTMS, INPUTS

sns.set_theme(style="whitegrid",font_scale=.95)
NAMES = dict(threshold="Dinamik eşik",forest="Random Forest",timing="Zamanlama",
             total="Toplam CPU",core="Çekirdekler",lag4="4 çevrim önce")
DEST = ROOT/"results/figures/main01"


def save(key, title, x="", y="", legend=False):
    ax = plt.gca()
    ax.set(title=title,xlabel=x,ylabel=y)
    if legend:
        ax.legend(fontsize=8)
    fig = plt.gcf()
    fig.tight_layout()
    for ext in ("png","svg"):
        fig.savefig(DEST/f"{key}.{ext}",dpi=300,bbox_inches="tight")
    plt.close(fig)


def data_figures():
    frames = []
    for i,job in enumerate(read(OUT/"plan.json")["jobs"],1):
        if job["split"]!="train":
            continue
        folder = OUT/f"{i:03d}"
        frames.append(pd.read_csv(folder/read(folder/"accepted.json")["file"]))
    df = pd.concat(frames,ignore_index=True)
    sample = next(f for f in frames if f.scenario_id.iloc[0]=="S07")
    t = (sample.release_time_us-sample.release_time_us.iloc[0])/1e6
    for core in (0,1):
        plt.plot(t,sample[f"cpu{core}_usage_percent"],lw=1,label=f"Core {core}")
    save("01_cores","S07 • Çekirdek kullanımı","Zaman (s)","CPU (%)",True)
    plt.plot(t,sample.total_cpu_usage_percent,lw=1)
    save("02_total","S07 • Toplam kullanım","Zaman (s)","CPU (%)")
    plt.plot(t,sample.response_time_us/1000,label="Yanıt",lw=1)
    plt.axhline(sample.deadline_us.iloc[0]/1000,color="firebrick",ls="--",label="Deadline")
    save("03_response","S07 • Görev yanıtı","Zaman (s)","Süre (ms)",True)
    plt.bar(["Zamanında","İhlal"],df.deadline_miss.value_counts().reindex([0,1],fill_value=0))
    save("04_classes","Eğitim oturumları","Sınıf","Çevrim sayısı")
    bins = np.arange(0,101,10)
    for index,field,label in [(5,"cpu0_usage_percent","Core 0 (%)"),(6,"cpu1_usage_percent","Core 1 (%)"),
                              (7,"core_load_difference_percent","Mutlak fark (yüzde puan)")]:
        avg = df.groupby(pd.cut(df[field],bins,include_lowest=True),observed=False).deadline_miss.mean()
        plt.plot(bins[:-1]+5,100*avg,marker="o")
        save(f"0{index}_bins","Eğitim • 10 puanlık aralıklar",label,"İhlal oranı (%)")
    a,b = [pd.cut(df[f"cpu{i}_usage_percent"],bins,labels=bins[1:],include_lowest=True) for i in range(2)]
    heat = pd.crosstab(a,b,values=df.deadline_miss,aggfunc="mean",dropna=False)
    sns.heatmap(heat.iloc[::-1]*100,cmap="magma",vmin=0,vmax=100,cbar_kws={"label":"İhlal (%)"})
    save("08_heat","Eğitim • CPU aralıklarının üst sınırları","Core 1 (%)","Core 0 (%)")
    (100*df.groupby("scenario_id").deadline_miss.mean()).plot.bar(rot=0)
    save("09_scenarios","Eğitim • Senaryolar","Senaryo","İhlal (%)")


def performance_figures():
    models=read(MODELS/"training.json")["models"]
    for name in LSTMS:
        h = pd.DataFrame(models[name]["history"])
        plt.plot(h.epoch,h.train,label="Eğitim")
        plt.plot(h.epoch,h.validation,label="Doğrulama")
        save("10_loss_"+name,NAMES[name],"Epoch","Ağırlıklı BCE",True)
    for name in LSTMS:
        h = pd.DataFrame(models[name]["history"])
        plt.plot(h.epoch,h.f1,label=NAMES[name])
    save("11_epochs","Doğrulama • Eşik 0,5","Epoch","F1",True)
    metrics=pd.read_csv(ROOT/"results/metrics/models.csv")
    for part,label in [("test","Test"),("unseen","Görülmemiş profiller")]:
        d = pd.read_csv(ROOT/f"results/predictions/{part}.csv")
        tab = metrics[(metrics.split==part)&(metrics["mode"]=="f1")].set_index("model")
        fig, axes=plt.subplots(2,3,figsize=(10,6))
        for ax,(name,r) in zip(axes.flat,tab.iterrows()):
            sns.heatmap(np.array([[r.tn,r.fp],[r.fn,r.tp]]).astype(int),annot=True,fmt="d",ax=ax,
                        cmap="Blues",cbar=False)
            ax.set(title=NAMES[name],xlabel="Tahmin",ylabel="Gerçek")
        fig.suptitle(label)
        fig.tight_layout()
        for ext in ("svg","png"):
            fig.savefig(DEST/f"12_matrix_{part}.{ext}",dpi=300)
        plt.close(fig)
        for name in INPUTS:
            x,y,_=roc_curve(d.y,d[name])
            plt.plot(x,y,label=NAMES[name])
        save("13_roc_"+part,label+" • ROC","FPR","Recall",True)
        for name in INPUTS:
            p,r,_=precision_recall_curve(d.y,d[name])
            plt.plot(r,p,label=NAMES[name])
        save("14_pr_"+part,label+" • PR","Recall","Precision",True)
        for i,metric in enumerate(("f1","fpr","recall"),15):
            tab[metric].rename(index=NAMES).plot.bar(rot=22,ylim=(0,1.08))
            save(f"{i}_{metric}_{part}",label+" • Doğrulamada seçilen F1 eşiği","",metric.upper())
        cut=models["core"]["thresholds"]["f1"]
        tp=d[(d.y==1)&(d.core>=cut)]
        plt.hist(tp.lead/1000,bins=25)
        save("18_lead_"+part,label+" • Doğru pozitifler","Deadline’a kalan süre (ms)","Örnek sayısı")
        s=d[d.session==d.session.iloc[0]].iloc[:120]
        plt.step(s["sample"],s.y,where="mid",label="Gerçek",alpha=.6)
        plt.plot(s["sample"],s.core,label="Core LSTM puanı",lw=1)
        plt.axhline(cut,color="red",ls=":",label="Karar eşiği")
        save("19_series_"+part,label+" • "+s.scenario.iloc[0],"Hedef çevrim","Etiket / puan",True)
        tab.loc[list(LSTMS),["f1","pr_auc","recall","fpr"]].rename(index=NAMES).plot.bar(rot=0)
        save("20_ablation_"+part,label+" • LSTM özellik karşılaştırması","","Değer",True)


if __name__=="__main__":
    DEST.mkdir(parents=True,exist_ok=True)
    data_figures()
    performance_figures()
