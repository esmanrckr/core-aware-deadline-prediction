# Ana deney · main01

ESP32-S3 revizyon 0.2, COM4, firmware 0.2.0. Plan `configs/main.json` ve `configs/experiments.json` ile oluşturuldu. Çalıştırma sırasında `data/raw/main01/plan.json` içine kaydedildi. Her ölçüm 2 s ısınma sonrasında 15 s, yani 300 çevrim sürdü. Oturumlar arasında 1 s beklendi. 40 ms'lik yük çerçevesinin sınırları ±9 ms kaydırıldı. 50 ms periyot, 25 ms deadline ve yaklaşık 5 ms hesaplama hedefi korundu.

İlk dört S02 kontrolünde iki seed ile izleme sırası ters çevrildi. Seed 6301 için açık ve kapalı ihlal sayıları 38 ve 32, ortalama yanıt farkı +484 µs. Seed 6302 için sayılar 37 ve 37, fark −216 µs. Etkinin yönü tutarlı olmadığı için bu farklar sabit bir ölçüm maliyeti olarak çıkarılmadı. Kontrollerin tamamı öğrenme dışında kaldı. İzlemesiz 600 kayıtta CPU alanları tasarım gereği geçersizdir.

Diğer 76 oturumun sırası 2718 ile karıştırıldı. Her ana seed için S00, S02–S08, S10 ve S11 işlendi. S02–S04'te aynı seed ve aynı yük çerçevesi dizisi kullanıldı. Kesintisiz sayaçlardan toplam CPU ortalamasının senaryolar arasındaki en büyük farkı her seed için 2 yüzde puanın altında kaldı. Bu kontrol dağılımların eşitliğini kanıtlamaz.

| Küme | Oturum | Kayıt | Aday pencere | Pozitif zaman fırsatı |
|---|---:|---:|---:|---:|
| Eğitim | 50 | 15000 | 13500 | 13372 |
| Doğrulama | 10 | 3000 | 2700 | 2576 |
| Test | 10 | 3000 | 2700 | 2692 |
| S09 ve S12 genelleme | 6 | 1800 | 1620 | 1620 |

İlk 30 satır geçmiş sağlar. Bir pencere t+1 başlamadan ve mutlak deadline dolmadan hazır olmalıdır. Geç kalan 260 pencerenin etiketleri ve nedenleri oturum özetinde sayılır. Sınıflandırma ölçütleri uygun pencerelere koşulludur. Model çıkarım ve iletişim gecikmeleri bu zamanlara eklenmedi. Ölçekleyici her eğitim oturumunun son satırı hariç bütün geçmiş satırlarında bir kez öğrenildi. Özellikler ve ağırlıklar `models/main01` altında saklanır.

Birincil F1 eşiği her model için doğrulama F1'ini en yüksek yapan kesimdir. İkinci eşik doğrulama recall değerini en az %85 yapan en yüksek kesimdir. Testte ikinci eşiklerle gerçekleşen recall farkı en fazla 3 yüzde puansa FPR azalması raporlanır. Karşılaştırma bağımsız olarak her iki değerlendirme kümesine uygulanır. PR-AUC trapez integrali ve ortalama kesinlik (AP) ayrı kaydedilir. Çıkarım zamanı, hazır girdilerle CPU üzerinde 100 tek örneğin medyanıdır. Ağırlıklı kayıp ile eğitilen sigmoid çıktıları kalibre edilmiş olasılıklar olarak yorumlanmamalıdır.

Eğitim ve doğrulama farklı seed gruplarıdır. Aynı kartta tek deney dizisi kullanıldı. Ana testte her profil için yalnız bir test oturumu vardır. Örtüşen pencereler bağımsız tekrar sayılamaz. Sonuçlar farklı kart veya firmware sürümlerine genellenemez.
