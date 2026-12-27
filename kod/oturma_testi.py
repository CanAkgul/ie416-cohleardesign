#!/usr/bin/env python3
"""Kilif + cihaz kulakta duruyor mu? Yari-statik oturma testi.

Kati govde, deri = elastik yatak + Coulomb surtunmesi, istege bagli elastik halka (sabit cekis).
Varsayimlar: cihaz 11 g, PLA, deri yatak katsayisi 0.02 N/mm3. Sonuc bir hesaptir, fiziksel denemenin yerini tutmaz.

python3 oturma_testi.py --scan kulak.stl --ref cihaz_ilk_konum.stl --out cikti/ --mu 0 0.15 0.3
"""
import argparse, os
import numpy as np, trimesh
from scipy.spatial.transform import Rotation
from kulak_yolu import Skin, cord_path

LUGS = [[25., 8., 3.], [3.5, -5., -3.]]  # v5 kulakciklari; yalnizca --tension > 0 icin
DEVICE_KG = 0.011
PLA = 1.24e-6  # kg/mm3


def first_contact(skin, w):
    for k in range(4, len(w)):
        if skin.dist(w[k][None])[0] < 1.05 or np.linalg.norm(w[k] - w[0]) > 25:
            return w[k]
    return w[-1]


def settle(skin, P, A, cm, mass, g, mu, tension, pairs, k_skin=.02, steps=400):
    """Yuk 40 adimda biner; (kayma mm, donme derece) dondurur. 14 mm ya da 60 derecede birakir."""
    r0 = P - cm; load = g * mass * 9.81; x = np.zeros(3); R = np.eye(3)
    anchor = np.full(P.shape, np.nan); stiff = k_skin * 150
    for it in range(steps):
        ramp = min(1, (it + 1) / 40); w = r0 @ R.T + cm + x; o = cm + x
        s = skin.dist(w); i = s < 0; anchor[~i] = np.nan
        force, torque = load * ramp, np.zeros(3)
        if i.any():
            n = skin.normal(w[i]); N = k_skin * A[i] * -s[i]
            a = anchor[i]; new = np.isnan(a[:, 0]); a[new] = w[i][new]
            d = w[i] - a; d -= (d * n).sum(1)[:, None] * n
            ft = -k_skin * A[i][:, None] * d; q = np.linalg.norm(ft, axis=1); slip = q > mu * N
            if slip.any():
                ft[slip] *= (mu * N[slip] / q[slip])[:, None]
                a[slip] = w[i][slip] + ft[slip] / (k_skin * A[i][slip])[:, None]
            anchor[i] = a; fc = N[:, None] * n + ft
            force = force + fc.sum(0); torque = np.cross(w[i] - o, fc).sum(0)
            stiff = max(k_skin * A[i].sum(), k_skin * 30)
        if tension:
            for at, to in pairs:
                q = R @ (at - cm) + o; v = to - q; l = np.linalg.norm(v)
                f = max(tension + .01 * (l - np.linalg.norm(to - at)), 0) * ramp * v / l
                force = force + f; torque = torque + np.cross(q - o, f)
        dx = force / stiff * .5; dr = torque / (stiff * 150) * .5
        l = max(np.linalg.norm(dx) / .25, np.linalg.norm(dr) / .02, 1); dx /= l; dr /= l
        x = x + dx; R = Rotation.from_rotvec(dr).as_matrix() @ R
        ang = np.degrees(np.linalg.norm(Rotation.from_matrix(R).as_rotvec()))
        if np.linalg.norm(x) > 14 or ang > 60:
            break
        if it > 60 and np.linalg.norm(dx) < 2e-4 and np.linalg.norm(dr) < 2e-5:
            break
    return np.linalg.norm(x), ang


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scan", required=True); ap.add_argument("--ref", required=True, help="cihazin ilk konumu")
    ap.add_argument("--out", required=True, help="kilif_eyer.py cikti klasoru")
    ap.add_argument("--tension", type=float, nargs="+", default=[0], help="v5 halkasinin cekisi, N; halkasiz kilifta 0")
    ap.add_argument("--k-skin", type=float, default=.02, help="deri yatak katsayisi, N/mm3")
    ap.add_argument("--mu", type=float, nargs="+", default=[0, .15, .3])
    a = ap.parse_args(); np.random.seed(0)
    skin = Skin(trimesh.load(a.scan), trimesh.load(a.ref))
    D = trimesh.load(os.path.join(a.out, "cihaz_yeni_konum.stl")); K = trimesh.load(os.path.join(a.out, "kilif.stl"))
    P = np.vstack([D.sample(3000), K.sample(3000)]); A = np.r_[np.full(3000, D.area / 3000), np.full(3000, K.area / 3000)]
    mk = K.volume * PLA; m = DEVICE_KG + mk; cm = (D.center_mass * DEVICE_KG + K.center_mass * mk) / m
    pairs = []
    if max(a.tension) > 0:
        front, back = (np.array(q) - [0, 1.2, 0] for q in LUGS)
        w = cord_path(skin, front, back, [[30, -20, 3], [24, -48, 5], [14, -53, 2], [4, -35, -6]])
        print("halka yolu %.0f mm" % np.linalg.norm(np.diff(w, axis=0), axis=1).sum())
        pairs = [(w[0], first_contact(skin, w)), (w[-1], first_contact(skin, w[::-1]))]
    down, out, bk = -skin.E[1], skin.E[2], -skin.E[0]; h = .7
    cases = {"dik": down, "one 45": h * (down - bk), "arkaya 45": h * (down + bk), "disari 45": h * (down + out), "yan yatis": out,
             "sirtustu": bk, "ters": -down, "2g disari": down + 2 * out, "3g arkaya": down + 3 * bk, "3g yukari": -3 * down}
    for T in a.tension:
        for mu in a.mu:
            print("\ncekis %.2f N, surtunme %.2f" % (T, mu))
            for name, g in cases.items():
                s, r = settle(skin, P, A, cm, m, g, mu, T, pairs, a.k_skin)
                print("  %-10s kayma %4.1f mm  donme %3.0f  %s" % (name, s, r, "DUSUYOR" if s > 8 or r > 35 else "duruyor" if s < 3 and r < 12 else "oynuyor"), flush=True)


if __name__ == "__main__":
    main()
