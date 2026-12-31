# Final raporu taslağı

**Çift Çekirdekli Gömülü Sistemlerde İş Yüküne Duyarlı LSTM ile Deadline İhlallerinin Erken Tahmini**  
YZM-A602 · Esma Nur Çakır · Samsun Üniversitesi

## Araştırma sorusu

Toplam işlemci kullanımı benzer olan deneylerde, çekirdek kullanım oranlarını ayrı izlemek periyodik bir görevin bir sonraki deadline ihlalini daha erken ve daha az yanlış alarmla tahmin etmeye yardımcı olur mu?

## Yöntem

ESP32-S3 üzerinde Core 0'a sabitlenmiş hedef görevin periyodu 50 ms, bağıl deadline değeri 25 ms ve nominal hesaplama süresi 5 ms olarak belirlendi. Her çekirdeğin idle sayacından ayrı kullanım oranları elde edildi. Pilotlar veri kümesine alınmadı. Ana deneyde 80 oturumda 24.000 çevrim doğrulandı. Bunların 1.200'ü izleme kontrolü, 21.000'i ana çalışma ve 1.800'ü görülmemiş yük profilleri için ayrıldı. [Ölçüm ve veri ayrımı](Main_Experiment.md) · [Model tasarımı](Model_Architecture.md)

Her tahminde 30 geçmiş çevrim kullanıldı. Hedef bir sonraki çevrimin ihlaliydi. Aynı oturumun veya yük dizisi seed'inin farklı kümelerde yer almasına izin verilmedi. Üç LSTM'de 64 gizli birim, iki katman, 0,2 dropout ve aynı eğitim bütçesi kullanıldı. Zamanlama, toplam CPU ve çekirdek modellerinde sırasıyla 51.265, 51.521 ve 51.777 parametre vardı. CPU üzerinde 21, 22 ve 27 epoch sonunda erken durdurma gerçekleşti. En iyi doğrulama kaybına sahip 13., 14. ve 19. epoch ağırlıkları kullanıldı.

## Önceden belirlenen hedefler ve bulgular

| Hedef | Ölçüt | Deney sonucu |
|---|---|---|
| H1 | F1 ≥ 0,85 ve PR-AUC raporu | Karşılanmadı. Core LSTM test F1 0,7695 ve PR-AUC 0,8962. |
| H2 | Benzer recall düzeyinde toplam CPU modeline göre FPR'de en az %20 göreceli azalma | Karşılanmadı. Ana testte göreceli artış %16,91. |
| H3 | Görülmemiş profillerde recall ≥ %85 ve pozitif erken uyarı süresi | Kısmen karşılandı. Recall %72,11. Doğru pozitiflerde ortalama fırsat 54,65 ms. |

## Bağımsız değerlendirme

Birincil tabloda her modelin doğrulama F1'ini en yüksek yapan eşik kullanıldı. Son satır pilotta görülen dört çevrimlik örüntüyü sınar.

| Yöntem | Test F1 | Test PR-AUC | Test recall | Test FPR | Görülmemiş F1 | Görülmemiş recall |
|---|---:|---:|---:|---:|---:|---:|
| Dinamik eşik | 0,6761 | 0,7423 | %57,24 | %3,37 | 0,3302 | %23,81 |
| Random Forest | 0,7933 | 0,8947 | %84,67 | %8,03 | 0,4779 | %45,92 |
| Zamanlama LSTM | 0,8024 | 0,8918 | %78,53 | %4,80 | 0,5351 | %49,32 |
| Toplam CPU LSTM | 0,8017 | 0,8929 | %80,24 | %5,56 | 0,4847 | %43,20 |
| Çekirdek LSTM | 0,7695 | 0,8962 | %90,12 | %12,30 | 0,5930 | %72,11 |
| Dört çevrim önceki etiket | 0,6951 | 0,7283 | %69,51 | %8,50 | 0,5313 | %53,40 |

![Test sonuçları](../results/figures/main01/20_ablation_test.png)

![Görülmemiş profiller](../results/figures/main01/20_ablation_unseen.png)

H2 için ikinci bir çalışma noktası doğrulamada en az %85 recall hedefiyle seçildi. Ana testte toplam CPU modelinin recall değeri %87,39 ve çekirdek modelinin %88,42 oldu. FPR sırasıyla %9,83 ve %11,50 idi. Aynı 2.105 negatif örnekte 207 ve 242 yanlış alarm görüldü. Görülmemiş yüklerde recall farkı 13,95 yüzde puana çıktığı için 3 puanlık tolerans aşıldı. Bu kümede göreceli azalma iddiası kurulamaz.

Core LSTM birincil eşikte testte 529 doğru pozitif, 1.846 doğru negatif, 259 yanlış pozitif ve 58 yanlış negatif üretti. Testte 2.700 adayın 2.692'sinde (%99,70) tahmin fırsatı vardı. Dışarıda kalan sekiz hedefin tümü ihlaldi. Genelleme kümesinde 1.620 adayın tamamı uygundu. Kapsama dışında kalan hedefler doğru tahmin sayılmadı.

Testte doğru pozitifler için ortalama deadline fırsatı 40,36 ms ve release öncesi süre 15,36 ms idi. Görülmemiş profillerde karşılıkları 54,65 ve 29,65 ms idi. Hazır tek girdiyle bilgisayarda medyan çıkarım testte yaklaşık 0,475 ms sürdü. Fırsat hesabı yalnızca ölçümlerin hazır olma anına dayanır. Seri aktarım ve gömülü çıkarım performansı bu ölçümlerden çıkarılamaz.

## Tartışma ve sonuç

Çekirdek bilgisi görülmemiş yüklerde en yüksek F1'i sağladı. Ana testte zamanlama modeli F1 bakımından daha başarılıydı. Çekirdek modeli S02, S03 ve S05'te toplam 219 yanlış alarm üretti. S08 ve S11'deki 20 ihlalin tümünü kaçırdı. Yeni bir çalışmada çekirdekler arası geçişlerin ve seyrek ihlallerin daha fazla bağımsız oturumla incelenmesi önerilir. Yeni ayarlar için ayrı bir test kümesi gerekir.

Sabit tek kart, profil başına bir ana test oturumu, yüksek oranda örtüşen pencereler ve tek eğitim seed'i belirsizlik yaratır. Bu deney daha düşük yanlış alarm hipotezini desteklemedi. Görülmemiş yüklerdeki avantajın başka sistemlerde sürüp sürmeyeceği açık bir sorudur.

[Tam metrikler](../results/metrics/models.csv) · [Karşılaştırma](../results/metrics/comparison.json) · [Pilot](Phase5B.md). Kaynakça ve bölüm biçimi teslimden önce ara raporla birlikte gözden geçirilecektir.
