# Rhino 8 + Grasshopper

Bu akış **Rhino 8** gerektirir. Bileşenler Python 3 (CPython 3.9) ile çalışıyor. Her bileşenin başındaki `# r:` satırı numpy, scipy, trimesh, rtree, scikit-image ve manifold3d paketlerini ilk açılışta otomatik kurar; bu birkaç dakika sürebilir.

## Hazır tanımı açma

1. Repoyu indirin. Ardından `python grasshopper/hazirla.py` çalıştırın ya da kökteki `kilif_uret.py` dosyasını `grasshopper/` içine kopyalayın.
2. Rhino 8'i açın, Grasshopper'dan **File › Open** ile `grasshopper/IE416_kilif_tanimi.gh` dosyasını açın.
3. Soldaki `klasor` panelindeki yolu kendi `grasshopper/` klasörünüzün tam yolu ile değiştirin.
4. Tarama ve SONNET2 mesh'leri tanımın içinde gömülü olarak gelir. `calistir` True olduğu için kılıf yaklaşık 25 saniyede viewport'ta görünür.

## Yeni bir tarama veya cihaz ile kullanma

- `Kulak tarama` ve `Cihaz SONNET2` parametrelerine sağ tıklayıp **Set one Mesh** ile Rhino'dan yeni mesh'i seçin.
- Cihaz taramaya göre yanlış yerdeyse KILIF 1'e cihaz üzerinde 3–4 nokta (`cihaz_nokta`) ve taramada aynı sırayla 3–4 nokta (`tarama_nokta`) verin.
- `temas yonu`, cihazdan kulağa doğru bakan vektördür. Bir **Vector 2Pt** bileşeni ile değiştirilebilir.
- Slider'lar `pitch`, `bosluk`, `duvar`, `sarma_aci` ve `doldur_mm` değerlerini ayarlar. Oynarken `calistir`'ı False yapın, sonra True'ya geri alın.
- KILIF 3, en az destek gerektiren yönü bulur ve `kaydet` True ise STL'i `dosya` panelindeki yola yazar.

## Bileşenler

| Bileşen | Dosya | Görev |
|---|---|---|
| KILIF 1 HIZALA | `gh_1_hizala.py` | Hizalama, temas yönü, isteğe bağlı oturtma |
| KILIF 2 URET | `gh_2_kilif.py` | Kılıf geometrisi ve rapor (önbellekli) |
| KILIF 3 BASKI + STL | `gh_3_disa_aktar.py` | Baskı yönü ve STL çıktısı |
| ortak | `gh_kopru.py` | Rhino ile trimesh arasında dönüşüm |

## Tanımı sıfırdan kurmak

`tanimi_kur.py` tüm bileşenleri, girdileri ve bağlantıları otomatik oluşturur, ardından `.gh` olarak kaydeder. Rhino komut satırında şunu çalıştırın:

`_-RunPythonScript "…/grasshopper/tanimi_kur.py"`

Betik, kökte `Kulak tarama` ve `Cihaz SONNET2` adlı mesh'leri içeren `IE416_kilif_sonuc.3dm` dosyasını bekler.
