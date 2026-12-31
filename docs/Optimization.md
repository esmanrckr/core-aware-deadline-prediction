# İkinci deney · ESP32-S3 üzerinde bağımsız sınama

Üç hedef de karşılanmadı. Yeni profillerde ihlal yakalamak öncelikliyse ilk Core LSTM'yi korumak daha uygun. İkinci model bu profillerde 72 yanlış alarmı önlerken 50 gerçek ihlali daha kaçırdı.

## Aynı çevrimlerde karşılaştırma

Her modelin F1 için doğrulamada belirlenen eşiği kullanıldı. İlk modelin bu tablodaki puanları yeni kayıtlara ait olduğu için ilk rapordaki test sonuçlarından farklıdır.

| Veri | Core LSTM | F1 | Kesinlik | Duyarlılık | Yanlış alarm oranı |
|---|---|---:|---:|---:|---:|
| Bilinen profiller | İlk | 0,7811 | %68,86 | %90,23 | %11,38 |
| Bilinen profiller | Yeni | 0,7931 | %73,07 | %86,72 | %8,91 |
| Yeni profiller | İlk | 0,5689 | %46,31 | %73,76 | %14,78 |
| Yeni profiller | Yeni | 0,5011 | %49,13 | %51,13 | %9,15 |

- **H1** — Yeni Core LSTM'nin F1 değeri 0,85'in altında kaldı. Aynı testte yeni zamanlama modeli 0,8022 ve toplam CPU modeli 0,8124 elde etti.
- **H2** — Doğrulamada %85 duyarlılık için seçilen ayrı eşiklerle toplam CPU ve Core modellerinin test duyarlılıkları sırasıyla %87,58 ve %88,81 oldu. Fark 1,23 yüzde puanıyla 3 puan sınırı içinde kaldı. Yanlış alarm oranları %9,31 ve %10,09 oldu. Core modelinde göreli %8,47 artış görüldü. Hedef %20 azalmaydı. İlk ve yeni Core modelleri arasındaki düşüş bu hipotezi ölçmez.
- **H3** — Yeni model S09'da 139 ihlalin 75'ini, S12'de 82 ihlalin 38'ini yakaladı. Toplam 113/221, %85 için gereken en az 188 tespitin altında kaldı. Doğru tespitlerde son tarihe ortalama 56,57 ms vardı. Bu süre, son özelliğin hazır olduğu andan hesaplandı ve modelin çalışma süresini içermiyor.

## Deney düzeni ve sınırlar

main01 eğitim ve doğrulama oturumlarıyla üç LSTM için aynı sekiz ayar denendi. Ortalama doğrulama F1'i en yüksek olan ayar 7 seçildi. İki katmanlı LSTM 50 çevrim, 32 gizli birim, 0,2 dropout, 0,001 öğrenme oranı ve sınıf ağırlıklı ikili çapraz entropi kullandı. Core modelinin en iyi doğrulama F1'i 18. eğitim turunda 0,8153 oldu. Girdiler geçmiş ölçümleri, farkları, hareketli istatistikleri, geçmiş ihlalleri ve ilk bırakma anına göre 40 ms'lik dönem içindeki konumu içerdi. Bu dönem deney düzeneğine özgü. Tek tek değişikliklerin etkisi bu taramadan ayrıştırılamaz.

Aynı kartta yeni rastgelelik tohumlarıyla 30 test ve 6 yeni profil oturumu kaydedildi. Toplam 10.800 çevrimden her oturumun ilk 50 çevrimi geçmiş olarak ayrıldı. Önceki ölçüm hedef başlamadan ve son tarih gelmeden hazır olmadığı için bilinen profillerde 38 ihlal değerlendirme dışında kaldı. Puanlar 7.462 test ve 1.500 yeni profil hedefini kapsıyor. Yeni profil bulguları yalnız iki profil ve her biri için üç oturumla sınırlı.

Sonraki deneyde eğitim profillerini sırayla doğrulama için ayırarak hangi ayarın farklı yüklerde duyarlılığı koruduğu ölçülebilir. Bu deneyin test sonuçları görüldüğünden yeni bir seçim için ayrıca bağımsız oturumlar gerekir.

## Yeniden değerlendirme

Proje kökünde sanal ortamla çalıştırın. Kaydedilmiş verileri kullanmak için yalnız son komut yeterlidir.

```powershell
.\.venv\Scripts\python.exe python/optimize.py
.\.venv\Scripts\python.exe python/evaluate_optimized.py
```

[Doğrulama puanları](../models/optimized02/validation.csv) · [Sabit model seçimi](../models/optimized02/locked.json) · [Ölçümler](../results/metrics/optimized02.csv) · [Oturumlar](../results/metrics/optimized02_sessions.csv)
