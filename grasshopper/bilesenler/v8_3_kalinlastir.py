#! python3
# r: numpy, scipy, trimesh, rtree, scikit-image, networkx, manifold3d
"""V8 3 KALINLASTIR: ince boyunlari bulup kalinlastirir, cihaz yuvasina dokunmaz (yaklasik 1 dakika).
nokta_1, nokta_2: iki turda kalinlastirilacak yerler (mm, satir basina x y z); bos ise ince yerler kendiliginden bulunur."""
import numpy as np, scriptcontext as sc
kalin_kilif = None; rapor = "Kilif bekleniyor."
if kod and kilif is not None:
    import gh_kopru as K, v8_akis as A
    E = np.array(str(eksen).replace(",", " ").split(), float).reshape(3, 3)
    oku = lambda t: np.array(str(t).replace(",", " ").split(), float).reshape(-1, 3) if t is not None and str(t).strip() else None
    n1, n2 = oku(nokta_1), oku(nokta_2)
    anahtar = "v8i_" + K.cfg_key(E.tolist(), str(n1), str(n2), *[K.mesh_key(m) for m in (kilif, cihaz_kulakta, tarama, ref_cihaz)])
    if anahtar not in sc.sticky:
        A.eksen_sabitle(E)
        m = A.kalinlastir(A.f32(K.rh_to_tm(kilif)), K.rh_to_tm(cihaz_kulakta), K.rh_to_tm(tarama), K.rh_to_tm(ref_cihaz), n1, n2); sc.sticky[anahtar] = (m, A.en_dar(m))
    m, (a, b) = sc.sticky[anahtar]; kalin_kilif = K.tm_to_rh(m)
    rapor = "%.0f mm3, su gecirmez: %s, en dar yer %.1f-%.1f mm" % (m.volume, m.is_watertight, a, b)
