# IE416 – Koklear implant için kişiye özel kılıf (büyük kancalı SONNET 2 + v8 kılıf)

BTE tipi koklear implant işlemcisi (SONNET 2 tasarımı) ile kullanıcının kulak arkası arasına oturan,
cihazı tutan, 3D tarama + CAD + eklemeli imalatla üretilen ergonomik kılıf.

**Final tasarım:** kancası büyütülmüş SONNET 2 (kanca 6 mm öne alındı, genişlik 43 mm) ve ona göre
üretilen, ince yerleri kalınlaştırılmış **v8 kılıf**. Bütün akış tek bir Grasshopper tanımında:
[`grasshopper/IE416_v8_kilif.gh`](grasshopper/IE416_v8_kilif.gh).

![Rhino görünümü](gorseller/rhino_gorunum.jpg)

## Sonuç

| | v8 kılıf (final) |
|---|---|
| Baskı dosyası | [`sonuc/v8_kilif_baski.stl`](sonuc/v8_kilif_baski.stl) (baskı yönüne çevrilmiş) |
| Hacim / kütle | 1375 mm³, PLA ile yaklaşık 1,7 g |
| Ölçü | 21,9 × 31,1 × 33,1 mm |
| Mesh | su geçirmez, tek parça |

![v8 kılıf kulakta](gorseller/v8_kalin_kulakta.png)

### Oturma testi (hesap, fiziksel deneme yapılmadı)

Kulak taraması üzerinde cihaz + kılıf için günlük 7 duruşta (dik, öne 45°, arkaya 45°, dışarı 45°,
yan yatış, sırtüstü, ters) kayma ve düşme hesaplandı. Sürtünme katsayısı μ = 0,15 (kaygan, en kötü durum):

| | Günlük 7 duruşta yerinde kalma | En fazla kayma |
|---|---|---|
| **v8 kılıf (final)** | **7 / 7** | yaklaşık 2 mm (ters duruşta 1,9 mm) |
| v2 kılıf | 1 / 7 | düşüyor |
| Kılıfsız | 1 / 7 | düşüyor |

Sert sarsıntılar: 2g dışarı darbede v8 yerinde kalıyor (1,6 mm). 3g **arkaya** ani sarsıntıda μ = 0,15'te
düşebiliyor, μ = 0,3'te yerinde kalıyor; 3g yukarı darbede oynuyor ama düşmüyor (en fazla 4,2 mm).
Satır satır sonuçlar: [`sonuc/oturma_testi_v8.json`](sonuc/oturma_testi_v8.json),
v2 karşılaştırması: [`sonuc/oturma_testi_v8_v2_karsilastirma.json`](sonuc/oturma_testi_v8_v2_karsilastirma.json).

Bunlar bilgisayar hesabıdır; kılıf henüz basılıp kulakta denenmedi.

## Depoda ne var

```
grasshopper/IE416_v8_kilif.gh     Final tanım: tarama, cihaz, kulak kalıp bloğu ve kodun tamamı içinde
grasshopper/bilesenler/           Tanımdaki 4 Python bileşeninin kodu (okumak için)
grasshopper/README_grasshopper.md Tanımın nasıl çalıştırılacağı
kod/                              Tanımın içindeki kodun aynısı, ayrı .py dosyaları olarak
cihaz/SONNET2_buyuk_kanca.STL/.STEP  Büyük kancalı cihaz modeli
sonuc/                            v8 baskı STL'i ve oturma testi sonuçları
gorseller/                        Rhino, Grasshopper ve kulakta görünüm resimleri
```

## Nasıl çalıştırılır (Rhino 8)

1. Rhino 8'i açın, `Grasshopper` yazın, `grasshopper/IE416_v8_kilif.gh` dosyasını açın.
   Tarama, cihaz ve kod dosyanın içinde; başka dosya gerekmez. İlk açılışta Rhino gerekli Python
   paketlerini (numpy, scipy, trimesh, scikit-image, networkx, manifold3d) kendisi kurar.
2. Hesap toplam yaklaşık 3 dakika sürer (kılıf üretimi 1-2 dk, kalınlaştırma yaklaşık 1 dk).
3. STL yazmak için **"STL dosyasi"** kutusundaki yolu kendi bilgisayarınızdaki bir klasörle değiştirin
   (dosyadaki yol, tanımın kurulduğu bilgisayara aittir) ve `kaydet` değerini True yapın.

Ayrıntı: [`grasshopper/README_grasshopper.md`](grasshopper/README_grasshopper.md).

### Rhino olmadan (Python)

```bash
pip install -r requirements.txt
cd kod
python3 kilif_eyer.py --scan kulak.stl --device cihaz.stl --block kulak_kalip.stl --out cikti/
python3 oturma_testi.py --scan kulak.stl --ref cihaz.stl --out cikti/
```

`kilif_eyer.py` varsayılan ayarlarla v8 kılıfını üretir. İnce yerleri kalınlaştırma ve baskı yönü
`v8_akis.py` içinde (`kalinlastir`, `baski`). Kulak kalıp bloğu SolidWorks'ten geldiği için depoda ayrı
dosya olarak yok; .gh dosyasının içinde gömülü.

## Tasarım geçmişi

- **İlk kılıf (offset):** cihazın etrafına sabit kalınlıkta kabuk. Kulakta tutunma zayıftı.
- **v2:** cilde oturan köprü + cihazı saran kabuk. Hesapta günlük 7 duruşun yalnız 1'inde yerinde kalıyor.
- **v3 – v7:** kulak kalıp bloğundan eyer, esnek tırnaklar, saran kollar, kısa kollar denendi.
- **v8:** arka kol kaldırıldı, kısa ön kol + dil. Önce eski cihazla, sonra büyük kancalı cihazla üretildi;
  ince boyunları kalınlaştırılmış hali final tasarım.
- **Cihaz:** SONNET 2 SolidWorks'te çizime göre baştan çizildi, sonra kanca kulağa uyması için büyütüldü.

![Büyük kancalı cihaz](gorseller/gorunumler_buyuk_kanca.png)
