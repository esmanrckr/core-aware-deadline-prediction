# Veri sözlüğü ve seri protokol

Her oturum `Sxx_UUID.csv`, `.json` ve `.log` üçlüsüdür. CSV, cihazdan gelen doğrulanmış satırları özgün sayı gösterimiyle saklar. Geçersiz satırın ham bayt gösterimi ve ret nedeni log'a yazılır. JSON içinde host UTC sınırları, port, profil, süre, seed, karttan dönen parametreler, kalibrasyon, firmware sürümü ve ELF öneki, bitiş sayaçları ve bütünlük bayrağı bulunur.

## Satır sözleşmesi

Alan sırasının kaynağı `python/validate_data.py` içindeki `HEADER` sabitidir. Zamanlar kart açılışından itibaren mikrosaniye cinsindedir. Ondalık ayırıcı noktadır.

| Alan | Tanım |
|---|---|
| session_id, scenario_id | 32 haneli UUID ve S00–S12 |
| sample_id, task_id, core_id | Sıfır tabanlı planlı çevrim numarası, target, 0 |
| release_time_us, start_time_us, finish_time_us | Planlanan bırakma, hesaplama başlangıcı ve bitişi |
| period_us, deadline_us, absolute_deadline_us | Periyot P, bağıl sınır D, release + D |
| response_time_us, start_delay_us | finish − release, start − release |
| execution_elapsed_us | finish − start. Kesintiler ve araya giren görevler dahildir. |
| jitter_us | start(i) − önceki yürütülen start − P. İlk çevrimde sıfır. Boşlukta yeniden hesaplanmaz. |
| deadline_margin_us, deadline_miss | Mutlak sınır − finish, yalnız negatif marjda 1 |
| overrun, backlog | finish > release + P göstergesi, başlangıçta tamamlanan gecikme periyodu sayısı |
| cpu0_usage_percent, cpu1_usage_percent | Çekirdeklerin ölçülen kullanım yüzdeleri |
| total_cpu_usage_percent, core_load_difference_percent | Aritmetik ortalama ve mutlak fark |
| cpu_measurement_start_us, cpu_measurement_end_us | Core 0 pencere başlangıcı ve bitişi |
| cpu1_measurement_start_us, cpu1_measurement_end_us | Core 1 pencere başlangıcı ve bitişi |
| feature_available_time_us | Zamanlama ve son yayımlanmış CPU penceresi hedef görevde birleştirildiği an |
| cpu_valid, monitor_elapsed_us | 0 ise dört CPU alanı −1. İzleme ölçümünün geçen süresi. |
| load0_command_percent, load1_command_percent | Planlı release anındaki yük komutları, koruma sınırı dahil |
| lost_releases, queue_drops | Oturum başından bu satıra kadar atlanan release ve kuyruğa alınamayan kayıt sayıları |
| crc32 | Son virgülden önceki ASCII içeriğin sekiz haneli küçük harfli CRC32 değeri |

## Pilot özetinin okunması

`python/pilot_summary.py` her oturuma bir satır ayırır. Oranlardan `miss_rate` ve `cpu_coverage` 0–1 aralığındadır. Çekirdek kullanım ortalamaları yüzde cinsindendir.

- `cpu_unique` farklı CPU pencere çiftlerinin sayısıdır. `cpu_repeated` aynı çiftin ek kullanımlarını sayar. `cpu_coverage` ilk ve son gözlenen pencere arasındaki sürenin tekil pencerelerle kapsanan kısmını iki çekirdek için hesaplayıp küçüğünü verir. Seri aktarım kaybı ayrı tutulur.
- `near_deadline_50us` mutlak marjı 50 µs veya daha az olan tüm çevrimleri sayar. Bu tanısal sınır etiketi değiştirmez.
- `eligible` geçmişin sonraki start öncesi hazır olduğu pencere sayısıdır. Bu pencereler içinde `before_release` ve `before_deadline` sırasıyla planlanan release ve mutlak deadline öncesindeki fırsatları sayar. `min_deadline_lead_us` en küçük deadline farkıdır ve negatif olabilir. Bunlar model çıkarımı veya seri aktarım süresi eklenmeden hesaplanır.

## Komutlar

0.2.0 sürümünde PING yanıtı `#READY,2` olur. Aşağıdaki ilk sürüm biçimine ek olarak START sonuna sırasıyla sınır kaydırma genliği (0–9 ms) ve izleme bayrağı (0/1) gelir. BEGIN sonunda genlik ve örnekleme ön süresi (µs) vardır. END sonunda Core 0 ve Core 1 için başlangıç, bitiş ve idle farkı (µs) üçlüleri ile CRC32 yer alır. İzlemesiz kontrol oturumlarında üçlüler sıfır, CPU değerleri −1 olur. Bu oturumlar sadece zamanlama karşılaştırması içindir.

Satırları LF sonlandırır. `PING` için boşta `#READY,1`, meşgulken `#BUSY` döner. `STOP` yeni çevrimleri durdurur ve kuyruk boşalır. Toplayıcı UUID'yi üretir.

```text
START <uuid> <senaryo_no> <saniye> <ısınma_s> <yük0> <yük1> <mod0> <mod1> <seed>
#BEGIN,<uuid>,<senaryo>,<P>,<D>,<iterasyon>,<kalibrasyon_us>,<epoch_us>,<sürüm>,<idf>,<çerçeve_us>,<izleme_ms>,<izleme_açık>,<komut_crc>,<elf_öneki>
<CSV başlığı ve satırlar>
#END,<uuid>,<işlenen_planlı_çevrim>,<atlanan>,<kuyruk_kaybı>,<iletim_hatası>
```

Toplam kayıp, beklenen çevrim sayısı ile geçerli satır sayısı farkıdır. Kuyruk veya release kaybını bu farka tekrar eklemeyin. Erken kesmede henüz çalıştırılmayan bölüm de eksik sayılır. Başlangıç alınamamışsa beklenen sayı bilinmez. Oturum tamamlanmış olsa da `invalid_cpu` ayrıca incelenmelidir. Varsayılan model girdilerine kimlik, komut, seed ve hata sayaçları dahil edilmeyecek.
