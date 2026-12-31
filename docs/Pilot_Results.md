# ESP32-S3 pilot ölçümleri · 30 Aralık 2026

**14 oturumda 3320 gerçek çevrim kaydedildi.** 729 deadline ihlali ve 213 periyot aşımı gözlendi. Tüm oturumlar beklenen sayıda kayıtla tamamlandı. Atlanan release, kuyruk kaybı, bozuk satır, geçersiz CPU ölçümü veya cihazın bildirdiği iletim hatası yoktu. Seri akışta watchdog mesajı görülmedi.

İlk S00 denemesi 10 saniyeydi. Ardından 10 senaryo 12'şer saniye ölçüldü. S04, S03 ve S02 ters sırada ayrı oturumlarda tekrarlandı. Her oturumda yük üreticileri 3 saniye ısındı. Hedef periyodu 50 ms, bağıl deadline 25 ms, kalibrasyon hedefi 5 ms. USB Serial/JTAG üzerinden COM4 kullanıldı. Kart ve derleme bilgileri [test kayıtlarında](Test_Results.md).

## Karşılaştırma

| Nominal yük (Core 0 / Core 1) | Ölçülen toplam CPU, ilk tur | Ölçülen toplam CPU, tekrar | İhlal sayısı | İhlal oranı |
|---|---:|---:|---:|---:|
| S02 · %50 / %50 | %54,51 | %56,08 | 120 / 480 | %25 |
| S03 · %80 / %20 | %54,31 | %54,76 | 240 / 480 | %50 |
| S04 · %20 / %80 | %53,84 | %54,22 | 0 / 480 | %0 |

Core 0 yoğunken iki oturumda da ihlal oranı %50 oldu. Core 1 yoğunken iki oturumda da ihlal görülmedi. Bu bulgu çekirdek dağılımının incelenmesini destekliyor. Kısa, periyodik yükler ve sınırlı oturum sayısı nedeniyle nedensellik, genelleme ve LSTM başarımı hakkında sonuç çıkarılamaz.

## Dört çevrimlik tekrar kontrolü

40 ms yük çerçevesi ve 50 ms hedef periyodu her 200 ms'de yeniden hizalanıyor. S02, S03 ve S04'ün ikişer oturumunda etiketleri oturum içinde dört çevrim önceki etiketle karşılaştırdık. Her oturumun ilk dört kaydı karşılaştırma dışındadır.

| Profil | İlk dört etiket (1 ihlal) | Dört çevrim önceki etiketle eşleşme |
|---|---|---:|
| S02 | 1, 0, 0, 0 | 472 / 472 |
| S03 | 1, 1, 0, 0 | 472 / 472 |
| S04 | 0, 0, 0, 0 | 472 / 472 |

Toplam 1416 eşleşme pilot verileri incelendikten sonra yapılan bir tanısal kontroldür. Bu sonuç eğitim veya bağımsız test başarımı olarak kullanılamaz. S04 zaten tek sınıflıdır. Bir sonraki pilotta sabit çerçeveyi kontrol olarak tutup çerçeve süresini oturum içinde kayıtlı bir seed ile değiştirmek ve aynı süre dizisini S02–S04'te kullanmak önerilir. Yalnız başlangıcı kaydırmak oturum içindeki tekrarı koruyabilir. Ana karşılaştırmada dört çevrim önceki etiketi kullanan basit bir referans da raporlanmalıdır.

## Ölçüm sınırlılıkları ve ana deney öncesi kontroller

- S02'deki 120 ihlal sınırı yalnızca 9–22 µs aştı. Oturum başına ortalama izleme süresi 38,729–42,771 µs aralığındaydı. Bu süre doğrudan hedefe eklenen gecikme olarak yorumlanamaz. Etiketler korunmalı ve izleme açık/kapalı karşılaştırması S02'yi de içermelidir.
- Çevrim kayıtlarında son yayımlanmış CPU ölçümü kullanılır. Örneğin ilk S02'de 240 kayda 180 farklı CPU penceresi karşılık geldi. Kapsanan zaman oranı yaklaşık %75,3. Toplam CPU değerleri çevrim ağırlıklı ortalamalardır. Ana deney öncesinde kesintisiz oturum ortalamaları ayrıca ölçülmeli, eşdeğer yük toleransı belirlenmeli ve yük başlangıç fazı çeşitlendirilmelidir.
- 30 geçmiş çevrimden sonra 2900 pencerenin tamamı sonraki görev başlamadan hazırdı. Bunların 2712'si release öncesi, 2838'i mutlak deadline öncesi hazırdı. 62 pencerede pozitif deadline fırsatı kalmamıştı. S06 tek başına bunların 52'sini oluşturdu. Bu sayılar kart üzerinde özellik erişimini gösterir. Model çıkarımı yapılmadı.
- S06'da tüm çevrimler ihlal üretti. S07 ve S10'da da periyot aşımı var. Bu profillerin sonuçlarını ayrı raporlayın. Farklı oturumlardaki ardışık kayıtları bağımsız deney tekrarı olarak saymayın.

## Oturumlar

CPU sütunlarında yüzde, diğer ölçümlerde adet kullanıldı. Tekrar sütunu yeniden kullanılan CPU pencerelerini, son sütun mutlak marjı en çok 50 µs olan çevrimleri gösterir. Oturum kimliklerinin ilk sekiz hanesi verilmiştir.

| Profil | Oturum | Kayıt | CPU0 | CPU1 | Toplam | İhlal | Periyot aşımı | Tekrar | Release öncesi | Deadline öncesi | ±50 µs |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| S00 | de6b63a8 | 200 | 10.07 | 1.08 | 5.58 | 0 | 0 | 0 | 170 | 170 | 0 |
| S00 | 3747d4aa | 240 | 10.09 | 1.06 | 5.58 | 0 | 0 | 0 | 210 | 210 | 0 |
| S02 | dc9e37c6 | 240 | 57.43 | 51.58 | 54.51 | 60 | 0 | 60 | 210 | 210 | 60 |
| S03 | 182729b7 | 240 | 89.24 | 19.38 | 54.31 | 120 | 0 | 0 | 210 | 210 | 0 |
| S04 | a859197a | 240 | 29.32 | 78.36 | 53.84 | 0 | 0 | 0 | 210 | 210 | 0 |
| S05 | 36b306fc | 240 | 82.30 | 74.57 | 78.44 | 60 | 0 | 60 | 210 | 210 | 0 |
| S06 | f9b6c1af | 240 | 97.47 | 89.33 | 93.40 | 240 | 180 | 12 | 52 | 158 | 0 |
| S07 | fd94263b | 240 | 51.64 | 40.16 | 45.90 | 45 | 15 | 1 | 195 | 205 | 0 |
| S08 | 6518dc84 | 240 | 49.85 | 42.90 | 46.38 | 0 | 0 | 0 | 210 | 210 | 0 |
| S10 | 09938128 | 240 | 37.14 | 42.45 | 39.79 | 24 | 18 | 60 | 195 | 205 | 0 |
| S11 | cb188b2c | 240 | 48.34 | 25.73 | 37.03 | 0 | 0 | 0 | 210 | 210 | 0 |
| S04 | d5f29442 | 240 | 28.49 | 79.95 | 54.22 | 0 | 0 | 0 | 210 | 210 | 0 |
| S03 | 2e3f69ed | 240 | 90.18 | 19.34 | 54.76 | 120 | 0 | 60 | 210 | 210 | 0 |
| S02 | 8c3a8055 | 240 | 62.17 | 49.98 | 56.08 | 60 | 0 | 60 | 210 | 210 | 60 |

[Oturum bazında CSV](../results/metrics/pilot_20261230.csv) · [Veri sözlüğü](Dataset_Description.md)

İlk S00 dosyaları `data/raw` altında, seri ve tekrarlar `data/raw/pilot` altında saklanır. Tam kimlikler ve sayısal değerler CSV özetindedir. Ham veriler ve üretilen CSV Git dışında yerel olarak tutulur.
