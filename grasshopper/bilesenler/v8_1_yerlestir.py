#! python3
# r: numpy, scipy, trimesh, rtree, scikit-image, networkx, manifold3d
"""V8 1 YERLESTIR: buyuk kancali cihazi kulaktaki yerine koyar. konum = 16 sayi (4x4 matris, mm)."""
import numpy as np
if kod:
    import gh_kopru as K, v8_akis as A
    T = np.array(str(konum).replace(",", " ").split(), float).reshape(4, 4)
    cihaz_kulakta = K.tm_to_rh(A.tasi(K.rh_to_tm(cihaz), T))
