"""Test icin sentetik kulak taramalari ve cihaz modelleri uretir (gercek veri yerine)."""
import numpy as np, trimesh, manifold3d as mf, os, json, sys

def heightfield(fn, xr, yr, step=0.5):
    xs = np.arange(*xr, step); ys = np.arange(*yr, step)
    X, Y = np.meshgrid(xs, ys, indexing="ij"); Z = fn(X, Y)
    V = np.c_[X.ravel(), Y.ravel(), Z.ravel()]
    nx, ny = X.shape; idx = np.arange(nx * ny).reshape(nx, ny)
    a, b, c, d = idx[:-1, :-1].ravel(), idx[1:, :-1].ravel(), idx[1:, 1:].ravel(), idx[:-1, 1:].ravel()
    F = np.r_[np.c_[a, b, c], np.c_[a, c, d]]
    return trimesh.Trimesh(V, F)

def to_tm(m):
    g = m.to_mesh(); return trimesh.Trimesh(g.vert_properties[:, :3], g.tri_verts)

def bte_device(length=42, r0=5.5, r1=4.0, bend=35, flat=0.75):
    """Muz seklinde BTE islemci: yay boyunca degisen yaricapli kurelerin ardisik hull'u."""
    k = 14; parts = []
    R = length / np.radians(bend)
    for i in range(k):
        a = np.radians(-bend / 2 + bend * i / (k - 1))
        c = [R * np.sin(a), 0, R * (1 - np.cos(a)) - 0]
        r = r0 + (r1 - r0) * i / (k - 1)
        parts.append(mf.Manifold.sphere(r, 32).scale([1, flat, 1]).translate(c))
    body = mf.Manifold()
    for a, b in zip(parts[:-1], parts[1:]):
        body = body + mf.Manifold.batch_hull([a, b])
    return to_tm(body)

def box_device():
    b = mf.Manifold.cube([34, 9, 12], True)
    return to_tm(mf.Manifold.minkowski_sum(b, mf.Manifold.sphere(2.0, 16)) if hasattr(mf.Manifold, "minkowski_sum")
                 else mf.Manifold.batch_hull([mf.Manifold.sphere(2, 16).translate([sx*17, sy*4.5, sz*6])
                                              for sx in (-1,1) for sy in (-1,1) for sz in (-1,1)]))

def scan_a():  # acik yuzey: kulak kepcesi kokunun ust kenari + egriligi
    f = lambda X, Y: -9 + 0.006 * X**2 + 2.2*np.sin(X/7.0) - 3.5*np.exp(-(Y/5.0)**2) + 0.05*Y
    return heightfield(f, (-35, 35), (-20, 20))

def scan_b():  # kapali kalip (silikon kulak kalibi taranmis gibi)
    m = trimesh.creation.icosphere(5, 1.0)
    v = m.vertices * [30, 14, 18]
    v[:, 2] += 3.0*np.sin(v[:, 0]/6.0) + 2.0*np.cos(v[:, 1]/4.0)
    m = trimesh.Trimesh(v, m.faces); m.apply_translation([0, 0, -27]); return m

if __name__ == "__main__":
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    rng = np.random.default_rng(3)
    Rr = trimesh.transformations.random_rotation_matrix(rng.random(3))
    sa = scan_a(); sa.export(f"{out}/tarama_A_acik.stl")
    sb = scan_b(); sb.export(f"{out}/tarama_B_kalip.stl")
    d1 = bte_device(); d1.apply_translation([0, 0, 3]); d1.export(f"{out}/cihaz_1_bte.stl")
    d2 = box_device(); d2.apply_translation([0, 0, 6]); d2.export(f"{out}/cihaz_2_kutu.stl")
    # dondurulmus + cihaz farkli yerde: landmark hizalama testi
    sa_r = sa.copy(); sa_r.apply_transform(Rr); sa_r.export(f"{out}/tarama_A_donuk.stl")
    d1_far = bte_device(); d1_far.apply_translation([80, -40, 25])
    lm_dev = np.array([[-20, 0, 2], [20, 0, 2], [0, 0, 8], [0, 3, 3]], float)
    lm_dev_far = lm_dev + [80, -40, 25]
    lm_scan = (Rr[:3, :3] @ (lm_dev + [0, 0, 3]).T).T + Rr[:3, 3] + rng.normal(0, 0.4, (4, 3))  # 0.4 mm tiklama hatasi
    d1_far.export(f"{out}/cihaz_1_uzakta.stl")
    n = (Rr[:3, :3] @ [0, 0, -1]).tolist()
    json.dump({"contact_dir": n, "alignment": {"mode": "landmarks", "device_points": lm_dev_far.tolist(),
               "scan_points": lm_scan.tolist()}}, open(f"{out}/ayar_landmark.json", "w"), indent=2)
    print("ok", d1.is_watertight, d2.is_watertight, sb.is_watertight)
