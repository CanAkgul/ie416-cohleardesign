#!/usr/bin/env python3
"""
kilif_besik.py - BTE koklear implant kilifi, "besik" tasarimi (IE416 Grup 8)

Kilif yalnizca kulak arkasinda kalir:
  yatak  : cihazin kulaga bakan kenarini U gibi saran duvar
  dolgu  : yatak ile kulak arasindaki bosluk (cilde 'skin_gap_mm' pay birakir)
  klips  : cihazin dis kenarini gecip dudakla tutan iki kol
  delik  : ter icin havalandirma
Kulak kancasi (cihazin ince ucu) acikta kalir. Deri ve cihaz sinirlari son adimda
sert kisit olarak uygulanir; kilif deriye de cihaza da giremez.

  python kilif_besik.py --scan kulak.stl --device cihaz.stl --config ayar_besik.json --out cikti
"""
import argparse, json, os, time
import numpy as np, trimesh
from scipy import ndimage, optimize
from scipy.spatial.transform import Rotation
from skimage import measure
import kilif_uret as KU

DEF = {
    "pitch_mm": 0.25, "clearance_mm": 0.2, "wall_mm": 1.6,
    "skin_gap_mm": 0.3,          # kilif ile deri arasi pay
    "fill_mm": 7.0,              # cihaz-deri arasi en fazla bu kadar doldurulur
    "outward": [0.132, -0.319, 0.939],   # kafadan disari yon (cihazin ince ekseni buna gore yonlenir)
    "place": True,               # cihazi derinin disina tasi (False: konumu koru)
    "place_gap_mm": 2.0, "place_max_rot_deg": 6.0, "hook_weight": 15.0, "hook_soft_mm": 1.0,
    "hair": {"y_min": 10.0, "h_max": 3.0, "soft_mm": 2.0},   # sac: en fazla soft_mm ezilebilir kabul edilir; bolgesi (cihaz merkezli yerel eksen, mm); null = yok
    "s_range": [0.10, 0.70],     # cihaz boyunca yatagin kapladigi aralik (0 = alt uc, 1 = kanca ucu)
    "clips": [0.24, 0.56], "clip_w_mm": 7.0, "lip_mm": 0.6,
    "trough_cover": 0.10,        # yatagin yan duvari: 0 = cihazin ortasina kadar, 1 = yok
    # kulak askisi: kulak kokunun ustunden gecip onde, sakak tarafinda inen serit (tarama cihaz merkezli yerel eksende)
    "ear_arm": {"center": [13.0, 0.0], "from_deg": 150.0, "to_deg": -17.0, "h0": 1.3, "width_mm": 6.0, "thick_mm": 3.4, "r_max": 19.0},
    "vent_d_mm": 3.0, "vent_step_mm": 6.5,
}

def _interp(A, q, lo, p):
    return ndimage.map_coordinates(A, ((q - lo) / p).T, order=1, mode="nearest")

def flesh_field(scan, lo, shape, p, ref_out):
    """Taramadan dolu et modeli: disaridan (ref_out yonu) ulasilan hava disindaki her sey."""
    v = KU.surface_points(scan, p * 0.5)
    ij = KU.to_idx(v, lo, p, shape)
    B = np.zeros(shape, bool); B[tuple(ij.T)] = True
    lab, _ = ndimage.label(~ndimage.binary_dilation(B))
    corner = tuple((np.array(shape) - 1) * (np.asarray(ref_out) > 0))
    top = lab[:, :, -1] if abs(ref_out[2]) >= max(abs(ref_out[0]), abs(ref_out[1])) and ref_out[2] > 0 else np.array([lab[corner]])
    ids = np.bincount(top[top > 0].ravel())
    air = lab == int(np.argmax(ids))
    return ~ndimage.binary_dilation(air)

def signed(M, p):
    e = ndimage.distance_transform_edt
    return ((e(~M) - e(M)) * p).astype(np.float32)

def frame(dev, outward):
    c = dev.centroid
    np.random.seed(0)
    _, _, vt = np.linalg.svd(dev.sample(8000) - c, full_matrices=False)
    n = vt[2] * np.sign(vt[2] @ np.asarray(outward, float))
    ex = np.array([1.0, 0, 0]) - n[0] * n; ex /= np.linalg.norm(ex)
    return c, np.array([ex, np.cross(n, ex), n])

def crop(scan, dev, m):
    lo, hi = dev.bounds[0] - m, dev.bounds[1] + m
    k = np.all((scan.triangles_center > lo - 3) & (scan.triangles_center < hi + 3), 1)
    if not k.any():
        raise ValueError("tarama cihazin yakininda degil")
    return scan.submesh([np.where(k)[0]], append=True)

def skin_fields(scan, dev, cfg, c, E, m, p):
    lo = dev.bounds[0] - m; shape = tuple(np.ceil((np.ptp(dev.bounds, 0) + 2 * m) / p).astype(int) + 1)
    F = flesh_field(crop(scan, dev, m), lo, shape, p, cfg["outward"])
    if signed(F, p).min() > -4:
        raise ValueError("tarama delik oldugu icin etin ici doldurulamadi; taramayi kapatin veya fill_mm degerini azaltin")
    hair = np.zeros(shape, bool)
    if cfg["hair"]:
        ax = [np.arange(s) * p + l - cc for s, l, cc in zip(shape, lo, c)]
        loc = lambda e: ax[0][:, None, None] * e[0] + ax[1][None, :, None] * e[1] + ax[2][None, None, :] * e[2]
        hair = (loc(E[1]) > cfg["hair"]["y_min"]) & (loc(E[2]) < cfg["hair"]["h_max"])
    return lo, shape, F, hair

# ------------------------------------------------ centerline
def centreline(dev, c, E, ear_dir2):
    """Cihaz siluetinin orta cizgisi: noktalar, yari genislik, kulaga bakan taraf isareti."""
    from skimage.morphology import skeletonize
    import networkx as nx
    q = .25; L = (dev.vertices - c) @ E.T
    pts = (KU.surface_points(dev, .2) - c) @ E.T
    o = pts[:, :2].min(0) - 2; sh = np.ceil((np.ptp(pts[:, :2], axis=0) + 4) / q).astype(int)
    M = np.zeros(sh, bool); M[tuple(np.round((pts[:, :2] - o) / q).astype(int).T)] = True
    M = ndimage.binary_fill_holes(ndimage.binary_closing(M, iterations=2))
    dt = ndimage.distance_transform_edt(M) * q
    sk = [tuple(a) for a in np.argwhere(skeletonize(M))]; S = set(sk); g = nx.Graph()
    for a in sk:
        for d in ((1, 0), (0, 1), (1, 1), (1, -1)):
            b = (a[0] + d[0], a[1] + d[1])
            if b in S: g.add_edge(a, b, weight=float(np.hypot(*d)))
    g = g.subgraph(max(nx.connected_components(g), key=len))
    far = lambda s: max(nx.single_source_dijkstra_path_length(g, s).items(), key=lambda t: t[1])[0]
    a = far(next(iter(g))); b = far(a); path = np.array(nx.dijkstra_path(g, a, b), float)
    w = dt[tuple(path.astype(int).T)]
    if w[:len(w) // 4].mean() < w[-len(w) // 4:].mean():       # genis uc basta
        path, w = path[::-1], w[::-1]
    xy = ndimage.gaussian_filter1d(path * q + o, 6, axis=0, mode="nearest"); w = ndimage.gaussian_filter1d(w, 6)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(xy, axis=0), axis=1))]
    T = np.gradient(xy, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    N = np.c_[-T[:, 1], T[:, 0]]
    chord = xy.mean(0) - xy                                      # icbukey taraf = agirlik merkezine dogru
    if np.sum(chord * N) < 0: N = -N
    return xy, w, s, N

# ------------------------------------------------ yerlestirme
def place(scan, dev, cfg):
    p = .5; c, E = frame(dev, cfg["outward"]); xy, w, s, N = centreline(dev, c, E, None)
    lo, shape, F, hair = skin_fields(scan, dev, cfg, c, E, 14, p)
    sk = signed(F & ~hair, p); raw = signed(F, p)
    np.random.seed(0); P = dev.sample(5000); L = (P - c) @ E.T
    from scipy.spatial import cKDTree
    k = cKDTree(xy).query(L[:, :2])[1]; u = s[k] / s[-1]
    hook = u > cfg["s_range"][1] + .06; B, K = P[~hook], P[hook]; need = cfg["place_gap_mm"]
    T = lambda x, Q: Rotation.from_rotvec(x[3:] / 20).apply(Q - c) + c + x[:3]
    f = lambda A, Q: _interp(A, Q, lo, p)
    def cost(x):
        a = np.degrees(np.linalg.norm(x[3:] / 20)); q = T(x, B); h = f(sk, T(x, K)) if len(K) else np.zeros(1)
        return (2000 * np.mean(np.maximum(need - f(sk, q), 0) ** 2) + 20 * np.mean(np.maximum(-f(raw, q) - .5, 0) ** 2)
                + cfg['hook_weight'] * np.mean(np.maximum(-h - cfg['hook_soft_mm'], 0) ** 2) + .05 * (x[:3] @ x[:3]) + 10 * max(a - cfg["place_max_rot_deg"], 0) ** 2)
    x = min((optimize.minimize(cost, np.r_[t, 1e-3, 0, 0], method="Powell", options=dict(maxiter=25, ftol=1e-3))
             for t in (0 * E[2], 2 * E[2], -2 * E[0] + 2 * E[2])), key=lambda o: o.fun).x
    out = dev.copy(); out.vertices = T(x, dev.vertices)
    info = {"shift_mm": np.round(x[:3], 2).tolist(), "shift_len_mm": round(float(np.linalg.norm(x[:3])), 2),
            "rot_deg": round(float(np.degrees(np.linalg.norm(x[3:] / 20))), 2),
            "body_skin_min_before_mm": round(float(f(sk, B).min()), 2), "body_skin_min_after_mm": round(float(f(sk, T(x, B)).min()), 2),
            "hook_skin_min_before_mm": round(float(f(sk, K).min()), 2) if len(K) else None,
            "hook_skin_min_after_mm": round(float(f(sk, T(x, K)).min()), 2) if len(K) else None}
    return out, info

# ------------------------------------------------ govde
def ear_arm(F, hair, gap, a, axes, c0, E0, p, shape):
    """Kulagin dis cevresine (merkezden bakinca en distaki deri) oturan serit; negatif = dolu."""
    ax = [x - o for x, o in zip(axes, c0)]
    loc = lambda e: (ax[0][:, None, None] * e[0] + ax[1][None, :, None] * e[1] + ax[2][None, None, :] * e[2]).astype(np.float32)
    x, y, h = loc(E0[0]) - a["center"][0], loc(E0[1]) - a["center"][1], loc(E0[2])
    rr = np.hypot(x, y); th = np.degrees(np.arctan2(y, x)); f0, f1 = a["to_deg"], a["from_deg"]
    dth, dh = 3.0, .5; nT = int((f1 - f0) / dth) + 9; nH = int(a["width_mm"] / dh) + 9
    ti = (th - f0) / dth + 4; hi = (h - a["h0"]) / dh + nH // 2
    sel = F & ~hair & (rr < a["r_max"]) & (ti > -.5) & (ti < nT - .5) & (hi > -.5) & (hi < nH - .5)
    R = np.full((nT, nH), np.nan); i, j = np.round(ti[sel]).astype(int), np.round(hi[sel]).astype(int)
    G = np.zeros((nT, nH)); np.maximum.at(G, (i, j), rr[sel]); R = np.where(G > 0, G, np.nan)
    ok = np.isfinite(R); _, (ii, jj) = ndimage.distance_transform_edt(~ok, return_indices=True); R = R[ii, jj]
    R = np.maximum(ndimage.gaussian_filter(R, (3, 6), mode="nearest"), ndimage.gaussian_filter(ndimage.grey_closing(R, size=(7, 5)), (2.5, 6), mode="nearest"))
    ro = ndimage.map_coordinates(R, [np.clip(ti, 0, nT - 1), np.clip(hi, 0, nH - 1)], order=1).astype(np.float32) + gap
    mid = ro + a["thick_mm"] / 2
    arc = np.maximum(f0 - th, th - f1) * np.radians(1) * rr
    q = np.stack([np.abs(rr - mid) - a["thick_mm"] / 2, np.abs(h - a["h0"]) - a["width_mm"] / 2, arc]) + 1.0
    return np.linalg.norm(np.maximum(q, 0), axis=0) + np.minimum(q.max(0), 0) - 1.0      # kenarlari 1 mm yuvarlak

def build(scan, dev, cfg, ref=None):
    from scipy.spatial import cKDTree
    p, cl, t = cfg["pitch_mm"], cfg["clearance_mm"], cfg["wall_mm"]
    m = cfg["fill_mm"] + (9 if cfg["ear_arm"] else 3); c0, E0 = ref if ref is not None else frame(dev, cfg["outward"])
    c, E = frame(dev, cfg["outward"]); xy, hw, s, N = centreline(dev, c, E, None)
    lo, shape, F, hair = skin_fields(scan, dev, cfg, c0, E0, m, p)
    dF = signed(F, p) - p * .5                                   # sac dahil: kilif hicbir taranmis yuzeye girmez
    D = KU.occupancy_closed(dev, lo, p, shape); dD = signed(D, p)
    near = np.argwhere(np.abs(dD - cl) < 3 * p)                 # cihaz cevresinde tam mesafe
    q = near * p + lo; cp, dd, ti = KU.closest_chunked(KU.safe_simplify(dev, 20000), q)
    sg = np.where(D[tuple(near.T)], -1.0, 1.0); dD[tuple(near.T)] = sg * dd
    near = np.argwhere((np.abs(dF) < 3 * p) & (dD < (m if cfg["ear_arm"] else cfg["fill_mm"] + 2)) & (dD > 0))
    q = near * p + lo; _, dd, _ = KU.closest_chunked(crop(scan, dev, m), q)
    dF[tuple(near.T)] = np.where(F[tuple(near.T)], -dd, dd)
    if cfg['hair']:
        dF = np.where(hair, dF + cfg['hair']['soft_mm'], dF).astype(np.float32); dF = np.minimum(dF, signed(F & ~hair, p))
    ax = [np.arange(k) * p + l - cc for k, l, cc in zip(shape, lo, c)]
    loc = lambda e: (ax[0][:, None, None] * e[0] + ax[1][None, :, None] * e[1] + ax[2][None, None, :] * e[2]).astype(np.float32)
    X, Y, H = loc(E[0]), loc(E[1]), loc(E[2])
    work = (dD < cfg["fill_mm"] + 1.5) & (dD > -1)
    XY = np.c_[X[work], Y[work]]; k = cKDTree(xy).query(XY)[1]
    grid = lambda v, fill: (lambda A: (A.__setitem__(work, v), A)[1])(np.full(shape, fill, np.float32))
    U = grid(s[k], -99.); Q = grid(np.einsum("ij,ij->i", XY - xy[k], N[k]), -99.); HW = grid(hw[k], 1.)
    # yerel kalinlik ortasi ve yarisi
    L = (KU.surface_points(dev, .4) - c) @ E.T; kk = cKDTree(xy).query(L[:, :2])[1]
    idx = np.round(np.linspace(0, len(s) - 1, 60)).astype(int); mid, half = [], []
    for i in idx:
        r = L[np.abs(s[kk] - s[i]) < 1.0][:, 2]; mid.append((r.max() + r.min()) / 2); half.append(np.ptp(r) / 2)
    mid = np.interp(s, s[idx], ndimage.gaussian_filter1d(mid, 1.5)); half = np.interp(s, s[idx], ndimage.gaussian_filter1d(half, 1.5))
    V = np.abs(H - grid(mid[k], 0.)); HT = grid(half[k], 1.)
    Ltot = s[-1]; s0, s1 = [a * Ltot for a in cfg["s_range"]]
    band = np.maximum(cl - dD, dD - (cl + t))                    # <0: duvar
    along = np.maximum(s0 - U, U - s1)
    trough = np.maximum.reduce([band, along, cfg["trough_cover"] * HW - Q])
    slab = V - (HT + cl + t)
    fill = np.maximum.reduce([cl - dD, dD - cfg["fill_mm"], along, slab, -Q + .55 * HW, dF + dD - cfg["fill_mm"]])
    body = np.minimum(trough, fill)
    for a in cfg["clips"]:
        arm = np.maximum.reduce([band, np.abs(U - a * Ltot) - cfg["clip_w_mm"] / 2, np.minimum(-Q, (HT - cfg["lip_mm"]) - V)])
        body = np.minimum(body, arm)
    # havalandirma: yan duvarda ve kulaga bakan yuzde
    r = cfg["vent_d_mm"] / 2; nv = 0
    if r > 0:
        for j, a in enumerate(np.arange(s0 + 4, s1 - 4, cfg["vent_step_mm"] / 2)):
            if j % 2 == 0:
                if min((abs(a - b * Ltot) for b in cfg["clips"]), default=99) < cfg["clip_w_mm"] / 2 + .5: continue   # klips kokunu delme
                hole = np.sqrt((U - a) ** 2 + (Q - .48 * HW) ** 2) - r
            else:
                hole = np.maximum(np.sqrt((U - a) ** 2 + (H - grid(mid[k], 0.)) ** 2) - r, -Q)
            body = np.maximum(body, -hole); nv += 1
    if cfg["ear_arm"]:
        arm = ear_arm(F, hair, cfg["skin_gap_mm"], cfg["ear_arm"], [np.arange(k) * p + l for k, l in zip(shape, lo)], c0, E0, p, shape)
        k_ = 2.0; bb = np.clip(body, -9, 9); w_ = np.clip(.5 + .5 * (arm - bb) / k_, 0, 1)      # yumusak birlesim: boyunda kalinlik
        body = np.where(np.abs(arm - bb) < k_, arm * (1 - w_) + bb * w_ - k_ * w_ * (1 - w_), np.minimum(arm, bb)).astype(np.float32)
        dF = np.where(hair, signed(F & ~hair, p), dF)              # aski sacin altindan gecer; deriye yine giremez
        body = np.maximum(body, cl - dD)
    body = np.maximum(body, cfg["skin_gap_mm"] - dF)
    # yumusat, 1.2 mm'den ince yerleri sil, en buyuk parca
    sm = ndimage.gaussian_filter(np.clip(body, -3, 3), .35 / p)
    M = sm < 0; core = ndimage.distance_transform_edt(M) * p > .55
    M = (ndimage.distance_transform_edt(~core) * p <= .6) & M
    lab, n = ndimage.label(M); M = lab == 1 + int(np.argmax(np.bincount(lab.ravel())[1:]))
    M = ndimage.gaussian_filter(np.clip(signed(M, p), -3, 3), .5 / p)
    sm = np.maximum(sm, M - .1)
    sm = np.maximum.reduce([sm, cl - dD, cfg["skin_gap_mm"] - dF])
    sm[[0, -1]] = 3; sm[:, [0, -1]] = 3; sm[:, :, [0, -1]] = 3
    v, f, _, _ = measure.marching_cubes(sm, 0.0, allow_degenerate=False)
    out = trimesh.Trimesh(v * p + lo, f[:, ::-1], process=True)
    trimesh.smoothing.filter_taubin(out, iterations=6)
    return KU.largest_body(out), {"vents": nv, "centreline_mm": round(float(Ltot), 1), "dev_half_width_mm": [round(float(a), 1) for a in (hw[len(hw) // 4], hw[int(len(hw) * .6)])],
                                  "dev_half_thick_mm": round(float(np.median(half)), 2)}

def make(scan, dev, cfg=None):
    cf = json.loads(json.dumps(DEF)); KU.deep_update(cf, cfg or {})
    for k in ("hair", "ear_arm"):
        if cfg and cfg.get(k, 1) is None: cf[k] = None
    dev = KU.prepare_device(dev); info = {}; ref = frame(dev, cf["outward"])   # sac ve aski bolgeleri ilk konumun eksenine gore
    if cf["place"]: dev, info = place(scan, dev, cf)
    shell, st = build(scan, dev, cf, ref)
    return shell, dev, {"placement": info, "shell": st, "params": cf}

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--scan", required=True); ap.add_argument("--device", required=True)
    ap.add_argument("--config"); ap.add_argument("--out", default="cikti"); a = ap.parse_args()
    t0 = time.time(); os.makedirs(a.out, exist_ok=True)
    sh, dv, rep = make(KU.load_mesh(a.scan, "auto"), KU.load_mesh(a.device, "auto"), json.load(open(a.config)) if a.config else None)
    sh.export(os.path.join(a.out, "kilif.stl")); dv.export(os.path.join(a.out, "cihaz_yeni_konum.stl"))
    rep["shell"].update(watertight=bool(sh.is_watertight), volume_mm3=round(float(sh.volume), 1), PLA_g=round(float(sh.volume) * 1.24e-3, 2),
                        bbox_mm=np.round(sh.extents, 1).tolist(), genus=int((2 - sh.euler_number) / 2)); rep["runtime_s"] = round(time.time() - t0, 1)
    json.dump(rep, open(os.path.join(a.out, "rapor.json"), "w"), indent=1); print(json.dumps({k: rep[k] for k in ("placement", "shell", "runtime_s")}, indent=1))
