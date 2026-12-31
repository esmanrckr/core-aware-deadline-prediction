# Firmware tasarımı

## 0.2.0 değişiklikleri

İki çekirdek için aynı seed ve çerçeve numarası aynı sınırı üretir. Nominal 40 ms çerçevelerin her iç sınırına bağımsız olarak ±9 ms aralığında deterministik kaydırma uygulanır. Çerçeve süresi 22–58 ms arasında kalır. Birikimli kayma olmaz. Sıfır kaydırma önceki sabit kontrolü korur.

Monitor her planlanan release'ten 2 ms önce uyanmayı hedefler. Her çekirdeğin okuma anı ayrı kaydedilir. Hedef görev finish sonrasında sekiz yuvalı tampondan yalnız kendi release zamanıyla eşleşen pencereyi alır. Pencere kaybolduysa veya geç tamamlandıysa geçersiz işaretlenir. İlk pencere ısınmanın son kısmını içerir. Oturum ortalaması için ilk release civarından son release artı bir periyot civarına kadar idle sayaç farkları ayrıca alınır. Bu bilgiler seri bitiş mesajına eklenir ve özellik olarak kullanılmaz.

İzlemesiz kontrolde monitor komut kuyruğunda bekler. Çalışma zamanı sayaçları ve logger etkin kalır. Bu deney örnekleme ve IPC etkisine duyarlıdır. Toplam sistem izleme maliyetini tek başına ayırmaz.

| Görev | Çekirdek | Öncelik | Yığın, bayt | Tetikleme |
|---|---:|---:|---:|---|
| Target | 0 | 5 | 4096 | 50 ms |
| Load 0 | 0 | 7 | 3072 | 40 ms |
| Load 1 | 1 | 7 | 3072 | 40 ms |
| Monitor | 1 | 10 | 4096 | 50 ms |
| Logger | 1 | 6 | 6144 | FIFO |
| Manager | 1 | 9 | 6144 | Komut veya 5 ms zaman aşımı |

Başlatma hatası veya görev girişinde yanlış çekirdek saptanması yürütmeyi durdurur. Yük, hedefi kesebilir. İzleme ve kontrol kısa süreli öncelik alır. Logger dolu kuyrukta hedefi bekletmez. Yalnız ölçüm bittikten sonra son sayaçların sıralı teslimi için beklenebilir.

## Zamanlama

Açılışta yük üreticileri etkinleşmeden altı hesaplama geçişi çalışır. İlk beş geçiş tamsayı döngü sayısını 5 ms hedefine ölçekler. Son süre ve iterasyon sayısı metadata'ya girer. Sonuç volatile alana yazılır. Her görev sabit sayıda iterasyon yürütür.

İlk release, deney başlangıcı ve ısınmanın toplamıdır. Sonrakiler ilk zamana örnek numarası × periyot eklenerek hesaplanır. 1 kHz tick ile bekleme sonrasında monoton saat yeniden kontrol edilir. 1 µs kayıt çözünürlüğü, uyandırmanın 1 µs hassasiyetle planlanabildiği anlamına gelmez.

Bir önceki çevrim gecikirse bir periyotluk backlog'a izin verilir. Daha eski release'ler sayaç ve örnek numarası artırılarak atlanır. Kuyruk taşması ayrı sayılır. Hiç çalışmamış çevrime etiket verilmez.

## Yük üretimi

40 ms çerçeve, 50 ms görevle farklı fazlarda kesişir. Süre bütçesi çerçeve başlangıcına bağlanır. Aktif bölüm gerçek tamsayı hesabı, kalan bölüm bloklu beklemedir. Geç uyanış ve kesmeler gerçekleşen yükü düşürebilir. Her 25. çerçevede üst sınır %70 olur. Bu düzenleme %90 yük ve hedef görevin doygunluk oluşturabileceği durumda idle'a zaman bırakmayı amaçlar. Her iki çekirdekte idle watchdog açık kalır.

Profil kodları sırasıyla sabit, 11 basamaklı doğrusal artış, dört saniyelik adım, 50 çerçevede beş çerçeve burst, çekirdek ve saniyeye göre seed ile belirlenen rastgele yük ve üçgen periyodik yüktür. Dinamik profilde JSON yüzdesi tepe değeridir. Isınma boyunca arka plan yükleri çalışır.

## CPU ölçümü

ESP-IDF 5.3.3 kaynaklarında `freertos/FreeRTOS-Kernel/tasks.c` bağlam geçişinde sayaç günceller. `freertos/esp_additions/freertos_tasks_c_additions.h` içindeki `ulTaskGetIdleRunTimeCounterForCore` birikmiş idle süresini verir. Çalışmaya devam eden idle görevinin son aralığını hesaba katabilmek için Core 0'da kısa bir IPC geri çağrısı çalışır. Monitor ardından Core 1'i okur.

Her çekirdekte `CPU = 100 × (1 − Δidle_us / Δduvar_us)`. Pencereler art arda okunduğu için iki ayrı başlangıç ve bitiş saklanır. Toplam iki yüzdenin ortalaması, fark mutlak farktır. Sayaç kaynağı ESP Timer, çözünürlük 1 µs, çalışma zamanı türü 64 bittir. 32 bit mikrosaniye sayacının yaklaşık 71,6 dakikadaki sarımı bu ayarla önlenir. Geri giden sayaç, geçersiz süre veya pencereden büyük idle farkı geçersiz işaretlenir.

IPC, sayaç okuma ve hesaplamanın geçen süresi `monitor_elapsed_us` alanındadır. Kesme süresi, cihaz görevleri, sayaç maliyeti, örnekleme kayması ve aynı pencerenin yeniden kullanılması sonuçları etkileyebilir. Bu alan hedef görev üzerindeki toplam müdahaleyi tek başına ölçmez. A/B planı deney belgesindedir.
