# Sınırlılıklar

- ESP32-S3 üzerindeki kısa pilotlar cihazın açılışını ve seri ölçüm yolunu doğruladı. Uzun süreli kararlılık, dış referansla CPU ölçüm doğruluğu ve izleme maliyeti için ek deney gerekir.
- IDF kurulumu sürüm sonuna dirty ekliyor. SDK içindeki yerel değişiklikler korunmuştur. Ana deney öncesinde araç zinciri ve firmware sürümü sabitlenmelidir.
- Idle dışı süre sistem görevlerini de içerir. Kesme zamanı çalışmakta olan göreve yazılabilir. İzleme örneklerinin çekirdekler arası zaman farkı, 1 ms tick ve çerçeve fazı ölçümleri etkileyebilir.
- Yük oranları zaman bütçesidir. Koruma çerçevesi yüksek yükte gerçekleşen ortalamayı düşürebilir. Yükün ve hedefin toplamı doygunluğa yaklaşırsa watchdog davranışı pilotta özellikle incelenmelidir.
- Kayıtlar son yayımlanan CPU penceresini kullanır. Pencere birden fazla çevrimde görülebilir. Örneklerden hesaplanan kullanım ortalaması hedef çevrimlerine göre ağırlıklıdır.
- 40 ms yük ve 50 ms hedef periyotları her 200 ms'de yeniden aynı faza gelir. Sabit profilde zamanlama örüntüsü öğrenilebilir. Ana deneyde başlangıç fazı etkisi ve görülmemiş profiller ayrıca denetlenmelidir.
- Birikmiş iş varsa bir görev, kendi mutlak deadline'ından sonra başlayabilir. Özelliklerin başlangıçtan önce hazır olması tek başına pozitif erken uyarı süresini garanti etmez.
- Komut, kayıt ve sıra kontrolleri kayıpları belirlemeye yardımcı olur. Fiziksel kopmada otomatik yeniden bağlanma yoktur. Yeni oturum yeni kimlikle başlar. Cihaz bitiş mesajı gelmezse son kayıpların kesin nedeni bilinmeyebilir.
- Bilgisayarda tahmin, kartta gerçek zamanlı TinyML davranışını doğrulamaz. Tek kart, tek hedef ve ayarlanmış yük profillerinden diğer platformlara doğrudan genelleme yapılamaz.
