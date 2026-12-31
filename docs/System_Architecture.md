# Sistem mimarisi

Bilgisayar UUID, senaryo, süre, ısınma, iki profil ve seed içeren komutu gönderir. Manager komutu sınar ve başlangıç anını kartın monoton saatinde belirler. Yükler ortak zaman ekseninde çalışır.

```text
PC / pySerial <--> Manager (1) ---> oturum kopyası ---> Target (0)
                           |                             |
                           +----> Load (0), Load (1)     |
Monitor (1) <-- IPC (0) --> son tamamlanmış pencere -----+
                                                         |
PC / CSV + JSON + log <--- Logger (1) <--- kayıt kuyruğu-+
```

Oturum ve CPU penceresi kısa kritik bölgelerde kopyalanır. Hedef hesaplama ve seri aktarım kilit dışında kalır. Oturum başlangıçları ve bitiş onayı ayrı kuyruklardan geçer. Son kayıt işareti FIFO sırasını korur. Manager önceki oturumun logger onayını almadan yeni başlangıç kabul etmez.

Kart saati ile bilgisayarın UTC saati bağımsızdır. Süreler ve özellik erişimi kart saatinden, kayıt başlangıcı ve bitişi bilgisayardan gelir. Bilgisayarda eğitim gelecekteki ayrı aşamadır. TinyML, görev göçü ve kesin çizelgelenebilirlik garantisi kapsam dışıdır.
