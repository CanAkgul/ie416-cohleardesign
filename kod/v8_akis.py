"""IE416 v8 kilif akisi: v8 uretimi (kilif_eyer.build) + ince yerleri kalinlastirma + baski yonu. Birim mm."""
import json, io
import numpy as np, trimesh
from scipy import ndimage as ni
from skimage import measure
import kilif_eyer as KE, kilif_besik as KB, kilif_uret as KU, kulak_yolu as KY

def f32(m):
    """STL yazip okumakla ayni: float32 kose, birlestirilmis noktalar."""
    return trimesh.load(io.BytesIO(m.export(file_type="stl")), file_type="stl")

def tasi(m, T):
    q = m.copy(); q.apply_transform(T); return q

def eksen_sabitle(E0):
    """Kulak eksen takimini sabitler (rastgele ornekleme yerine): sonuc her calistirmada ayni cikar."""
    E0 = np.asarray(E0, float).reshape(3, 3)
    KB.frame = lambda m, yon=None: (m.centroid, E0)

def kilif(tarama, ref_cihaz, blok, cihaz, T, ayar=None):
    """v8 kilifini, T konumundaki cihazin etrafina uretir. ref_cihaz = ilk cihaz (yalniz eksen takimi icin)."""
    eski_sf, eski_fr = KB.skin_fields, KB.frame
    try:
        c0, E0 = eski_fr(ref_cihaz, KB.DEF["outward"])
        cf = json.loads(json.dumps(KE.DEF)); cf["pitch_mm"] = .35; cf.update(ayar or {})
        d, b = tasi(cihaz, T), tasi(blok, T); cN, EN = T[:3, :3] @ c0 + T[:3, 3], E0 @ T[:3, :3].T
        KB.skin_fields = lambda s, q, cfg, c, E, m, p: eski_sf(s, q, cfg, c0, E0, m, p)
        KB.frame = lambda q, o: (cN, EN) if q is d else eski_fr(q, o)
        sh, _ = KE.build(tarama, d, b, cf, (c0, E0), KY.Skin(tarama, ref_cihaz))
        return f32(sh), f32(d)
    finally:
        KB.skin_fields, KB.frame = eski_sf, eski_fr

ed = ni.distance_transform_edt

def _parca(V, t, p):
    l, _ = ni.label(ed(V) * p >= t / 2); return l, np.bincount(l.ravel())[1:] * p ** 3

def en_dar(K, p=.2):
    """Kilifin tek parca kaldigi en buyuk ve ayrildigi en kucuk kalinlik esigi (mm)."""
    lo = K.bounds[0] - 1; sh = tuple(np.ceil((np.ptp(K.bounds, 0) + 2) / p).astype(int) + 1); V = KU.occupancy_closed(K, lo, p, sh); a = 0.
    for t in (.8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.0):
        if (_parca(V, t, p)[1] > 1).sum() > 1: return a, t
        a = t
    return a, 9.

def _kalin(K, D, skin, esik, ek, deri, nokta=None, p=.2):
    lo = K.bounds[0] - 3; sh = tuple(np.ceil((np.ptp(K.bounds, 0) + 6) / p).astype(int) + 1)
    V = KU.occupancy_closed(K, lo, p, sh); bos = ed(~KU.occupancy_closed(D, lo, p, sh)) * p; C = []
    if nokta is not None: C = list((np.asarray(nokta, float).reshape(-1, 3) - lo) / p); esik = ()
    for t in esik:                                   # t kalinliginda kopan parcalarin arasindaki boyunlar
        l, s = _parca(V, t, p); ids = [i + 1 for i in np.argsort(-s) if s[i] > 1]
        for a in range(len(ids)):
            for b in range(a + 1, len(ids)):
                e, ix = ed(l != ids[a], return_indices=True); q = np.where(l.ravel() == ids[b], e.ravel(), 1e9); k = q.argmin()
                A = np.array(np.unravel_index(k, sh)); B = np.array([ix[i].ravel()[k] for i in range(3)])
                if q[k] * p < 6: C.append((A + B) / 2)
    if not C: return K
    G = np.stack(np.meshgrid(*[np.arange(n) for n in sh], indexing="ij"), -1).astype(np.float32); w = np.zeros(sh)
    for c in C: w = np.maximum(w, np.clip((6 - np.linalg.norm(G - c, axis=-1) * p) / 2.5, 0, 1))
    cand = (ed(~V) * p <= ek * w) & (w > 0) & ~V & (bos > .32)
    ii = np.argwhere(cand); cand[tuple(ii[skin.dist(ii * p + lo) < deri].T)] = False
    N = V | cand; N = ni.binary_closing(N, iterations=2) & (V | (bos > .32)); l, _ = ni.label(N); N = l == np.bincount(l.ravel())[1:].argmax() + 1
    v, fc, _, _ = measure.marching_cubes(ni.gaussian_filter(((w > 0) & N & (bos > .42)).astype(np.float32), .7), .62)
    Y = trimesh.Trimesh(v * p + lo, fc); Y.fix_normals()
    if Y.volume < 0: Y.invert()
    U = trimesh.boolean.union([K] + [q for q in Y.split() if q.volume > 1], engine="manifold")
    return f32(max(U.split(), key=lambda q: q.volume))

def kalinlastir(K, D, tarama, ref_cihaz, n1=None, n2=None):
    """n1, n2: iki turda kalinlastirilacak noktalar (mm); bos ise ince boyunlar kendiliginden bulunur."""
    skin = KY.Skin(tarama, ref_cihaz)
    return _kalin(_kalin(K, D, skin, (1.2, 1.6, 2.0), 1.0, .15, n1), D, skin, (1.4, 1.6), .8, -.25, n2)

def baski(K, ref_cihaz):
    """En az destek isteyen yone cevirip z=0'a oturtur."""
    E = KB.frame(ref_cihaz, KB.DEF["outward"])[1]
    b = min(np.vstack([np.eye(3), -np.eye(3), E, -E]), key=lambda v: K.area_faces[(K.face_normals @ v < -.707)].sum())
    q = K.copy(); q.apply_transform(trimesh.geometry.align_vectors(b, [0, 0, 1])); q.apply_translation([-q.bounds[:, 0].mean(), -q.bounds[:, 1].mean(), -q.bounds[0, 2]]); return q
