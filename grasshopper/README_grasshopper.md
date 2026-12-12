# Kılıf akışı: Rhino 8 + Grasshopper (Python 3 bileşenleri)

Python akışı Grasshopper'da 3 Python 3 bileşenine bölündü. Tarama ve cihaz doğrudan Rhino'dan referans alınıyor, kılıf viewport'ta mesh olarak görünüyor. Parametreleri slider'la değiştirip sonucu hemen görebiliyorsunuz.

```
[Mesh: tarama] ──┬──────────────────────────────┐
[Mesh: cihaz] ───┤                              │
[Vector: yön]* ──┤ KILIF 1 HİZALA ── hizali_cihaz ┤
[Points ×2]* ────┘                ── yon_n ───────┤ KILIF 2 ÜRET ── kilif ── KILIF 3 BASKI YÖNÜ + STL
                        [slider'lar, calistir] ───┘                rapor
* isteğe bağlı
```

## Gereksinimler

- **Rhino 8** gerekiyor. Rhino 7'deki IronPython, numpy ve scipy'yi çalıştıramıyor.
- İlk çalıştırmada internet bağlantısı olmalı. Her betiğin başındaki `# r: numpy, scipy, trimesh, ...` satırı paketleri Rhino'nun kendi Python'una otomatik kuruyor. Bu ilk seferde birkaç dakika sürebilir.

## Kurulum (bir kez, yaklaşık 10 dakika)

1. Repoyu klonlayın veya indirin. `grasshopper/` klasöründeki `gh_kopru.py` ile kökteki `kilif_uret.py` aynı klasörde olmalı: `kilif_uret.py`yi `grasshopper/` içine kopyalayın ya da `klasor` girdisine repo kökünü verip `gh_kopru.py`yi köke kopyalayın. Kolay yol: `python3 grasshopper/hazirla.py` ikisini `grasshopper/` içinde toplar.
2. Grasshopper'ı açın. **Maths › Script › Script** bileşenini 3 kez yerleştirin.
3. Her birine çift tıklayın, dili **Python 3** seçin ve sırayla `gh_1_hizala.py`, `gh_2_kilif.py`, `gh_3_disa_aktar.py` içeriğini yapıştırın.
4. Girdi ve çıktıları her betiğin başındaki tabloya göre ekleyin. Bunun için bileşeni zoom'layıp **+** ile ekleyin, sonra sağ tıklayarak adı, **Type hint**'i (Mesh, Vector3d, Point3d, float, bool, str) ve listelerde **List Access**'i ayarlayın. Adlar tablodakiyle birebir aynı olmalı.
5. Bağlantılar:
   - `klasor`: Panel'e klasör yolunu yazıp üç bileşene de bağlayın.
   - `tarama` / `cihaz`: Mesh parametresine sağ tıklayıp **Set one Mesh** ile Rhino'dan seçin.
   - KILIF 1'in `hizali_cihaz` ve `yon_n` çıktılarını KILIF 2'ye bağlayın.
   - KILIF 2'ye bir **Boolean Toggle** (`calistir`) ve isteğe bağlı slider'lar bağlayın.
   - KILIF 2'nin `kilif` çıktısını KILIF 3'e bağlayın. KILIF 3'e **File Path** (`dosya`) ve **Button** (`kaydet`) ekleyin.

## Kullanım

- **Veriyi Rhino'ya alma:** Rhino 8 SolidWorks dosyalarını doğrudan içe aktarabiliyor (*Import › .sldprt/.sldasm*). Tarama SolidWorks'te graphics body olarak duruyorsa içe gelmeyebilir. Öyle olursa SolidWorks'ten STL alıp onu import edin. Belge biriminin mm olmasına gerek yok, dönüşümü bileşenler yapıyor.
- **Hizalama:**
  - Cihaz montajda zaten doğru yerdeyse nokta vermeyin.
  - Yeni bir taramada cihaz başka yerdeyse, cihaz üzerinde 3–4 nokta ve taramada aynı sırayla karşılık gelen noktaları seçip `cihaz_nokta` / `tarama_nokta` girdilerine verin. Noktaları *Set multiple Points* ile, mesh'e Osnap › Point/Vertex açıkken seçebilirsiniz. Hizalama hatası `bilgi` çıktısında RMS olarak görünür.
  - `yon` girdisini boş bırakırsanız temas yönü otomatik tahmin edilir. Kesin sonuç için cihazdan cilde doğru bir vektör verin (Vector 2Pt ile iki nokta arasından).
- **Kılıf üretme:**
  - Hızlı denemelerde `pitch` = 0.4 kullanın (yaklaşık 10–20 sn). Son çıktı için 0.2–0.25 uygun (30–90 sn).
  - `calistir` True olduğunda hesap yapılıyor. Sonuç önbelleğe alındığı için parametre değişmedikçe yeniden hesaplanmıyor. Slider'ları oynatırken `calistir`'ı False tutun.
- **Baskı:** KILIF 3, kılıfı en az destek gerektiren yöne çevirip tablaya (z=0) oturtuyor. `kaydet` butonu STL yazıyor.

## Test durumu

Rhino bu ortamda bulunmadığı için bileşenleri sahte bir Rhino API'siyle uçtan uca test ettim. Hizala, Üret (önbellek dahil) ve STL yazma adımları komut satırı sürümüyle aynı sonucu verdi: 3027 mm³, watertight, yuva boşluğu 0.20 mm. Gerçek Rhino'da ilk çalıştırmada paket kurulumu veya girdi tipleriyle ilgili bir hata çıkarsa hata mesajını iletin.
