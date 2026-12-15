# Local FormCheck

Yerel bir HTML dosyasındaki yaygın form etiketleme ve erişilebilir ad sorunlarını bulan küçük bir Python komut satırı aracı.

## Güvenli kapsam

- Yalnızca verdiğiniz yerel HTML dosyasını okur.
- Tarayıcı açmaz, ağa bağlanmaz, giriş yapmaz ve hiçbir formu doldurup göndermez.
- Form içeriğini kaydetmez.
- Kontrol edilenler: yinelenen ID'ler, bozuk label hedefleri, etiketsiz alanlar, eksik aria-labelledby hedefleri ve adı olmayan butonlar.

Bu depo daha önce üçüncü taraf bir panelde otomatik işlem denemesi içeren bir betik barındırıyordu. Bu otomasyon kaldırıldı ve proje yerel, salt-okunur bir HTML denetleyicisi olarak yeniden düzenlendi. Bu araç eski otomasyonu sürdürmez.

## Kullanım

Python 3.11 veya üzeri gerekir. Harici paket yüklemeniz gerekmez.

Örnek dosyayı denetleyin:

    python main.py

Başka bir yerel dosyayı denetleyin:

    python main.py ./page.html

Hata bulunmazsa çıkış kodu 0, bulgu varsa 1 olur. Örnek bulgular için examples/needs_review.html dosyasını kullanabilirsiniz.

## English

Local FormCheck is a read-only command-line checker for common form-label and accessible-name issues in a local HTML file. It does not open a browser, make network requests, log in, fill forms, or submit data. It uses only Python 3.11+ standard library.


