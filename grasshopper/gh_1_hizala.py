#! python3
# r: numpy, scipy, trimesh, rtree, scikit-image, fast_simplification
"""
KILIF 1 - HIZALA   (Grasshopper > Script bileseni, dil: Python 3, Rhino 8)

GIRDILER (sag tik > ad / Type hint / Access):
  klasor          str        item   kilif_uret.py ve gh_kopru.py'nin oldugu klasor
  tarama          Mesh       item   kulak taramasi / kalip (Rhino'dan referans)
  cihaz           Mesh       item   islemci modeli (Brep de olur, otomatik meshlenir)
  yon             Vector3d   item   cihazdan cilde dogru yon; bos birakilirsa otomatik
  cihaz_nokta     Point3d    list   (istege bagli) cihaz uzerinde >=3 nokta
  tarama_nokta    Point3d    list   (istege bagli) taramada ayni sirayla karsilik gelen noktalar
  bosluk          float      item   cihaz-yuva boslugu mm (varsayilan 0.2)
  duvar           float      item   duvar/taban kalinligi mm (varsayilan 1.6)
  oturt           bool       item   cihazi temas yonunde cilde oturt (varsayilan True)

CIKTILAR:
  hizali_cihaz    Mesh       hizalanmis ve oturtulmus cihaz
  yon_n           Vector3d   kullanilan temas yonu (KILIF 2'ye baglayin)
  bilgi           str        hizalama ozeti (landmark RMS, kaydirma mm)

Nokta listeleri bossa cihaz bulundugu yerde kabul edilir (montajda zaten yerlestirdiyseniz).
"""
import sys, importlib, json
if klasor and klasor not in sys.path:
    sys.path.insert(0, klasor)
import gh_kopru as K; importlib.reload(K)
import kilif_uret as KU; importlib.reload(KU)

s = K.doc_to_mm()
overrides = {
    "clearance_mm": bosluk if bosluk is not None else 0.2,
    "wall_mm": duvar if duvar is not None else 1.6,
    "settle": {"enabled": True if oturt is None else bool(oturt)},
}
n_in = K.vec_to_np(yon)
overrides["contact_dir"] = n_in.tolist() if n_in is not None else "auto"
cp, tp = K.pts_to_np(cihaz_nokta, s), K.pts_to_np(tarama_nokta, s)
if cp is not None and tp is not None and len(cp) >= 3 and len(cp) == len(tp):
    overrides["alignment"] = {"mode": "landmarks", "device_points": cp.tolist(), "scan_points": tp.tolist()}
elif cihaz_nokta or tarama_nokta:
    raise ValueError("cihaz_nokta ve tarama_nokta ayni sayida ve en az 3'er nokta olmali")
cfg = KU.make_cfg(overrides)

scan_tm = K.rh_to_tm(tarama, s)
dev_tm = K.rh_to_tm(cihaz, s)
dev_al, n, info = KU.align_step(scan_tm, dev_tm, cfg)

hizali_cihaz = K.tm_to_rh(dev_al, s)
yon_n = K.np_to_vec(n)
bilgi = json.dumps(info, indent=1, ensure_ascii=False)
