# Proje durumu

## Faz 12 · Mimari ve girdi karşılaştırması
20 yeni oturumda 6.000 çevrim kaydedildi. Dört mimari ve üç kontrol koşulu yerel raporun Ek B bölümünde karşılaştırıldı. [Bulgular](docs/Findings03.txt) depoda yer alır. Ölçümler ve hata sayıları yerel olarak results/metrics dizinine kaydedildi.

S01 bu turda yalnız iletim kimliğidir. A1–A4 yük tanımları data/raw/architectures03/plan.json dosyasındadır. Mevcut kayıt ve sabit modellerle python/architectures03.py --test çalıştırılır. Ardından python-docx 1.2.0 ile python/report03.py çalıştırılır. Boş bir deney dizininde eğitim için python/architectures03.py kullanılır. Eski deney verileri de gereklidir.

## Faz 11 · Doğrulama üzerinden optimizasyon
24 eğitim ve 36 yeni oturum tamamlandı. Core LSTM test F1'i 0,7931, yeni profil duyarlılığı %51,13 oldu. Benzer duyarlılıkta toplam CPU modeline göre yanlış alarm oranı göreli %8,47 arttı. İlk model ve rapor korundu. [Deney ayrıntıları](docs/Optimization.md)

## Faz 1 · Ortam ve iskelet
30.12.2026 — Ara rapor okundu, özgün DOCX korundu. Yerel Git deposu ve klasörler oluşturuldu. ESP-IDF v5.3.3-dirty, Python 3.11.2, pySerial 3.5, MinGW GCC 6.3.0 mevcut.

Donanım doğrulandı. Ana ölçüm ve eğitim henüz başlatılmadı.

## Faz 2 · Hedef görev
Sabit release dizisi, yüksüz kalibrasyon, mikrosaniye zamanları ve kayıp sayaçları eklendi. Planlanan zamanlar ve etiketler pilot CSV'lerinden yeniden doğrulandı.

## Faz 3 · Yük ve izleme
İki yük üreticisi, altı profil, çekirdeğe özgü idle okumaları ve 64 bit zaman sayaçları eklendi. Çekirdek kullanımı ve izleme süresi kaydedildi. İzlemenin hedef göreve etkisi için A/B testi bekliyor.

## Faz 4 · Seri kayıt ve toplama
USB Serial/JTAG ve UART0 sürümleri derlendi. İki uygulama imajı esptool ile doğrulandı. Kuyruk, CRC32, komut doğrulama, S00–S12 profilleri, tekrar ve kesinti yönetimi eklendi. Yerel .venv hazır. Bilgisayardaki C testleri ile 10 Python testi geçti. [Test sonuçları](docs/Test_Results.md).

## Faz 5 · Gerçek kartta pilot
İlk COM3 kontrolünde saptanan ESP32-C3'e yazılmadı. Kart değişimi sonrası COM4 üzerinde ESP32-S3 revizyon 0.2, 16 MB flash ve 8 MB PSRAM doğrulandı. USB Serial/JTAG üzerinden bootloader, bölüm tablosu ve uygulama yüklendi. Üç yazma işleminin doğrulaması geçti. Firmware 0.1.0, ELF öneki `ea8303ac`.

10 saniyelik ilk S00 oturumunda 200/200 kayıt doğrulandı. Kayıp, bozuk satır, geçersiz CPU penceresi ve ihlal yok. Kalibrasyon 5000 µs, ortalama geçen hesaplama süresi 4987,53 µs. Oturum kimliği `de6b63a8c8fb4313ab4bc9ddf76fa7e4`.

İlk pilot serisi ve S02–S04 tekrarları dahil 14 oturumda 3320 kayıt, 729 ihlal ve 213 periyot aşımı doğrulandı. [Pilot raporu](docs/Pilot_Results.md) ve [oturum özeti](results/metrics/pilot_20261230.csv) hazır.

## Faz 5B · İkinci pilot tamamlandı
Firmware 0.2.0 yüklendi. [İkinci pilot](docs/Phase5B.md) 23 tam oturum ve 3920 kayıt içeriyor. İlk 42 dosyanın özetleri değişmedi. 12 Python testi geçti. Kesilen ilk S02 kontrolü saklandı ve yeniden ölçüldü.

## Faz 6 · Ana deney tamamlandı
Plan veri alımından önce data/raw/main01/plan.json altında donduruldu. 4 kontrol, 70 ana oturum ve 6 görülmemiş profil oturumunda toplam 24.000 kayıt doğrulandı. İhlal oranına göre eleme yok. Yedi ayrı seed için S02–S04 toplam kullanımlarının en büyük farkı 1,172 yüzde puan, plan sınırı 2 puan.

## Faz 7 · Ön işleme tamamlandı
Pilotlar ve kontrol kayıtları ayrıldı. Eğitim, doğrulama, test ve genelleme kümelerinde sırasıyla 13.372, 2.576, 2.692 ve 1.620 uygun pencere var. Oturum ve seed çakışması yok. 260 geç pencere kapsam paydasında tutuldu.

## Faz 8–10 · Eğitim, test ve rapor
Dinamik eşik, Random Forest ve üç LSTM ile dört çevrimlik referans değerlendirildi. 16 yazılım testi geçti. 31 grafik PNG ve SVG oluşturuldu. [Sonuçlar](docs/Final_Report_Draft.md) ve [metrikler](results/metrics/models.csv) kaydedildi. Akademik hedeflerin tamamı karşılanmadı. Ana test yeni model seçimi için kullanılmamalı. Kaynakça ve teslim biçimi henüz son kontrolden geçmedi.
