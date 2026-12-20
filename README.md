# Kişiye özel BTE koklear implant kılıfı (IE416 Grup 8)

Bu akış bir kulak taraması ve bir cihaz modeli (STL/OBJ/PLY ya da Rhino mesh'i) alır. Çıktı olarak cihaz ile kulak arasındaki boşluğu dolduran, cilde oturan, cihazı saran ve baskıya hazır bir kılıf (STL) üretir. Akışı iki yoldan kullanabilirsiniz:

- **Rhino 8 + Grasshopper:** `grasshopper/IE416_kilif_tanimi.gh` hazır tanımı. Kurulumu ve kullanımı [grasshopper/README_grasshopper.md](grasshopper/README_grasshopper.md) dosyasında.
- **Komut satırı:** `python kilif_uret.py --scan kulak.stl --device cihaz.stl --config ayar.json --out cikti`

![Sonuç](sonuc/onizleme.png)

## Örnek sonuç (`sonuc/`)

Bu sonuç `hcanotmovedtoorigin` kulak taraması ve `SONNET2_micro_mirrored` cihaz modeliyle, SolidWorks montajındaki konumda üretildi:

| | |
|---|---|
| Kılıf | `sonuc/IE416_kilif.stl`, watertight |
| Hacim / kütle | 3966 mm³, PLA ile ≈ 4.9 g |
| Ölçüler | 47 × 50 × 24 mm |
| Cihaz–yuva boşluğu | 0.2 mm, çakışma yok |
| SolidWorks kalıbıyla karşılaştırma | Elle yapılan kalıbın yüzeyi bu kılıfa ortalama 0.4 mm uzaklıkta (%90'ı 1 mm içinde) |
| Önerilen baskı yönü | −Y yukarı (en az destek) |

## Nasıl çalışır

1. **Yükleme:** Birimler mm'ye çevrilir. Cihaz montajdaki yerinde kalır; istenirse en az 3 eşleşen noktayla hizalanır.
2. **Boşluk doldurma (`offset` modu):** Cihaza olan mesafe ile cilde olan mesafenin toplamı `gap_fill_mm` değerinden küçük olan bölge doldurulur. Böylece kılıf kıvrık cihazlarda ve kulak kepçesinin ince kıvrımlarında da iki yüzeyin arasına oturur, tek bir uzatma yönüne ihtiyaç duymaz.
3. **Sarma:** Cihaz, temas yönünden `wrap_angle_deg` açısına kadar duvarla sarılır. 90° yarım sarma demektir; bunun üstündeki değerlerde snap alt-kesiti oluşur.
4. **Yüzeyler:** Cihaz yuvası (0.2 mm boşluk) ve cilt teması tam mesafeyle hesaplanır, kenarlar yumuşatılır.
5. **Kontroller:** Watertight olup olmadığı, hacim ve kütle, yuva boşluğu, cihazla çakışma hacmi, en ince duvar ve en az destek gerektiren baskı yönü raporlanır (`rapor.json`).

## Ayarlar (`ayar.json`)

| Ad | Değer | Anlamı |
|---|---|---|
| `mode` | `offset` | Önerilen mod. `directional` eski tek yönlü moddur. |
| `clearance_mm` | 0.2 | Cihaz–yuva boşluğu |
| `wall_mm` | 1.6 | Duvar kalınlığı |
| `gap_fill_mm` | 6 | Bu mesafeye kadar olan cihaz–cilt boşluğu doldurulur |
| `wrap_angle_deg` | 100 | Sarma açısı |
| `pitch_mm` | 0.3 | Voksel boyu. Daha küçük değer daha hassas ama daha yavaş |
| `contact_dir` | `[0.685, -0.654, -0.322]` | Cihazdan kulağa doğru yön; `"auto"` verilirse tahmin edilir |
| `settle.enabled` | false | `true` olursa cihaz cilde oturtulur; `false` montajdaki konumu korur |

## Bilinen sınırlar

- Taramadaki saç ve gürültü kenarlarda pürüz ve ince bölgeler (<0.8 mm) bırakır. Baskıdan önce zımparalama ya da Rhino'da `Smooth` önerilir.
- Montajda cihazın ucu taramanın yaklaşık 6 mm içine giriyor. Kılıf bu konuma göre üretildi.
- Çıktı mesh (STL), NURBS katı değil.
