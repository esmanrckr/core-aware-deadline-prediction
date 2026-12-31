"""Generate the plots and an appendix in a separate report copy (python-docx 1.2)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from docx import Document
from docx.shared import Pt, Cm
from main_experiment import ROOT,read

path=ROOT/"results/metrics"
df=pd.read_csv(path/"architectures03.csv")
err=pd.read_csv(path/"architectures03_errors.csv")
chosen=read(ROOT/"models/architectures03/locked.json")["selected"]
f=df[df["mode"]=="f1"]
t=f[f.split=="test"].set_index("model")
u=f[f.split=="unseen"].set_index("model")
keys=list(t.index[3:])
labels=["LSTM","GRU","1D-CNN","CNN-LSTM"]
fig,axes=plt.subplots(1,2,figsize=(8,2.65),layout="constrained")
for ax,series,title in zip(axes,[t.f1,u.recall],["Bilinen profiller · F1","S09 ve S12 · Duyarlılık"]):
    vals=series.loc[keys].values
    bars=ax.barh(labels,vals,color=["#057f75" if k==chosen else "#35577b" for k in keys],height=.6)
    ax.bar_label(bars,labels=[f"{v:.3f}".replace(".",",") for v in vals],padding=-30,color="white",fontsize=9)
    ax.axvline(.85,ls="--",color="#bb572a",lw=1.3)
    ax.set(xlim=(0,1.06),xticks=[0,.25,.5,.75,1])
    ax.invert_yaxis()
    ax.tick_params(length=0,labelsize=9)
    ax.set_title(title,fontsize=11,pad=10)
    ax.spines[:].set_visible(False)
for ext in ("png","svg"):
    fig.savefig(ROOT/f"results/figures/architectures03.{ext}",dpi=210)
plt.close(fig)

sources = [p for p in ROOT.glob("*_Final.docx") if not p.name.startswith("~$")]
if len(sources) != 1:
    raise SystemExit("Proje kökünde *_Final.docx adında tek bir yerel rapor gerekli.")
source = sources[0]
doc=Document(source)
p=doc.paragraphs[65]
p.text="İlk deneyde çekirdek bazlı LSTM, görülmemiş yüklerde en yüksek F1 değerine ulaştı. Ana testte 0,85 F1, yeni profillerde %85 duyarlılık ve benzer duyarlılıkta yanlış alarmları %20 azaltma hedefleri karşılanmadı. Ek B, farklı mimariler ve eğitim yükleriyle yapılan ek sınamayı sunmaktadır."
doc.add_heading("Ek B. Mimari ve girdi karşılaştırması",level=2).paragraph_format.page_break_before=True

def note(s):
    p=doc.add_paragraph()
    p.paragraph_format.space_after=Pt(5)
    p.paragraph_format.line_spacing=1.05
    p.add_run(s).font.size=Pt(10)

def num(v):
    return f"{v:.3f}".replace(".",",")

note("İkinci deneyde 24 LSTM eğitimi sonrası doğrulamada seçilen ayar 36 bağımsız oturumda sınandı. Aynı örneklerde çekirdek modelinin F1 değeri 0,781’den 0,793’e çıkarken S09 ve S12 duyarlılığı %73,76’dan %51,13’e düştü. Benzer duyarlılıkta toplam CPU modeline göre yanlış alarm oranı %8,47 arttı.")
note("Üçüncü deneyde ESP32-S3 üzerinden 20 yeni oturumda 6.000 çevrim kaydedildi. İlk deneyin eğitim verisine dört farklı yük birleşimi, doğrulamaya bunların ikisinden yeni oturumlar eklendi. Testte bilinen on profil için birer, S09 ve S12 için ikişer yeni oturum kullanıldı. Bu iki profil eğitim dışında kaldı. Önceki deneylerde aynı profiller incelendiğinden sonuçlar keşif niteliğindedir.")
note("Modeller son 20 çevrimi kullandı. Her oturumda ilk 50 çevrim geçmişe ayrıldı. Bilinen profillerde girdisi zamanında hazır olmayan 83 ihlal dışarıda kaldı. Puanlar 2.417 test ve 1.000 yeni profil örneğini kapsar. İki katmanlı LSTM ve GRU 32 gizli birim kullandı. 1D-CNN üç örneklik iki evrişimle yerel örüntüleri çıkardı ve zaman boyunca ortalama aldı. CNN-LSTM aynı evrişimleri LSTM ile birleştirdi. Her model 10 tur eğitildi. Adam öğrenme oranı 0,003 ve yığın boyutu 256 idi. Pozitif sınıf ağırlığı negatif/pozitif sayısı oranının karekökü olarak belirlendi. Tur ve karar eşiği doğrulama F1’iyle seçildi.")
doc.add_picture(str(ROOT/"results/figures/architectures03.png"),width=Cm(16))
note("Şekil B.1. Çekirdek girdileriyle mimari karşılaştırması. Kesikli çizgi hedefi, yeşil çubuk doğrulamada seçilen modeli gösterir.")
table=doc.add_table(rows=0,cols=5)
rows=[["Model","Doğr. F1","Test F1","Yeni F1","Yeni duy."]]
for k,label in zip(t.index,["LSTM · ek eğitim yok","LSTM · zaman","LSTM · toplam CPU"]+[s+" · çekirdek" for s in labels]):
    rows.append([label]+[num(v) for v in [t.loc[k,"val"],t.loc[k,"f1"],u.loc[k,"f1"],u.loc[k,"recall"]]])
table.autofit=False
for col,w in zip(table.columns,[6,2.5,2.5,2.5,2.5]):
    col.width=Cm(w)
for i,row in enumerate(rows):
    for j,(cell,s) in enumerate(zip(table.add_row().cells,row)):
        p=cell.paragraphs[0]
        p.paragraph_format.space_after=Pt(1)
        p.paragraph_format.line_spacing=1
        r=p.add_run(s)
        r.font.size=Pt(9)
        r.bold=i==0
note("Tablo B.1. İlk satır çekirdek girdileriyle özgün eğitim kümesini kullanır. Diğer satırlar genişletilmiş eğitim kümesini kullanır. Tüm satırlarda doğrulama ve test oturumları ortaktır.")
note((ROOT/"docs/Findings03.txt").read_text(encoding="utf-8").strip())
out=source.with_name(source.stem + "_v2.docx")
doc.save(out)
assert len(Document(out).tables)==4
