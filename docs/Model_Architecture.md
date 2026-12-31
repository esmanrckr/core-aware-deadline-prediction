# Model ve değerlendirme planı

Bu belge başlangıç tasarımını içerir. [Uygulanan yöntem](Main_Experiment.md) ve [ölçülen sonuçlar](Final_Report_Draft.md) ayrıca kaydedildi.

| Model | Geçmiş girdi |
|---|---|
| Dinamik eşik | Yanıt süresi ve deadline marjı eğilimleri |
| Random Forest | Aynı 30 çevrimin düzleştirilmiş zamanlama ve çekirdek özellikleri |
| Timing-only LSTM | response, start delay, jitter, margin |
| Total CPU Aware LSTM | Dört zamanlama alanı + toplam kullanım |
| Core Aware LSTM | Dört zamanlama alanı + CPU0 ve CPU1 |

Her pencere t−29 ile t arasını kapsar. Etiket yalnızca t+1 için deadline_miss değeridir. Çekirdek farkı ek bir ablation adayıdır. Eğitim verisiyle öğrenilen StandardScaler diğer kümelere değişmeden uygulanacak. Sınıf ağırlığı yalnız eğitim etiketlerinden çıkarılacak.

Üç LSTM için 64 gizli birim, 2 katman, dropout 0,2, batch 64, Adam, öğrenme oranı 0,001, üst sınır 100 epoch ve erken durdurma planlanıyor. Son zaman adımından tek logit üretilecek. BCEWithLogitsLoss ham logiti alır. Olasılık için sigmoid yalnız tahminde uygulanır. Parametre sayıları, cihaz, seed, scaler, özellik sırası, en iyi doğrulama ağırlıkları ve yazılım sürümleri kaydedilecek.

Eşikleri ve hiperparametreleri doğrulama kümesinde sabitleyin. Ortak recall hedefi ve kabul edilebilir sapmayı test öncesinde belirleyin. Test ve görülmemiş profil değerlendirmesinde accuracy, precision, recall, F1, ROC-AUC, PR-AUC, FPR, FNR, karışıklık matrisi, çıkarım süresi, tahmin kapsamı ve erken uyarı raporlanacak. Tek sınıf veya sıfır payda nedeniyle tanımsız değerleri açıkça belirtin.

- FPR = FP / (FP + TN). Göreceli azalma = (FPR_total − FPR_core) / FPR_total. Referans sıfırsa oran tanımsızdır. Gerçekleşen recall değerleri yeterince yakın değilse H2 için karşılaştırma sınırlıdır.
- Kapsam için kullanılabilir erken tahmin sayısını, ilk 30 çevrimden sonraki planlı hedef sayısına bölün. Geç, eksik ve geçersiz örnek sayılarını ayırın.
- Uyarı fırsatı = sonraki mutlak deadline − özelliklerin hazır olduğu an. Release'e kadar kalan süre aynı yöntemle ayrıca hesaplanır. Doğru pozitifler için dağılımı verin. Bilgisayardaki çıkarım süresi ayrı ölçülür. Kart üzerinde çıkarım yapılmadığı için gerçek uçtan uca gecikme bilinmez.
