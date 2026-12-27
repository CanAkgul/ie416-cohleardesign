#!/usr/bin/env python3
"""
kilif_eyer.py - SolidWorks'teki "kulak kalip" tasarimindan uretilen duzeltilmis kilif (IE416 Grup 8)

Tasarim mantigi SolidWorks kalibiyla ayni: cihazin ic kenari ile kulagin ustu arasina oturan,
yan yuzleri duz kesimli, cihazi iki yandan kavrayan tek parca blok. Duzeltilenler:
  1) cihaz kulagin icinden gecmeyecek sekilde kaydirilir (kanca kulagin onunde, govde arkasinda kalir)
  2) blok deriye 'skin_gap_mm', cihaza 'clearance_mm' kadar pay birakir
  3) sac yuzunden delinen yan duvar tam kalinlikta kapanir, ince uclar silinir
  4) cihazin disari kaymamasi icin ortada bir klips vardir

  python kilif_eyer.py --scan kulak.stl --device cihaz.stl --block kulak_kalip.stl --out cikti
Uc dosya da SolidWorks montajindaki konumuyla disa aktarilmis olmali.
"""
import argparse, json, os, time
import numpy as np, trimesh
from scipy import ndimage, optimize
from scipy.spatial import ConvexHull, cKDTree
from scipy.spatial.transform import Rotation
from skimage import measure
import kilif_uret as KU, kilif_besik as KB, kulak_yolu as KY

DEF = {
    "pitch_mm": 0.25, "clearance_mm": 0.2, "skin_gap_mm": 0.3, "wall_mm": 1.8,
    "outward": [0.132, -0.319, 0.939],
    "hair": {"y_min": 10.0, "h_max": 3.0, "soft_mm": 3.0},      # sac bolgesi; tarama yuzeyi soft_mm kadar ezilebilir
    # yerlestirme (cihaz merkezli yerel eksende, mm)
    "ear_center": [11.0, -1.0], "saddle_r": 14.0, "saddle_wall_mm": 1.6, "max_rot_deg": 15.0, "max_out_mm": 2.5,
    "starts": [[0, 0, 0, 0, 0, 0], [2, 4, -1, 0, 0, 0], [3, 5, 0, 0, 0, 3]],
    "sweep_mm": 10.0, "fill_mm": 11.0,      # blok kulaga dogru en fazla bu kadar uzatilir
    "grow_mm": 0.8,                          # blok dis hattinin buyutulmesi
    "clip": {"pos": 0.5, "width_mm": 7.0, "lip_mm": 0.6, "wall_mm": 1.6},   # null = klips yok
    "vent_d_mm": 3.0,
    # on kol: cihaz kancasinin ucunu saran kovan + kulagin onunde asagi inen serit; null = yok
    "front_arm": None,
    # kulagin altindan gecen elastik halka icin iki delik kulagi [one, yukari, disari] mm, ilk konumdaki eksende; null = yok
    # v5: {"at": [[25.0, 8.0, 3.0], [3.5, -5.0, -3.0]], "r_out_mm": 3.0, "thick_mm": 3.2, "hole_d_mm": 2.4}
    "lugs": None,
    # v6: kulak kokunu saran kollar [one, yukari, disari] mm, ilk konumdaki eksende; null = yok (v4)
    "wrap": {"r_mm": 2.2, "gap_mm": 0.3, "back_len_mm": 0, "back_start": [4.5, -3.0, -1.8],
             "front": [[24.0, 9.0, 3.0], [26.0, 3.0, 4.0], [25.8, -2.0, 4.0]],
             # blogun kulak ile kafa arasinda kalan sivri ucu: one > ilk ve yukari < ikinci olan kisim atilir
             "trim": [6.5, 3.0],
             # onun yerine kulak ile kafa arasina giren yuvarlak dil; disari devrilmeyi bu engeller
             "tongue": [[4.5, -2.5, -2.0], [8.5, -1.8, -2.9], [12.5, -1.0, -3.6]], "tongue_r_mm": 1.7,
             "via": [[30, -20, 3], [24, -48, 5], [14, -53, 2], [4, -35, -6]]},
}

def place(scan, dev, cfg):
    p = .4; c, E = KB.frame(dev, cfg["outward"]); lo, sh, F, hair = KB.skin_fields(scan, dev, cfg, c, E, 16, p)
    sk, raw = KB.signed(F & ~hair, p), KB.signed(F, p)
    np.random.seed(0); L = (dev.sample(4000) - c) @ E.T
    hook = (L[:, 0] > 14) & (L[:, 1] < 13); ec = cfg["ear_center"]
    sad = (L[:, 0] > -1) & (L[:, 1] > 1) & ~hook & (np.hypot(L[:, 0] - ec[0], L[:, 1] - ec[1]) < cfg["saddle_r"]); leg = ~hook & ~sad
    f = lambda q, A: KB._interp(A, q @ E + c, lo, p)
    T = lambda x, Q: Rotation.from_rotvec(x[3:] / 20).apply(Q) + x[:3]
    pen = lambda q, n: np.mean(np.maximum(n - f(q, sk), 0) ** 2)
    def cost(x):
        a = np.degrees(np.linalg.norm(x[3:] / 20))
        return (800 * pen(T(x, L[hook]), .3) + 600 * pen(T(x, L[sad]), cfg["saddle_wall_mm"]) + 800 * pen(T(x, L[leg]), .3)
                + 15 * np.mean(np.maximum(-f(T(x, L[~hook]), raw) - 2, 0) ** 2) + .03 * (x[:2] @ x[:2])
                + 4 * max(abs(x[2]) - cfg["max_out_mm"], 0) ** 2 + 10 * max(a - cfg["max_rot_deg"], 0) ** 2)
    x = min((optimize.minimize(cost, np.array(s, float) + 1e-3, method="Powell", options=dict(maxiter=25, ftol=1e-4)) for s in cfg["starts"]), key=lambda o: o.fun).x
    M = np.eye(4); R = E.T @ Rotation.from_rotvec(x[3:] / 20).as_matrix() @ E; M[:3, :3] = R; M[:3, 3] = c - R @ c + x[:3] @ E
    r = lambda x: {k: round(float(f(T(x, L[m]), sk).min()), 2) for k, m in (("kanca", hook), ("eyer", sad), ("govde", leg))}
    return M, {"shift_mm": round(float(np.linalg.norm(x[:3])), 1), "rot_deg": round(float(np.degrees(np.linalg.norm(x[3:] / 20))), 1),
               "deriye_en_yakin_once_mm": r(np.zeros(6)), "deriye_en_yakin_sonra_mm": r(x)}

def smin(a, b, k):
    w = np.clip(.5 + .5 * (a - b) / k, 0, 1); return a * (1 - w) + b * w - k * w * (1 - w)

def build(scan, dev, block, cfg, ref, skin=None):
    """dev ve block yeni konumda; ref = ilk konumdaki eksen (sac bolgesi icin)."""
    p, cl, gap, t = cfg["pitch_mm"], cfg["clearance_mm"], cfg["skin_gap_mm"], cfg["wall_mm"]
    c0, E0 = ref; m = 13; lo, shape, F, hair = KB.skin_fields(scan, dev, cfg, c0, E0, m, p)
    dF = np.where(hair, KB.signed(F, p) + cfg["hair"]["soft_mm"], KB.signed(F & ~hair, p)).astype(np.float32); dF = np.minimum(dF, KB.signed(F & ~hair, p))
    D = KU.occupancy_closed(dev, lo, p, shape); dD = KB.signed(D, p)
    near = np.argwhere(np.abs(dD - cl) < 3 * p); q = near * p + lo
    _, dd, _ = KU.closest_chunked(KU.safe_simplify(dev, 20000), q); dD[tuple(near.T)] = np.where(D[tuple(near.T)], -dd, dd)
    near = np.argwhere((np.abs(dF) < 3 * p) & ~hair & (dD < m) & (dD > 0)); q = near * p + lo
    _, dd, _ = KU.closest_chunked(KB.crop(scan, dev, m), q); dF[tuple(near.T)] = np.where(F[tuple(near.T)], -dd, dd)
    c, E = KB.frame(dev, cfg["outward"]); ax = [np.arange(k) * p + l for k, l in zip(shape, lo)]
    lin = lambda e, o: ((ax[0] - o[0])[:, None, None] * e[0] + (ax[1] - o[1])[None, :, None] * e[1] + (ax[2] - o[2])[None, None, :] * e[2]).astype(np.float32)
    # SolidWorks blogunun dis hatti (disbukey), kulaga dogru uzatilmis
    H = ConvexHull(block.vertices); eq = np.unique(np.round(H.equations, 2), axis=0)
    ear = c0 + cfg["ear_center"][0] * E0[0] + cfg["ear_center"][1] * E0[1]
    v = ear - block.vertices[H.vertices].mean(0); v -= (v @ E[2]) * E[2]; v /= np.linalg.norm(v)
    env = np.full(shape, -99, np.float32); w = float(cfg["sweep_mm"])
    # bir yari uzayin v boyunca suprulmesi: n.v>0 olan yuzler ileri kayar
    for a in eq:
        env = np.maximum(env, lin(a[:3], np.zeros(3)) + np.float32(a[3] - max(a[:3] @ v, 0) * w - cfg["grow_mm"]))
    # kalinlik: cihazin iki yaninda duvar kadar
    xy, hw, s, N = KB.centreline(dev, c, E, None)
    X, Y, Z = (lin(e, c) for e in E); work = dD < cfg["fill_mm"] + 2
    XY = np.c_[X[work], Y[work]]; k = cKDTree(xy).query(XY)[1]
    grid = lambda val, fl: (lambda A: (A.__setitem__(work, val), A)[1])(np.full(shape, fl, np.float32))
    U = grid(s[k], -99.); Q = grid(np.einsum("ij,ij->i", XY - xy[k], N[k]), -99.)
    L = (KU.surface_points(dev, .4) - c) @ E.T; kk = cKDTree(xy).query(L[:, :2])[1]
    idx = np.round(np.linspace(0, len(s) - 1, 60)).astype(int); r = [L[np.abs(s[kk] - s[i]) < 1.0][:, 2] for i in idx]
    mid = np.interp(s, s[idx], ndimage.gaussian_filter1d([(a.max() + a.min()) / 2 for a in r], 1.5)); half = np.interp(s, s[idx], ndimage.gaussian_filter1d([np.ptp(a) / 2 for a in r], 1.5))
    V = np.abs(Z - grid(mid[k], 0.)); HT = grid(half[k], 1.)
    body = np.maximum.reduce([env, V - (HT + cl + t), dD - cfg["fill_mm"], dD + dF - cfg["fill_mm"], cl - dD, -Q - 1.0])
    bl = (block.vertices - c) @ E.T; ub = s[cKDTree(xy).query(bl[:, :2])[1]]; u0, u1 = np.percentile(ub, [3, 97]); info = {"blok_boyu_mm": round(float(u1 - u0), 1)}
    if cfg["clip"]:
        k_ = cfg["clip"]; uc = u0 + k_["pos"] * (u1 - u0)
        arm = np.maximum.reduce([np.maximum(cl - dD, dD - cl - k_["wall_mm"]), np.abs(U - uc) - k_["width_mm"] / 2, np.minimum(-Q, HT - k_["lip_mm"] - V)])
        body = smin(body, arm, 1.5)
    if cfg["front_arm"]:
        a_ = cfg["front_arm"]; arm = KB.ear_arm(F, hair, gap, a_, ax, c0, E0, p, shape)
        sleeve = np.maximum(dD - cl - a_["sleeve_wall_mm"], s[-1] - a_["sleeve_mm"] - U)
        body = smin(smin(body, arm, 2.0), sleeve, 2.0)
    if cfg["vent_d_mm"]:
        for a in np.arange(u0 + 3.5, u1 - 2, 6.0):                 # yatak tabanindan kulaga dogru havalandirma
            body = np.maximum(body, -np.maximum(np.sqrt((U - a) ** 2 + (Z - grid(mid[k], 0.)) ** 2) - cfg["vent_d_mm"] / 2, -Q))
    holes = np.full(shape, 99, np.float32)
    if cfg["lugs"]:
        l_ = cfg["lugs"]; Z0 = lin(E0[2], c0)
        for q_ in l_["at"]:
            rr = np.hypot(lin(E0[0], c0) - q_[0], lin(E0[1], c0) - q_[1])
            body = smin(body, np.maximum(rr - l_["r_out_mm"], np.abs(Z0 - q_[2]) - l_["thick_mm"] / 2), 1.2)
            holes = np.minimum(holes, np.maximum(rr - l_["hole_d_mm"] / 2, np.abs(Z0 - q_[2]) - l_["thick_mm"]))
    body = np.maximum.reduce([body, cl - dD, gap - dF])
    if cfg["wrap"]:
        w_ = cfg["wrap"]
        if w_["trim"]:
            body = np.maximum(body, np.minimum(lin(E0[0], c0) - w_["trim"][0], w_["trim"][1] - lin(E0[1], c0)))
        paths = [KY.front_path(skin, w_)] + ([KY.back_path(skin, w_)] if w_["back_len_mm"] else []); r_ = w_["r_mm"]; radii = [r_] * len(paths)
        if w_["tongue"]:
            paths.append(KY.front_path(skin, dict(w_, front=w_["tongue"], r_mm=w_["tongue_r_mm"]))); radii.append(w_["tongue_r_mm"])
        allp = np.vstack(paths); lo_n = np.maximum(np.ceil((lo - allp.min(0) + r_ + 3) / p), 0).astype(int)
        hi_n = np.maximum(np.ceil((allp.max(0) + r_ + 3 - lo) / p) - np.array(shape) + 1, 0).astype(int)
        pad = lambda a, v: np.pad(a, list(zip(lo_n, hi_n)), constant_values=v)
        inside = pad(np.ones(shape, bool), False); body, dD, dF, holes = pad(body, 99), pad(dD, 99), pad(dF, 99), pad(holes, 99)
        lo = lo - lo_n * p; shape = body.shape; tube = np.full(shape, 99, np.float32)
        for w, rk in zip(paths, radii):
            a0 = np.maximum(((w.min(0) - r_ - 4 - lo) / p).astype(int), 0); a1 = np.minimum(((w.max(0) + r_ + 4 - lo) / p).astype(int) + 1, shape)
            sl = tuple(slice(i, j) for i, j in zip(a0, a1)); g = np.stack(np.meshgrid(*[np.arange(i, j) * p + o for i, j, o in zip(a0, a1, lo)], indexing="ij"), -1)
            fine = np.stack([np.interp(np.linspace(0, len(w) - 1, 400), np.arange(len(w)), w[:, k]) for k in range(3)], 1)
            tube[sl] = np.minimum(tube[sl], (cKDTree(fine).query(g.reshape(-1, 3))[0].reshape(g.shape[:3]) - rk))
            new = ~inside[sl]; f = dF[sl]; f[new] = skin.dist(g[new]); dF[sl] = f; inside[sl] = True
        body = np.maximum.reduce([smin(body, tube, 2.5), cl - dD, gap - dF])
    sm = ndimage.gaussian_filter(np.clip(body, -3, 3), .4 / p); M = sm < 0
    core = ndimage.distance_transform_edt(M) * p > .65; M = (ndimage.distance_transform_edt(~core) * p <= .7) & M
    lab, _ = ndimage.label(M); M = lab == 1 + int(np.argmax(np.bincount(lab.ravel())[1:]))
    sm = np.maximum(sm, ndimage.gaussian_filter(np.clip(KB.signed(M, p), -3, 3), .5 / p) - .1)
    sm = np.maximum.reduce([sm, cl - dD, gap - dF, -holes])
    sm[[0, -1]] = 3; sm[:, [0, -1]] = 3; sm[:, :, [0, -1]] = 3
    vv, ff, _, _ = measure.marching_cubes(sm, 0.0, allow_degenerate=False)
    out = trimesh.Trimesh(vv * p + lo, ff[:, ::-1], process=True); trimesh.smoothing.filter_taubin(out, iterations=8)
    return KU.largest_body(out), info

def make(scan, dev, block, cfg=None):
    cf = json.loads(json.dumps(DEF)); KU.deep_update(cf, cfg or {})
    for k in ("clip", "hair", "front_arm", "lugs", "wrap"):
        if cfg and cfg.get(k, 1) is None: cf[k] = None
    ref = KB.frame(dev, cf["outward"]); M, info = place(scan, dev, cf)
    d, b = dev.copy(), block.copy(); d.apply_transform(M); b.apply_transform(M)
    sh, st = build(scan, d, b, cf, ref, KY.Skin(scan, dev) if cf["wrap"] else None)
    return sh, d, {"yerlestirme": info, "kilif": st, "ayar": cf, "donusum": M.round(5).tolist()}

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    for a in ("--scan", "--device", "--block"): ap.add_argument(a, required=True)
    ap.add_argument("--config"); ap.add_argument("--out", default="cikti"); a = ap.parse_args(); t0 = time.time(); os.makedirs(a.out, exist_ok=True)
    sh, dv, rep = make(*(KU.load_mesh(f, "mm") for f in (a.scan, a.device, a.block)), json.load(open(a.config)) if a.config else None)
    sh.export(os.path.join(a.out, "kilif.stl")); dv.export(os.path.join(a.out, "cihaz_yeni_konum.stl"))
    rep["kilif"].update(watertight=bool(sh.is_watertight), hacim_mm3=round(float(sh.volume), 1), PLA_g=round(float(sh.volume) * 1.24e-3, 2), olcu_mm=np.round(sh.extents, 1).tolist())
    rep["sure_s"] = round(time.time() - t0, 1); json.dump(rep, open(os.path.join(a.out, "rapor.json"), "w"), indent=1, ensure_ascii=False)
    print({k: rep[k] for k in ("yerlestirme", "kilif", "sure_s")})
