# Deney yöntemi

## Pilot

İlk kontrol S00, 10 saniye. Devam koşulu kartın doğru firmware ile çalışması, sayaç ve zaman denetimlerinin geçmesi ve seri akışın eksiksiz olmasıdır. Aşağıdaki grupları ısınma ve ara bekleme süreleri sabitken tekrarlayın.

| Senaryo | Amaç |
|---|---|
| S00, S01 | Yüksüz ve düşük yükte kalibrasyon ve temel zamanlama |
| S02, S03, S04 | %50/%50, %80/%20, %20/%80 nominal hedeflerde benzer ölçülmüş toplam kullanım |
| S05, S06 | İki çekirdekte %70 ve %90 ile doygunluk, watchdog ve kayıplar |
| S07, S08 | Tek çekirdekte artış, diğerinde %40 |
| S09 | Periyodik ve basamaklı yük |
| S10, S11 | Tek çekirdekte burst, diğerinde %40 |
| S12 | Bağımsız kontrollü rastgele yükler |

Varsayılan pilot dizisi S01, S09 ve S12'yi içermez. S12'yi görülmemiş profil adayı olarak saklayın. Son eğitim seçiminden önce bağımsız profil listesini sabitleyin. Yeni tekrarlar seed değerini bir artırır. Seri sıra etkisini azaltmak için ana deneylerde oturum sırasını dengeli planlayın. Kart, güç kaynağı, saat ayarları, kod sürümü, ortam ve beklemeleri kaydedin.

## Ölçüm denetimi

- Önce arka plan kapalıyken kalibrasyon, elapsed, jitter, periyot ve çekirdek yüklerini kontrol edin. Sonra S03 ve S04 arasında baskın çekirdeğin değişimini ve S07–S11 profillerinin zaman içindeki şeklini inceleyin.
- Ölçülmüş toplam yüklerin oturum ortalamalarını ve dağılımlarını karşılaştırın. Benzerlik toleransını pilot sonunda, ana veriden önce kayda geçirin. Uyuşmazlık varsa konfigürasyon sürümüyle birlikte yükleri değiştirip pilotu tekrarlayın. İhlal sayılarına bakarak test satırı seçmeyin.
- Hiç ihlal yoksa veya tek sınıf baskınsa yük çerçevesi ve görev bütçesinin etkisini pilotta araştırın. Etiketler daima yürütme zamanlarından gelir.
- IPC ve örnekleme etkisi için aynı S00 ve S03 ayarlarını `MONITOR_ENABLED` 1 ve 0 ile yeniden derleyerek karşılaştırın. Her sürümde ayrı oturumlar açın. Yanıt ve başlama gecikmesi dağılımlarını ve p95 değerlerini karşılaştırın. Kapalı durumda CPU alanları geçersizdir. Bu oturumları eğitim dışında tutun. Sayaç altyapısı iki sürümde de açık kaldığından bu karşılaştırma sayaç güncelleme maliyetini ayırmaz.
- Kayıp, bozuk satır, atlanan release, kuyruk dolması, watchdog, reset ve geçersiz CPU pencerelerini oturum bazında raporlayın. Ham veriye müdahale etmeyin.

## Ana deney ve erken tahmin

Pilot ayarlarını dondurduktan sonra 20–50 bin gerçek çevrim hedeflenir. Oturumların tamamını aynı kümede tutun. Profil bazlı genelleme kümesi ayrıldıktan sonra kalan bağımsız oturumlar yaklaşık %70/%15/%15 oranında bölünecek. Bölme manifesti eğitimden önce sabitlenecek.

30 kesintisiz geçmiş çevrimde en geç özellik erişimi tahmin fırsatının başlangıcıdır. CPU alanları geçersiz veya dizi kopuksa pencere kullanılmaz. Sonraki start zamanına ulaşılmışsa `late`, daha önceyse `eligible`, planlanan release'ten de önceyse `before_release` sayılır. Bu zamanlar hedef seçimi ve değerlendirme içindir. Girdi yalnızca geçmiş ölçümlerdir. Seri çalışan tek hedefte geç başlayan çevrimlerde bile fırsat görülebilir. Bu yüzden `before_deadline` ile pozitif uyarı fırsatı ayrıca sayılır. Başlangıç öncesi fakat deadline sonrasındaki çevrimleri sonuçlardan sessizce çıkarmayın.

İlk [pilot verileri](Pilot_Results.md) ana deneyden ayrı tutulur. S02–S04 ortalamalarını incelerken aynı CPU penceresini paylaşan kayıtların oranı da kontrol edilir. Karşılaştırma için yalnız hedef görev kayıtlarının ortalamasına güvenmek yerine ana deneyde eşit süreli bağımsız CPU pencereleriyle ek kontrol planlanır.
