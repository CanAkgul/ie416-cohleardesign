#! python3
# r: numpy, scipy, trimesh, rtree, scikit-image, manifold3d
"""
KILIF 2 - URET   (Grasshopper > Script bileseni, dil: Python 3, Rhino 8)

GIRDILER:
  klasor          str        item   kilif_uret.py klasoru
  tarama          Mesh       item   KILIF 1'e verilen tarama
  hizali_cihaz    Mesh       item   KILIF 1 ciktisi
  yon_n           Vector3d   item   KILIF 1 ciktisi
  calistir        bool       item   Boolean Toggle/Button. Hesap 20-90 sn surer; True iken hesaplar,
                                    sonucu onbellege alir, parametre degismedikce tekrar hesaplamaz
  pitch           float      item   voksel mm (0.25; hizli deneme icin 0.4, son cikti icin 0.15-0.2)
  bosluk          float      item   cihaz-yuva boslugu mm (0.2)
  duvar           float      item   duvar mm (1.6)
  sarma           float      item   cihazin sarilan orani (0.62; >0.5 snap)
  kopru_max       float      item   cilde dogru en fazla kopru boyu mm (12)
  cilt_payi       float      item   ciltle arada birakilan pay mm (0)
  delik           bool       item   havalandirma delikleri (True)
  delik_cap       float      item   mm (1.6)
  delik_aralik    float      item   mm (3.6)
  mod             str        item   (istege bagli) "offset" (onerilen, kivrik cihaz/gercek kulak) veya "directional"
  sarma_aci       float      item   (istege bagli, offset) temas yonunden sarma acisi derece (100)
  doldur_mm       float      item   (istege bagli, offset) cihaz-cilt arasi doldurulan en buyuk bosluk mm (6)

CIKTILAR:
  kilif           Mesh       baskiya hazir kilif (watertight)
  rapor           str        JSON rapor (hacim, kutle, bosluk, min duvar, baski yonu)
  uyarilar        str        list
  hacim_mm3       float
  kutle_g         float      PLA icin
"""
import sys, importlib, json
import scriptcontext as sc
if klasor and klasor not in sys.path:
    sys.path.insert(0, klasor)
import gh_kopru as K; importlib.reload(K)
import kilif_uret as KU

def v(x, d):
    return d if x is None else x

s = K.doc_to_mm()
overrides = {
    "pitch_mm": v(pitch, 0.25), "clearance_mm": v(bosluk, 0.2), "wall_mm": v(duvar, 1.6),
    "wrap": v(sarma, 0.62), "bridge_max_mm": v(kopru_max, 12.0), "skin_offset_mm": v(cilt_payi, 0.0),
    "vents": {"enabled": v(delik, True), "diameter_mm": v(delik_cap, 1.6), "spacing_mm": v(delik_aralik, 3.6)},
}
g = globals()
overrides["mode"] = g.get("mod") or "offset"
overrides["wrap_angle_deg"] = v(g.get("sarma_aci"), 100.0)
overrides["gap_fill_mm"] = v(g.get("doldur_mm"), 6.0)
if overrides["mode"] == "offset":
    overrides.update({"pitch_mm": v(pitch, 0.3), "min_feature_mm": 1.2, "smooth_sigma_vox": 1.3, "taubin_iters": 15})
n = K.vec_to_np(yon_n)
if n is None:
    raise ValueError("yon_n bos: KILIF 1'in yon_n ciktisini baglayin")
key = K.cfg_key(K.mesh_key(tarama), K.mesh_key(hizali_cihaz), n.tolist(), overrides, s)
cache = sc.sticky.setdefault("kilif_onbellek", {})

kilif = None; rapor = ""; uyarilar = []; hacim_mm3 = None; kutle_g = None
if key in cache:
    kilif, report = cache[key]
elif calistir:
    importlib.reload(KU)
    cfg = KU.make_cfg(overrides)
    scan_tm = K.rh_to_tm(tarama, s)
    dev_tm = K.rh_to_tm(hizali_cihaz, s)
    try:
        shell_tm, report = KU.shell_step(scan_tm, dev_tm, n, cfg)
    except Exception:
        import traceback, os
        tb = traceback.format_exc()
        if klasor:
            open(os.path.join(klasor, "hata_log.txt"), "w", encoding="utf-8").write(tb)
        raise
    kilif = K.tm_to_rh(shell_tm, s)
    cache.clear()                     # bellegi sismesin: yalniz son sonuc
    cache[key] = (kilif, report)
else:
    report = None
    uyarilar = ["Parametreler degisti. Hesaplamak icin 'calistir' girdisini True yapin."]

if report:
    rapor = json.dumps(report, indent=1, ensure_ascii=False)
    uyarilar = report["warnings"] or ["yok"]
    hacim_mm3 = report["shell"]["volume_mm3"]
    kutle_g = report["shell"]["mass_g"]["PLA"]
