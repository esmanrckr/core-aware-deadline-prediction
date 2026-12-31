# Test planı

## Bilgisayar

Proje kökünde, firmware derlendikten sonra çalıştırın.

```powershell
gcc -std=c11 -Wall -Wextra -Werror -Ifirmware/main firmware/main/measurement.c tests/test_measurement.c -o firmware/build/test_measurement.exe
.\firmware\build\test_measurement.exe
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m pip check
```

C testi eşitlik ve ihlal sınırını, jitter işaretini, backlog ve kayıp seçimlerini, 32 bit sınırı geçen sayaçları, altı profili, seed tekrarlanabilirliğini ve koruma çerçevesini denetler. Python testleri geçici klasörde çalışır. Gerçek COM açılmaz.

## Kart

1. Seri konsoldan açılış, görev oluşturma, çekirdek kontrolleri, reset nedeni ve PING yanıtını inceleyin. Her görevin girişinde çekirdek kontrolü vardır.
2. S00 kayıtlarını ve metadata'yı doğrulayın. Planlanan release aralıkları ve etiketler tekrar hesaplanır. Yüksüz kalibrasyon süresini, jitter'ı ve CPU değerlerini kaydedin.
3. S02–S04 için ayrı çekirdek ve toplam kullanımları karşılaştırın. S05 ve S06'da watchdog, reset ve stack taşması belirtilerini izleyin. Uygun durumda test süresini artırın.
4. Profil değişimlerini ve tekrarları kontrol edin. Her oturum sonunda cihaz ve bilgisayar sayaçlarını karşılaştırın. Kontrollü kesmede kısmi dosyayı doğrulayın.
5. Kuyruk testi için yalnız ayrı test derlemesinde kuyruk derinliğini düşürün ve logger'a geçici gecikme ekleyin. Sayaç artışı ve örnek numarası boşluğu beklenir. Bu derlemeyi ana ölçümde kullanmayın.
6. [A/B ölçümünü](Experimental_Methodology.md) gerçekleştirin. Tüm test koşullarını sürüm, session_id ve gözlenen değerlerle belgeleyin.

## Sonraki aşamalar

Oturum ayrıklığı, scaler sızıntısı, pencere sınırları, tensör şekilleri, kayıt/yükleme eşdeğerliği, tek sınıflı metrikler ve karşılaştırma eşikleri için testler model altyapısıyla birlikte geliştirilecek.
