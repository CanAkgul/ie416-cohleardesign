#! python3
# r: numpy, scipy, trimesh, rtree
"""
KILIF 3 - BASKI YONU + STL   (Grasshopper > Script bileseni, dil: Python 3, Rhino 8)

GIRDILER:
  klasor          str        item   kilif_uret.py klasoru
  kilif           Mesh       item   KILIF 2 ciktisi
  sarkma_aci      float      item   destek gerektiren sarkma acisi derece (45)
  dosya           str        item   STL yolu, or. C:/IE416/kilif.stl  (File Path bileseni)
  kaydet          bool       item   Button: basinca STL yazar

CIKTILAR:
  yonlu_kilif     Mesh       en az destek isteyen yone cevrilmis, tablaya (z=0) oturtulmus kilif
  yon_tablosu     str        6 eksen icin destek gerektiren sarkma alani (mm2)
  durum           str
"""
import sys, importlib
import numpy as np
if klasor and klasor not in sys.path:
    sys.path.insert(0, klasor)
import gh_kopru as K; importlib.reload(K)
import kilif_uret as KU

s = K.doc_to_mm()
tm = K.rh_to_tm(kilif, s)
res = KU.best_orientation(tm, sarkma_aci if sarkma_aci is not None else 45.0)
best = res[0][1]
up = {"+X": [1, 0, 0], "-X": [-1, 0, 0], "+Y": [0, 1, 0], "-Y": [0, -1, 0], "+Z": [0, 0, 1], "-Z": [0, 0, -1]}[best]
R = KU.rot_to_z(np.array(up, float))
T = np.eye(4); T[:3, :3] = R
o = tm.copy(); o.apply_transform(T)
o.apply_translation([-o.bounds.mean(0)[0], -o.bounds.mean(0)[1], -o.bounds[0][2]])
yonlu_kilif = K.tm_to_rh(o, s)
yon_tablosu = "\n".join("%s yukari: %.1f mm2 sarkma" % (nm, a) for a, nm in res)
durum = "en iyi yon: %s yukari" % best
if kaydet:
    if not dosya:
        raise ValueError("dosya yolu verin")
    o.export(dosya)
    durum += " | kaydedildi: %s (%d ucgen, watertight=%s)" % (dosya, len(o.faces), o.is_watertight)
