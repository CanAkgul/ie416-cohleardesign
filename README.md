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
| Baskı dosyası | [`sonuc/v8_kilif_baski.stl`](sonuc/v8_kilif_baski.stl): basılan ve raporda anlatılan kılıf |
| Hacim / kütle | 1381 mm³, katı PLA ile 1,71 g |
| Ölçü (takılı yönde) | 34,1 × 32,4 × 15,2 mm |
| Oturma boşluğu | ortanca 0,33 mm (hedef 0,2 ± 0,1 mm, biraz üstünde) |
| Mesh | su geçirmez, tek parça |

![v8 kılıf kulakta](gorseller/v8_kalin_kulakta.png)

### Oturma testi (hesap)

v2 ve v8, büyük kancalı cihaz için kulakta **aynı konumda** üretildi ve aynı şekilde test edildi.
Kulak taraması üzerinde cihaz + kılıf için günlük 7 duruşta (dik, öne 45°, arkaya 45°, dışarı 45°,
yan yatış, sırtüstü, ters) kayma ve düşme hesaplandı. μ sürtünme katsayısı; 0,15 kaygan deri (kötü durum).

| | v2 | v8 (final) |
|---|---|---|
| Hacim / PLA kütlesi | 1455 mm³ / 1,80 g | 1381 mm³ / 1,71 g |
| Günlük 7 duruş, μ = 0,30 | 6 / 7 | **7 / 7** |
| Günlük 7 duruş, μ = 0,15 | 2–4 / 7 (örneklemeye göre) | **7 / 7** |
| En zayıf duruş | sırtüstü (düşüyor) | ters (en fazla 1,9 mm) |

Kılıfsız cihaz μ = 0,15'te 7 duruşun yalnız 1'inde yerinde kalıyor.

Sert sarsıntılar: 2g dışarı darbede v8 yerinde kalıyor. 3g **arkaya** ani sarsıntıda μ = 0,15'te
düşüyor, μ = 0,30'da kalıyor; 3g yukarı darbede oynuyor. Bu yüzden spor için uygun gösterilmemeli.

Sonuç kılıfın üretildiği konuma bağlı: kılıflar biraz farklı ikinci bir konum için üretildiğinde
μ = 0,15'te v8 7'de 3, v2 7'de 1 geçti. Bir kez üretilmiş v8 ise küçük takma hatalarını tolere ediyor
(1 mm kaydırma ve 4° döndürme, 8 yönde: 7 duruşun hepsi geçti).

Dosyalar:
- [`sonuc/oturma_testi_v8.json`](sonuc/oturma_testi_v8.json): final v8, satır satır
- [`sonuc/v2_ayni_konum/`](sonuc/v2_ayni_konum/): aynı konumda v2 kılıfı ve 4 örneklemenin test çıktıları
- [`sonuc/oturma_testi_ikinci_konum.json`](sonuc/oturma_testi_ikinci_konum.json): ikinci konumdaki v2 ve v8

### Baskı

| | Kullanılan |
|---|---|
| Yazıcı | Bambu Lab A2L, 0,4 mm nozul (cihaz maketi Bambu Lab A1'de) |
| Malzeme | Porima PLA Premium 1,75 mm (maket: Porima Tough PLA) |
| Profil | Bambu Studio "0.20mm Standard": 0,20 mm katman, 2 duvar, %15 grid dolgu |
| Destek | ağaç (otomatik), 30° eşik, raft ve brim yok |
| Baskı yönü | kafa tarafı yukarı (CAD −Z'ye yakın): tırnak ve ön kollar katman düzlemine yakın |
| Süre / filament | 26 dk / 2 g (yazıcı ekranı, destek dahil) |
| Son işlem | destekler pense ile alındı, zımparalanmadı |

### Kumpas ölçümü (her ölçü tek okuma)

| Ölçü | CAD (mm) | Ölçülen (mm) | Fark (mm) |
|---|---|---|---|
| Kılıf: tırnaktan ön kol ucuna boy | 34,1 | 34,80 | +0,70 |
| Kılıf: tırnaktan arka plakaya yükseklik | 32,4 | 32,33 | −0,07 |
| Kılıf: dış taraftan kafa tarafına derinlik | 15,2 | 15,28 | +0,08 |
| Maket: kanca dahil genişlik | 43,0 | 42,66 | −0,34 |
| Maket: yükseklik | 51,4 | 51,47 | +0,07 |
| Maket: gövde kalınlığı | 9,3 | 9,46 | +0,16 |

6 ölçünün 4'ü ±0,2 mm hedefinin içinde.

### Deneme (tek kişi, tek deneme)

Gerçek cihazla değil, basılmış büyük kancalı maketle (yaklaşık 4 g) yapıldı. Deneyen, kulağı taranan
grup üyesi; hangi parçayı taktığını biliyordu. Sonuçlar bir kişinin izlenimidir.

- Kılıflı haliyle 7 duruşun hepsinde (dik, öne, arkaya, yana eğik, yan yatış, sırtüstü, ters) kulakta kaldı.
  Kayma ve açı ölçülmedi.
- Kulakta hafif gevşek hissettirdi ve çok sert sallamada düştü (hesaptaki 3g arkaya sarsıntıyla aynı yönde).
- Kılıfsız makete göre daha az baskı hissedildi. Yaklaşık 15 dakika takıldıktan sonra kızarıklık yoktu.
- Konfor puanı 7 üzerinden 6 (kılıfsız maket 5).
- Maket 10 kez takılıp çıkarıldı, oturma gevşemedi; kılıfta çatlak yok.
- Değiştirilmemiş SONNET 2 maketi bu kulağa hiç oturmadı; büyük kancalı maket oturdu.

Kılıf gerçek bir SONNET 2 için değil, grubun önerdiği büyük kancalı şekil için üretildi. Büyük kanca bir
MED-EL ürünü değildir.

## Depoda ne var

```
grasshopper/IE416_v8_kilif.gh     Final tanım: tarama, cihaz, kulak kalıp bloğu ve kodun tamamı içinde
grasshopper/bilesenler/           Tanımdaki 4 Python bileşeninin kodu (okumak için)
grasshopper/README_grasshopper.md Tanımın nasıl çalıştırılacağı
kod/                              Tanımın içindeki kodun aynısı, ayrı .py dosyaları olarak
cihaz/SONNET2_buyuk_kanca.STL/.STEP  Büyük kancalı cihaz modeli (STL tek parça, maket olarak basılan)
cihaz/SONNET2_orijinal_karsilastirma.stl  Değiştirilmemiş SONNET 2, yalnız boyut karşılaştırması için
sonuc/                            Basılan v8 STL'i ve oturma testi sonuçları
gorseller/                        Rhino, Grasshopper ve kulakta görünüm resimleri
```

## Nasıl çalıştırılır (Rhino 8)

1. Rhino 8'i açın, `Grasshopper` yazın, `grasshopper/IE416_v8_kilif.gh` dosyasını açın.
   Tarama, cihaz ve kod dosyanın içinde; başka dosya gerekmez. İlk açılışta Rhino gerekli Python
   paketlerini (numpy, scipy, trimesh, scikit-image, networkx, manifold3d) kendisi kurar.
2. Hesap toplam yaklaşık 3 dakika sürer (kılıf üretimi 1-2 dk, kalınlaştırma yaklaşık 1 dk).
3. STL yazmak için **"STL dosyasi"** kutusundaki yolu kendi bilgisayarınızdaki bir klasörle değiştirin
   (dosyadaki yol, tanımın kurulduğu bilgisayara aittir) ve `kaydet` değerini True yapın.
   Grasshopper çıktısı (1375 mm³) Python çıktısından ortalama 0,01 mm, yüzeyin %99'unda 0,1 mm'den az farklı.
   Basılan dosya Python çıktısıdır (`sonuc/v8_kilif_baski.stl`).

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
- **v2:** cihazın iç eğrisini izleyen, iki çift tırnaklı beşik. Cihazı iyi tutuyor ama devrilmeye karşı ön kolu ve dili yok; sırtüstü yatarken düşüyor.
- **v3 – v7:** kulak kalıp bloğundan eyer, esnek tırnaklar, saran kollar, kısa kollar denendi.
- **v8:** arka kol kaldırıldı, kısa ön kol + dil. Önce eski cihazla, sonra büyük kancalı cihazla üretildi;
  ince boyunları kalınlaştırılmış hali final tasarım.
- **Cihaz:** SONNET 2 SolidWorks'te çizime göre baştan çizildi, sonra kanca kulağa uyması için büyütüldü.

![Büyük kancalı cihaz](gorseller/gorunumler_buyuk_kanca.png)
