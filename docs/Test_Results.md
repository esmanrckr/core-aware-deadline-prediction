# Test sonuçları · 30 Aralık 2026

**Kapsam** — Bilgisayarda derleme, ikili dosya bütünlüğü, yazılım testleri, çip kimliği ve [gerçek pilot oturumları](Pilot_Results.md).

| Kontrol | Durum | Gözlem |
|---|---|---|
| Ortam | Doğrulandı | Windows, ESP-IDF v5.3.3-dirty, Xtensa GCC 13.2.0, Python 3.11.2, pySerial 3.5 |
| USB Serial/JTAG | Derlendi | `firmware/build/deadline_probe.bin`, 236640 bayt |
| UART0 | Derlendi | `firmware/build-uart/deadline_probe.bin`, 253632 bayt, 115200 baud |
| İki uygulama imajı | Geçti | esptool 4.8.1 image_info, checksum ve doğrulama özeti geçerli |
| C ölçüm ve profil testleri | Geçti | MinGW GCC 6.3.0, `-Wall -Wextra -Werror`, program başarılı çıkış verdi |
| Python testleri | 16/16 geçti | Seri protokol, zamanlama ve pencereler, oturum ayrımı, model kaydı ve yüklemesi, metrikler |
| Bağımlılık denetimi | Geçti | Yerel sanal ortamda pip check sorun bildirmedi |
| Port ve cihaz kimliği | Hedef uyuşmadı | Tek port COM3. esptool 4.8.1 ile ESP32-S3 hedef kontrolü ve otomatik algılama ESP32-C3 (QFN32) revizyon 0.4 gösterdi. 4 MB flash algılandı. Kart resetlendi, flash içeriğine yazılmadı. |
| Yeni kart ve flash | Geçti | COM4, ESP32-S3 revizyon 0.2, 16 MB flash, 8 MB PSRAM. Üç bölüm yazıldı ve esptool tarafından doğrulandı. Firmware'in bildirdiği ea8303ac yerel ELF önekiyle eşleşti. |
| Açılış ve görevler | Pilot çalıştı | Girişteki çekirdek denetimleri uygulamayı durdurmadı. Ayrı bir görev izi alınmadı. |
| Gerçek zamanlama ve kalibrasyon | S00 geçti | İlk oturumda 5000 µs kalibrasyon ve 4987,53 µs ortalama geçen süre. İzleme açık/kapalı karşılaştırması ve dış CPU referansı bekliyor. |
| Seri akış | S00 geçti | 200/200 geçerli kayıt. Kuyruk taşması ve watchdog hatası zorla tetiklenmedi. |
| Model deneyleri | Tamamlandı | [Bağımsız sonuçlar](Final_Report_Draft.md). Kayıtlı Core LSTM ile çevrim dışı tahmin de çalıştırıldı. |

İlk uygulama derlemesinde `esp_vfs.h` bulunamadı. Proje bileşenine özel `vfs` bağımlılığı eklenince sorun çözüldü. Son derleme günlüklerinde derleyici uyarısı görülmedi. IDF ortamını dışa aktarırken Python ortamında `idf_version.txt` eksikliği hakkında tanısal uyarı çıktı. Araçlar sürüm denetimi ve derlemeyi tamamladı. Kurulu ESP-IDF dosyaları değiştirilmedi.

Sanal seri port testleri kesilme, bozuk satır, son satır kaybı, watchdog metni ve cihaz sayacı uyuşmazlığını kapsar. Geçici test dosyaları `data/raw` altında tutulmaz. Bunlar deney sonuçlarına dahil edilmez.

## Derlenen uygulamaların SHA-256 değerleri

- USB Serial/JTAG `C33F033D32D707C38D9A5A0581D520A6CE7CE2334AA79881E31399876261650F`
- UART0 `E3A53E2A8152F15064E21B4C6EABF05860E82D760491E60CD0BC9C1E731514B7`

Bu özetler yalnızca bu derlemedeki dosyalar içindir. Yeni derlemede zaman damgası gibi alanlar değişebilir.

ESP32-S3 üzerindeki USB sürümü varsayılan 2 MB flash yapılandırmasını kullanıyor. Fiziksel kapasite 16 MB. Pilot verileri USB üzerinden bilgisayara yazılır. Uygulamanın kalan kapasiteye ihtiyacı yoktur. UART0 sürümü ayrı olarak derlendi, bu kartta çalıştırılmadı.
