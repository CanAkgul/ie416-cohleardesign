# Genelleştirilmiş kılıf üretim akışı (IE416 Grup 8)

**Herhangi bir kulak taraması + herhangi bir cihaz modeli → baskıya hazır, cilde oturan, snap-fit kılıf (STL)**

SolidWorks'te elle yapılan montaj/birleştirme işini tek komuta çeviren Python prototipi.
Tarama veya cihaz değiştiğinde yalnızca girdi dosyalarını değiştirip betiği yeniden çalıştırırsınız.

```bash
pip install -r requirements.txt
python3 kilif_uret.py --scan kulak.stl --device islemci.stl --config ornek_ayar.json --out cikti/
```

Çıktılar: `kilif.stl` (baskı için), `hizalanmis_cihaz.stl` (kontrol için), `rapor.json` (ölçümler), `onizleme.png` (3 görünüm + orta kesit).

---

## 1. Neden bu yaklaşım? (seçeneklerin kısa karşılaştırması)

| Seçenek | Artı | Eksi | Karar |
|---|---|---|---|
| **A. SolidWorks'te elle montaj** (şu anki) | Tanıdık, çizim/montaj teslimi kolay | Her yeni tarama/cihaz için baştan; mesh (graphics body) ile boolean ve ofset zor | Teslim için kalsın, üretim için değil |
| **B. SolidWorks parametrik şablon + makro (API/VBA)** | Kurs gereksinimine yakın | Tarama mesh olduğu için NURBS'e çevirme (Scan-to-3D) her seferinde elle; organik yüzeyde boolean sık hata verir | Zor genelleşir |
| **C. Rhino + Grasshopper** | Görsel, parametrik, mesh dostu | Lisans/öğrenme süresi; otomatik test zor | İyi alternatif |
| **D. Python + mesh/voksel (bu prototip)** | Her mesh ile çalışır (açık tarama dahil), boolean hatası olmaz, sonuç her zaman watertight, ölçüm/rapor otomatik, ücretsiz | Çıktı mesh (NURBS değil); çözünürlük voksel boyutuna bağlı | **Önerilen** |

Mesh boolean yerine **mesafe alanı (signed distance) + voksel** kullanılıyor: tarama delikli/açık yüzey olsa bile kılıf her zaman kapalı (watertight) çıkıyor. Kritik iki yüzey (cihaz yuvası ve cilt teması) voksel çözünürlüğünden bağımsız, **tam mesafe** ile hesaplanıyor; bu yüzden 0.2 mm boşluk hedefi testlerde medyan 0.201 mm çıktı.

## 2. Akış

1. **Yükleme ve normalizasyon**: STL/OBJ/PLY; birim otomatik (m/cm → mm), bozuk üçgen temizliği.
2. **Hizalama** (`alignment.mode`):
   - `as_is`: iki dosya zaten aynı koordinatta (SolidWorks montajından ayrı ayrı STL alındıysa en kolayı).
   - `matrix`: 4×4 dönüşüm matrisi.
   - `landmarks`: cihaz ve taramada ≥3 eşleşen nokta (ör. cihazın ön ucu, arka ucu, mikrofon; kulak kökünde karşılık gelen noktalar). Kabsch ile rijit hizalama, RMS hatası raporlanır.
3. **Temas yönü** (`contact_dir`): cihazdan cilde doğru vektör; `"auto"` ise cihazın cilde en yakın bölgesinden tahmin edilir.
4. **Oturtma (settle)**: cihaz temas yönünde kaydırılıp cilde, aralarında taban kalınlığı (boşluk + duvar) kalacak şekilde yerleştirilir. Cilde gömülü başlangıç konumu da düzeltilir.
5. **Kılıf geometrisi** (cihaz-cilt yönü ekseninde voksel ızgara):
   - dış gövde = cihaz + (boşluk + duvar)
   - köprü = dış gövdenin izdüşümü, cihazdan cilde kadar uzatılır → cilde birebir oturan taban
   - oyuk = cihaz + boşluk (tam mesafe)
   - sarma (`wrap`): cihazın yerel kalınlığının bu oranı kadar sarılır; 0.5'in üstü ekvatoru geçtiği için **snap alt-kesiti** oluşur
   - havalandırma: cilt tarafında altıgen dizilimli delikler (cihaz izdüşümünün kenarından uzak)
   - 0.8 mm'den ince kanatlar temizlenir (cilde teğet sivri kenarlar baskıda kırılır, cildi keser)
6. **Yüzey**: SDF + Gauss yumuşatma (kenar yuvarlatma) + marching cubes + Taubin.
7. **Kontroller → `rapor.json`**: watertight, hacim, PLA/TPU/reçine kütlesi, cihaz-yuva boşluğu (min/medyan), min duvar, cilt temas alanı, taramada cilde ulaşmayan bölge oranı, **en az destek gerektiren baskı yönü** (6 eksen için 45° üstü sarkma alanı).

## 3. Parametreler (`ornek_ayar.json`)

| Ad | Varsayılan | Anlamı |
|---|---|---|
| `pitch_mm` | 0.25 | Voksel boyutu. 0.15 daha hassas ama ~4 kat yavaş |
| `clearance_mm` | 0.20 | Cihaz-yuva boşluğu. FDM 0.2–0.3, SLA 0.1–0.15 (önce tolerans kalibrasyon parçası basın) |
| `wall_mm` | 1.6 | Duvar ve taban kalınlığı |
| `wrap` | 0.62 | Cihaz kalınlığının sarılan oranı; 0.55–0.7 arası snap için. Yüksek = daha sıkı tutar, takması zor |
| `bridge_max_mm` | 12 | Köprü en fazla bu kadar uzar (taramada delik varsa) |
| `skin_offset_mm` | 0 | >0 ise ciltle arada pay bırakır (ör. silikon/köpük ped için) |
| `vents.*` | 1.6 / 3.6 / 2.5 | Delik çapı / aralığı / kenar payı |
| `settle.gap_mm` | null | Cihaz-cilt mesafesi; null = boşluk + duvar |

## 4. Kendi verinizle çalıştırma (SolidWorks'ten çıkış)

SLDPRT/SLDASM kapalı format; betik STL ister.

1. `İE416 proj.SLDASM` montajını açın → **File › Save As › STL**.
2. **Options**: Output as *Binary*, Unit *Millimeters*, Resolution *Fine/Custom*,
   **"Do not translate STL output data to positive space" işaretli**,
   **"Save all components of an assembly in a single file" işaretsiz** → her parça montajdaki konumuyla ayrı STL olur.
3. Kulak tarama/kalıp STL'i ve cihaz STL'i ile:
   ```bash
   python3 kilif_uret.py --scan kulak_kalip.stl --device sonnet2.stl --out cikti/
   ```
   Montajdaki konum zaten doğru olduğu için `as_is` yeterli. Yeni bir taramada konum bilinmiyorsa `landmarks` kullanın (noktaları MeshLab'da *Pick Points* ile alabilirsiniz).
4. `onizleme.png` ve `rapor.json`'daki uyarıları kontrol edin, `kilif.stl`'i dilimleyiciye (Cura/Prusa) atın, rapordaki `best_up_axis` yönünü yukarı alın.

Not: Tarama yalnızca kulak arkasını kapsamalı ve cihaz izdüşümünü tamamen içermeli; `columns_without_skin_frac` > 0.2 uyarısı taramanın yetersiz olduğunu veya temas yönünün yanlış olduğunu gösterir.

## 5. Testler (sentetik veri)

`./testleri_calistir.sh` 2 tarama (açık yüzey ve kapalı kalıp) × 2 cihaz (BTE muz şekli ve köşeli kutu) + döndürülmüş tarama ile landmark hizalamayı (0.4 mm tıklama gürültüsüyle) çalıştırır.

| Test | Watertight | Hacim mm³ | PLA g | Boşluk medyan / min mm | Min duvar mm | Delik | Baskı yönü | Süre s |
|---|---|---|---|---|---|---|---|---|
| A1 açık tarama + BTE (otomatik yön) | ✓ | 3263 | 4.05 | 0.201 / 0.178 | 1.8 | 5 | +X | 40 |
| A2 açık tarama + kutu (otomatik yön) | ✓ | 5480 | 6.80 | 0.202 / 0.171 | 1.8 | 22 | +X | 84 |
| B1 kalıp + BTE (otomatik yön) | ✓ | 6138 | 7.61 | 0.201 / 0.176 | 1.8 | 3 | −X | 36 |
| B2 kalıp + kutu (otomatik yön) | ✓ | 6995 | 8.67 | 0.200 / 0.170 | 1.8 | 24 | +X | 55 |
| A1 döndürülmüş + landmark | ✓ | 3027 | 3.75 | 0.201 / 0.173 | 1.8 | 4 | +X | 86 |

Landmark testi, döndürülmüş ve 80 mm uzağa konmuş cihazı 0.80 mm RMS ile yerine oturttu; temas yönü elle verildiğinde kılıf hacmi 2966 mm³ (doğrudan hizalı) ile 3027 mm³ arasında, %2 fark. Otomatik temas yönü birkaç derece eğik tahmin edebiliyor (A1'de 3263 mm³); kesin sonuç için yönü elle vermek daha iyi.

Önizlemeler: `sonuc/test_ozet.png` ve her testin `onizleme.png` dosyası.

## 6. Bilinen sınırlar / sonraki adımlar

- **Düz duvarlı cihazlarda** (kutu gibi) ekvator yok, `wrap` alt-kesit oluşturmaz → tutma için kenara içe dönük snap dişi (lip) parametresi eklenmeli. BTE gibi yuvarlak kesitli cihazlarda gerek yok.
- Tek parça kılıf üretiliyor; öneri raporundaki iki parçalı (iç beşik + dış klips) yapı için kılıfı bir düzlemle bölme adımı eklenebilir.
- Voronoi/kafes havalandırma yerine şimdilik altıgen delik dizisi var.
- Çıktı mesh; SolidWorks'te çizim/montaj için STL'i *Import as Graphics Body* ile alabilir veya Mesh BREP'e çevirebilirsiniz.
- PLA sert olduğu için snap takarken zorlanabilir; TPU 95A ile basmak hem snap hem cilt konforu için daha uygun.
