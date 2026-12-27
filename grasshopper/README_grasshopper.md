# Grasshopper tanımı: `IE416_v8_kilif.gh`

Rhino 8 (Python 3 bileşenleri) gerekir. Kulak taraması, büyük kancalı SONNET 2, kulak kalıp bloğu ve
kodun tamamı dosyanın içinde gömülü; dosyayı açmanız yeterli.

![Grasshopper tanımı](../gorseller/grasshopper_tanim.jpg)

## Bileşenler (soldan sağa)

| Bileşen | Ne yapar | Süre |
|---|---|---|
| **V8 0 KOD** | Kılıf kodunun tamamını (kilif_uret, kilif_besik, kulak_yolu, kilif_eyer, gh_kopru, v8_akis) içinde taşır, diğer bileşenler buradan okur | anında |
| **V8 1 YERLESTIR** | Büyük kancalı cihazı kulaktaki yerine koyar (`konum` = 4x4 matris, mm) | anında |
| **V8 2 KILIF URET** | v8 kılıfını üretir. Ayarlar: `pitch` 0,35, `duvar` 1,8, `bosluk` 0,2, `cilt_payi` 0,3 mm | 1-2 dk |
| **V8 3 KALINLASTIR** | İnce boyunları bulup kalınlaştırır, cihaz yuvasına dokunmaz. `nokta_1`, `nokta_2` boşsa yerleri kendisi bulur | yaklaşık 1 dk |
| **V8 4 BASKI + STL** | Kılıfı en az destek isteyen yöne çevirir, `kaydet` True ise **"STL dosyasi"** yoluna yazar | anında |

Aynı girdilerle tekrar hesaplamaz (sonuç Rhino oturumunda saklanır), ayar değişince yeniden hesaplar.

## Notlar

- **"STL dosyasi"** kutusundaki yol tanımın kurulduğu bilgisayara ait. Kendi klasörünüzle değiştirin;
  klasör yoksa bileşen "Klasor yok" yazar.
- İlk çalıştırmada Rhino `# r:` satırındaki paketleri kurar; internet gerekir ve birkaç dakika sürebilir.
- Başka bir kulak ya da cihaz için: Rhino'da yeni meshi ilgili girdiye (tarama / cihaz / blok) bağlayın
  ve `konum` matrisini yeni yerleşime göre girin.
- `bilesenler/` klasöründeki .py dosyaları bileşenlerin içindeki kodun kopyasıdır, okumak içindir.
