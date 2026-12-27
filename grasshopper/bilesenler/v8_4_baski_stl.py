#! python3
# r: numpy, scipy, trimesh, rtree, scikit-image, networkx, manifold3d
"""V8 4 BASKI + STL: kilifi baski yonune cevirir, 'kaydet' True ise STL yazar."""
import os, numpy as np
baski_kilif = None; durum = "Kilif bekleniyor."
if kod and kilif is not None:
    import gh_kopru as K, v8_akis as A
    A.eksen_sabitle(np.array(str(eksen).replace(",", " ").split(), float).reshape(3, 3))
    q = A.baski(K.rh_to_tm(kilif), K.rh_to_tm(ref_cihaz)); baski_kilif = K.tm_to_rh(q); durum = "Baski yonunde hazir, STL yazilmadi."
    if kaydet and dosya:
        if os.path.isdir(os.path.dirname(str(dosya))): q.export(str(dosya)); durum = "Yazildi: " + str(dosya)
        else: durum = "Klasor yok: " + os.path.dirname(str(dosya))
