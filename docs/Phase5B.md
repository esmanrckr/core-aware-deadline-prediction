# İkinci pilot · ESP32-S3 · 30 Aralık 2026

Firmware 0.2.0 (ELF 21fa81bb), COM4. Toplam 23 tam oturumda 3920 çevrim ve 965 ihlal. İzleme açıkken 2960 çevrimin her biri ayrı ve kesintisiz bir CPU penceresi aldı. İzlemesiz 960 çevrim yalnız zamanlama kontrolüdür. Tam oturumlarda kayıp ve bozuk satır yok. İlk 80 satırlık bağlantı denemesi ve bir eksik S02 denemesi bu sayılara dahil edilmedi.

## Yük zamanlaması

İki seed (602, 603), ters sırada iki blok, koşul başına 320 çevrim. Her satırda izleme açık. Toplam CPU, oturum sınırlarındaki idle farklarından hesaplanmıştır. Eşleşme, dört çevrim önceki etiketle aynı olanların payıdır.

| Yük | Zamanlama | Toplam CPU | İhlal | Eşleşme |
|---|---|---:|---:|---:|
| S02 | Sabit | %54,46 | 80/320 | 312/312 |
| S02 | Değişken | %54,41 | 37/320 | 257/312 |
| S03 | Sabit | %54,78 | 160/320 | 312/312 |
| S03 | Değişken | %54,25 | 140/320 | 219/312 |
| S04 | Sabit | %54,44 | 0/320 | 312/312 |
| S04 | Değişken | %54,36 | 0/320 | 312/312 |

S02 ve S03'te dört çevrimlik kusursuz tekrar kırıldı. S04 tek sınıflı kaldı. S02 değişken yükte daima başarı tahmini de 283/320 doğru olacağından ham eşleşme tek başına öngörü gücü göstermez. Ek 12 saniyelik değişken yük oturumlarında S06, S07 ve S10 için sırasıyla 233, 53 ve 22 ihlal kaydedildi (her biri 240 çevrim).

## İzleme etkisi

Sabit zamanlamada açık ve kapalı durumda S00, S02 ve S03 için ihlal sayıları sırasıyla 0, 80 ve 160 olarak aynı kaldı. Açık eksi kapalı ortalama yanıt süresi farkları sırasıyla +402, +84 ve +3 µs. İkişer kısa tekrar, tick fazı ve oturum kesintisi nedeniyle bu farklar doğrudan izleme maliyeti olarak yorumlanamaz.

İlk seri dördüncü oturumda ilk satır zaman aşımıyla bölününce durdu. Ham dosya saklandı. Parçaları birleştiren toplayıcıyla ikinci seri 4. sıradan tekrar başladı. İlk üç oturumla sonraki 20 oturum farklı açılışlardadır. Bu nedenle özellikle S02'nin ilk açık/kapalı çifti aynı açılışta değildir. Ana deney öncesi eşleştirilmiş kontroller ve farklı seed'lerle daha uzun tekrar önerilir.

[CSV](../results/metrics/phase5b.csv) · [Grafik](../results/figures/phase5b.png) · [SVG](../results/figures/phase5b.svg)

Ham dosyalar `data/raw/phase5b/series01` ve `series02` içinde. Rapor `python/phase5b_report.py` ile iki klasör birlikte verilerek üretildi. Ana veri ve eğitim sonuçları bu pilotun kapsamı dışındadır.
