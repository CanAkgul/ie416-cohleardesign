#! python3
# r: numpy, scipy, trimesh, rtree, scikit-image, networkx, manifold3d
"""V8 2 KILIF URET: v8 kilifini uretir (1-2 dakika surer). Ayni girdilerle tekrar hesaplamaz."""
import json, numpy as np, scriptcontext as sc
kilif = None; rapor = "Hesaplamak icin 'calistir' True olmali."
if kod and calistir:
    import gh_kopru as K, v8_akis as A
    say = lambda x, d: d if x is None else float(x)
    ayar = {"pitch_mm": say(pitch, .35), "wall_mm": say(duvar, 1.8), "clearance_mm": say(bosluk, .2), "skin_gap_mm": say(cilt_payi, .3)}
    T = np.array(str(konum).replace(",", " ").split(), float).reshape(4, 4); E = np.array(str(eksen).replace(",", " ").split(), float).reshape(3, 3)
    anahtar = "v8k_" + K.cfg_key(ayar, T.tolist(), E.tolist(), *[K.mesh_key(m) for m in (tarama, ref_cihaz, blok, cihaz)])
    if anahtar not in sc.sticky:
        A.eksen_sabitle(E)
        sh, d = A.kilif(*[K.rh_to_tm(m) for m in (tarama, ref_cihaz, blok, cihaz)], T, ayar); sc.sticky[anahtar] = sh
    sh = sc.sticky[anahtar]; kilif = K.tm_to_rh(sh)
    rapor = "v8 kilif: %.0f mm3, su gecirmez: %s, olcu %s mm" % (sh.volume, sh.is_watertight, sh.extents.round(1).tolist())
