# Çift Çekirdekli Gömülü Sistemlerde İş Yüküne Duyarlı LSTM ile Deadline İhlallerinin Erken Tahmini

*Early Prediction of Deadline Violations Using Workload-Aware LSTM in Dual-Core Embedded Systems*  
YZM-A602 · Samsun Üniversitesi · 2026–2027 Güz

**Mevcut aşama** — ESP32-S3 üzerinde iki pilot, 24.000 kayıtlık ana deney ve model karşılaştırmaları tamamlandı. [Proje durumu](PROJECT_STATUS.md) · [Test kayıtları](docs/Test_Results.md) · [Rapor](docs/Final_Report_Draft.md)

## Amaç ve araştırma hipotezi

Core 0 üzerindeki periyodik görevin bir sonraki deadline ihlalini öngörmek istiyoruz. Benzer toplam kullanımda yükün hangi çekirdekte yoğunlaştığı riski değiştirebilir. Geçmiş zamanlama özelliklerine çekirdek yüklerini eklemek, toplam yükü kullanan modele kıyasla benzer recall düzeyinde yanlış alarm oranını azaltabilir. Hipotezin desteklenmemesi de geçerli bir sonuçtur.

## Sistem mimarisi ve gereksinimler

- ESP32-S3 geliştirme kartı, veri taşıyan USB kablosu ve uygun seri bağlantı. Varsayılan derleme dahili USB Serial/JTAG kullanır. UART0 köprüsü için ayrı derleme aşağıda.
- Windows, VS Code, ESP-IDF v5.3.3 ve araç zinciri, Python 3.11, pySerial 3.5. Bilgisayardaki C testleri için MinGW GCC.
- Core 0 hedef hesaplamayı ve bir yük üreticisini çalıştırır. Core 1 ikinci yükü, izlemeyi, oturum yönetimini ve seri kaydı üstlenir. [Mimari](docs/System_Architecture.md) · [Firmware](docs/Firmware_Design.md) · [Veri sözlüğü](docs/Dataset_Description.md).

## Windows kurulumu ve ilk doğrulama

### 1. Python sanal ortamı ve bağımlılıklar

Bu bilgisayarda `.venv` hazır. Yeniden kurulum gerekirse kök klasörde PowerShell ile çalıştırın. Aktivasyon gerekmiyor.

```powershell
Set-Location C:\core-aware-deadline-prediction
& C:\Espressif\tools\idf-python\3.11.2\python.exe -m venv .venv
.\.venv\Scripts\python.exe -m pip install --no-index --find-links C:\Espressif\tools\idf-python-wheels\3.11-2023-03-05 -r requirements.txt
```

Yerel paket arşivi olmayan ortamda son komutun yerine `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` çalıştırın. IDF komutları kendi Python ortamını kullanır.

### 2. Portu belirleme ve seri konsol seçimi

```powershell
Set-Location C:\core-aware-deadline-prediction
.\.venv\Scripts\python.exe python\collect_data.py --list
```

Kartı çıkarıp tekrar bağladığınızda kaybolup geri gelen portu belirleyin. Bu bilgisayarda COM4 üzerinde ESP32-S3 doğrulandı. Port numarası değişebilir. Kartta iki USB girişi varsa varsayılan sürüm için dahili USB bağlantısını seçin. [ESP-IDF 5.3 konsol seçenekleri](https://docs.espressif.com/projects/esp-idf/en/v5.3/esp32s3/api-reference/kconfig.html#config-esp-console-usb-serial-jtag).

### 3. ESP-IDF projesi ve derleme

VS Code içinde **ESP-IDF: Open ESP-IDF Terminal** veya ESP-IDF 5.3 PowerShell açın. Proje hedefi CMake içinde `esp32s3` olarak sabitlenmiştir.

```powershell
Set-Location C:\core-aware-deadline-prediction\firmware
idf.py --version
idf.py build
```

Varsayılan çıktı `build\deadline_probe.bin`. Temel ayarlar `sdkconfig.defaults`, zamanlama ve öncelikler `main\project_config.h` içindedir. Üretilmiş `sdkconfig` varsa varsayılan dosyadaki değişiklikler eski seçimleri geçersiz kılmayabilir. `idf.py menuconfig` üzerinden seçimi doğrulayın.

### 4. Firmware yükleme ve seri port açma

İlk kart (COM3, ESP32-C3) ve deney kartı (COM4, ESP32-S3) aynı USB VID/PID değerini bildirdi. Yeni karta geçerken ESP-IDF terminalinde aşağıdaki komutta portu güncelleyin. Bu kontrol kartı yeniden başlatır. Yalnızca çıktı ESP32-S3 gösteriyorsa yüklemeye geçin. Pilot firmware'i zaten yüklüyse doğrudan 5. adıma geçin.

```powershell
python -m esptool --chip auto --port COM4 flash_id
```

**Flash işlemi karttaki uygulamayı, bootloader'ı ve bölüm tablosunu değiştirir.** Kartın doğru olduğundan ve gerekli yedeklerin bulunduğundan emin olun. Diğer seri monitörleri kapatın. Aşağıda yalnızca kendi bağlantınıza uygun komutları kullanın.

Dahili USB Serial/JTAG için firmware dizininde çalıştırın.

```powershell
idf.py -p COM4 flash
```

Harici USB-UART köprüsüyle UART0 kullanılıyorsa bunun yerine ayrı yapılandırmayı seçin. Bu komutlar ESP-IDF PowerShell içindir.

```powershell
idf.py -B build-uart -D "SDKCONFIG=$((Get-Location).Path)\build-uart\sdkconfig" -D "SDKCONFIG_DEFAULTS=sdkconfig.defaults;sdkconfig.uart" build
idf.py -B build-uart -p COM4 flash
```

İsteğe bağlı gözlem için `idf.py -p COM4 monitor` açılır. Komut beklerken CSV akışı başlamaz. `PING` ve Enter gönderilince `#READY,1` beklenir. `Ctrl+]` ile kapatın. Toplayıcı portu kendisi açar. Reset sonrası port değişirse listeyi tekrar okuyun.

### 5. İlk pilot ölçüm

Kök dizinde önce yalnızca arka plan yükü kapalı S00 oturumunu çalıştırın.

```powershell
Set-Location C:\core-aware-deadline-prediction
.\.venv\Scripts\python.exe python\collect_data.py --port COM4 --baud 115200 --scenario S00 --seconds 10
.\.venv\Scripts\python.exe python\validate_data.py data\raw
```

50 ms periyotta 10 saniye için **beklenti 200 kayıt**. Isınma bu sayıya dahil değildir. JSON dosyasında `complete=true`, sıfır kayıp, bozuk satır ve geçersiz CPU penceresi arayın. Kalibrasyon ve yüksüz ortalama süreyi 5000 µs hedefiyle karşılaştırın. CPU0 üzerinde hedef görevin kendisi de yük oluşturur. Gözlenen ihlalleri olduğu gibi saklayın. Sorun varsa diğer senaryolara geçmeden inceleyin.

### 6. Pilot serisi ve ana deneyler

İlk oturum doğrulandıktan sonra `configs/experiments.json` içindeki pilot listesini çalıştırabilirsiniz.

```powershell
.\.venv\Scripts\python.exe python\collect_data.py --port COM4 --pilot --seconds 12 --repeat 2 --out data\raw\pilot
.\.venv\Scripts\python.exe python\validate_data.py data\raw\pilot
```

`--scenario S03` tek senaryoyu, `--config` alternatif JSON dosyasını, `--out` ayrı bir kayıt dizinini seçer. `Ctrl+C` durdurma komutu gönderir ve kısmi kaydı korur. Her oturum yeni bir UUID alır. CSV ve eş adlı JSON ile log dosyalarını birlikte saklayın. Doğrulayıcıya tek bir CSV yolu da verilebilir.

20–50 bin gerçek kayda yönelik ana deneyler pilot analizi sonrasındadır. Her senaryoyu ayrı oturumlarda tekrarlayın. Pilot ve ana kayıtları farklı klasörlerde tutun. [Deney yöntemi ve kalibrasyon kararı](docs/Experimental_Methodology.md).

İlk S00 ve pilot klasöründeki tüm oturumları tek bir tabloda özetlemek için aşağıdaki komutu kullanın. Mevcut rapor korunur. Yeni çalıştırma için farklı çıktı adı seçin.

```powershell
.\.venv\Scripts\python.exe python\pilot_summary.py data\raw data\raw\pilot --output results\metrics\pilot_yeni.csv
```

## Veri ön işleme, eğitim ve değerlendirme

### İkinci pilot

Firmware 0.2.0 ile sabit ve değişken zamanlamayı, izleme açık ve kapalı çalışmayı karşılaştırmak için aşağıdaki komutlar kullanılabilir. Yeni çalıştırmada boş bir hedef dizin adı ve yeni bir rapor adı seçin.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-pilot.txt
.\.venv\Scripts\python.exe python\phase5b.py --port COM4 --out data\raw\phase5b\yeni
.\.venv\Scripts\python.exe python\phase5b_report.py data\raw\phase5b\yeni --name pilot_yeni
```

Kesinti sonrası ilk eksik sıra numarasını `--start` ile seçin ve başka bir dizine devam edin. Raporlama komutuna tüm seri dizinlerini birlikte verin. Eksik oturumlar rapor dışında kalır, aynı koşulda iki tam kayıt bulunursa program durur.

### Ana deney ve analiz komutları

Kök klasörde PowerShell kullanılır. Mevcut ölçümler, modeller ve raporlar yereldir. Aynı çalışmayı incelemek için yeniden ölçüm veya eğitim gerekmez. Temiz bir çalışma alanında işlem sırası aşağıdadır. Toplama kesilirse aynı komut doğrulanmış oturumları atlar. Ön işleme ve eğitim var olan çıktı dizinlerinin üzerine yazmaz.

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -r requirements-ml.txt
& $py python/main_experiment.py --port COM4
& $py python/preprocess.py
& $py python/train.py
& $py python/evaluate.py
& $py python/visualization.py
& $py -m unittest discover -s tests -q
```

Plan ve eşikler [deney düzeninde](docs/Main_Experiment.md) açıklanır. `python/predict.py` bir ham CSV yolu ve isteğe bağlı `--model core` ile son 30 çevrimi puanlar. Yanında eş adlı JSON gerekir. Kayıt sonrasındaki puanın doğruluğunu sınamak için sonraki çevrim gereklidir.

1. Görülmemiş profilleri ayırın. Kalan oturumları eğitim, doğrulama ve test için gruplandırın. Normalizasyonu yalnızca eğitimde öğrenin.
2. Dinamik eşik ve Random Forest temel yöntemlerini, ardından üç eşdeğer LSTM'yi uygulayın. [Model planı](docs/Model_Architecture.md).
3. Eşikleri doğrulamada sabitleyin. Bağımsız test ve genelleme sonuçlarını raporlayın. [Final rapor taslağı](docs/Final_Report_Draft.md).
4. Grafik üretiminde zaman serileri, dağılımlar, ısı haritası, eğitim eğrileri, ROC/PR, karışıklık matrisleri, model karşılaştırmaları ve erken uyarı dağılımlarını `results/figures` altında PNG/SVG saklayın.

## Testler ve sorun giderme

[Otomatik test komutları ve kart kontrol listesi](docs/Test_Plan.md) · [Sınırlılıklar](docs/Limitations.md)

| Belirti | Yapılacak kontrol |
|---|---|
| Windows `python` komutu açılmıyor | Microsoft Store kısayolu yerine yukarıdaki tam Python yolunu kullanın. |
| `idf.py` bulunamıyor | ESP-IDF terminalini açın. `.venv` yalnızca veri toplama için gereklidir. |
| `esp_vfs.h` eksik | `vfs` bağımlılığı proje CMake dosyasına eklendi. Eski derlemede `idf.py reconfigure` çalıştırın. |
| Port erişimi reddedildi | VS Code monitor, PuTTY ve diğer port kullanıcılarını kapatın. |
| Flash bağlantısı kurulamıyor | Veri kablosunu ve doğru portu doğrulayın. Gerekirse BOOT basılıyken RESET'e basıp bırakın, BOOT'u bırakın ve portu tekrar listeleyin. |
| Yanıt yok ya da `#BUSY` | Konsol türünü, seçilen sürümü ve çalışan oturumu kontrol edin. Bir önceki ölçüm sürerken yeni ölçüm başlatmayın. |
| CRC, kuyruk kaybı, watchdog veya eksik `#END` | JSON ile log dosyasını koruyun. Önce S00'ı tekrarlayın. Watchdog'u kapatmayın. |
