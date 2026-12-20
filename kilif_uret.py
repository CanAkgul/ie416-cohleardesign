#!/usr/bin/env python3
"""
kilif_uret.py  -  Genellestirilmis koklear implant (BTE) ergonomik kilif ureticisi
IE416 Grup 8

Herhangi bir kulak/kulak-arkasi tarama meshi + herhangi bir cihaz modeli (STL/OBJ/PLY)
alir, ikisinin arasindaki boslugu dolduran, cihazi snap-fit ile tutan, cilde birebir
oturan, havalandirma delikli, baskiya hazir bir kilif (STL) uretir.

Akis:
  1) Yukle + birim kontrolu (m -> mm) + tarama temizligi
  2) Hizalama: as_is | matrix (4x4) | landmarks (>=3 nokta cifti, Kabsch)
     + istege bagli "settle": cihazi temas yonunde (n) kaydirip cilde hedef bosluga oturt
  3) n ekseni +z olacak sekilde yerel cerceve, ROI kirpma, voksel izgara
  4) Voksel/mesafe-alani (EDT) islemleri:
        dis_govde  = cihaz + (bosluk + duvar)
        kopru      = dis_govdenin izdusumu, cihazdan cilde kadar n boyunca uzatilir
        cilt       = taramanin "otesi" bloklanir  -> kopru cilde birebir oturur
        oyuk       = cihaz + bosluk (clearance)
        sarma      = cihaz kalinliginin 'wrap' orani kadar sarilir (>0.5 -> snap alt-kesiti)
        delikler   = cilt tarafinda altigen havalandirma kanallari
  5) Yumusatma (SDF + Gauss) + marching cubes + Taubin -> mesh
  6) Kontroller: watertight, hacim/kutle, min duvar, cihaz-kilif bosluk, en iyi baski yonu
  7) Cikti: kilif.stl, hizalanmis_cihaz.stl, rapor.json, onizleme.png
"""
import argparse, json, os, sys, time
import numpy as np
import trimesh
from scipy import ndimage

DEFAULTS = {
    "units": "auto",              # auto | mm | m | cm
    "mode": "directional",        # directional (tek yonlu kopru) | offset (yonsuz bosluk doldurma)
    "gap_fill_mm": 6.0,           # offset: cihaz-cilt arasi bu mesafeye kadar olan bosluk doldurulur
    "wrap_reach_mm": 8.0,         # offset: cihazin cilde bu mesafedeki kismi duvarla sarilir
    "wrap_angle_deg": 100.0,      # offset: temas yonunden bu aciya kadar sarilir (90 = yari, >90 snap; 180 = tam kilif)
    "contact_dir": "auto",        # cihazdan cilde dogru yon [x,y,z] (hizalama sonrasi koordinatta) ya da "auto"
    "alignment": {"mode": "as_is"},   # as_is | matrix | landmarks
    "settle": {"enabled": True, "gap_mm": None},  # cihaz-cilt arasi en kucuk mesafe; None = clearance + wall (taban kalinligi)
    "pitch_mm": 0.25,             # voksel boyutu (kucuk = hassas ama yavas)
    "clearance_mm": 0.20,         # cihaz ile oyuk arasi bosluk (FDM ~0.2-0.3, SLA ~0.1)
    "wall_mm": 1.6,               # kilif duvar kalinligi
    "wrap": 0.62,                 # cihaz kalinliginin ne kadari sarilsin (0.5 = ekvator; ustu snap)
    "bridge_max_mm": 12.0,        # cilde dogru kopru en fazla bu kadar uzar (taramada delik varsa)
    "skin_offset_mm": 0.0,        # >0: kopru cilde bu kadar bosluk birakir (yumusak dolgu icin)
    "bridge_only_where_skin": True,  # kopru sadece bridge_max icinde cilde ulasan kolonlarda
    "smooth_sigma_vox": 1.0,      # kenar yuvarlatma
    "min_feature_mm": 0.8,        # bundan ince kanat/cikintilar (cilde teget sivri kenarlar) temizlenir
    "taubin_iters": 10,
    "vents": {"enabled": True, "diameter_mm": 1.6, "spacing_mm": 3.6, "edge_margin_mm": 2.5},
    "density_g_cm3": {"PLA": 1.24, "TPU": 1.21, "SLA_resin": 1.15},
    "overhang_deg": 45.0,
}

def deep_update(d, u):
    for k, v in u.items():
        if isinstance(v, dict) and isinstance(d.get(k), dict):
            deep_update(d[k], v)
        else:
            d[k] = v
    return d

def log(*a):
    print("[kilif]", *a, flush=True)

# ---------------------------------------------------------------- 1) yukleme
def load_mesh(path, units):
    m = trimesh.load(path, force="mesh", process=True)
    if isinstance(m, trimesh.Scene):
        m = m.dump(concatenate=True)
    ext = float(np.max(m.extents))
    scale = {"mm": 1.0, "cm": 10.0, "m": 1000.0}.get(units)
    if scale is None:  # auto
        scale = 1000.0 if ext < 1.0 else (10.0 if ext < 15.0 else 1.0)
    if scale != 1.0:
        log(f"{os.path.basename(path)}: olcek x{scale} (mm'ye cevrildi)")
        m.apply_scale(scale)
    m.update_faces(m.nondegenerate_faces())
    m.remove_unreferenced_vertices()
    return m

def kabsch(src, dst):
    src, dst = np.asarray(src, float), np.asarray(dst, float)
    cs, cd = src.mean(0), dst.mean(0)
    H = (src - cs).T @ (dst - cd)
    U, S, Vt = np.linalg.svd(H)
    d = np.sign(np.linalg.det(Vt.T @ U.T))
    D = np.diag([1, 1, d])
    R = Vt.T @ D @ U.T
    T = np.eye(4); T[:3, :3] = R; T[:3, 3] = cd - R @ cs
    rms = float(np.sqrt(np.mean(np.sum(((R @ src.T).T + T[:3, 3] - dst) ** 2, 1))))
    return T, rms

# ---------------------------------------------------------------- 2) hizalama
def align_device(device, scan, cfg, n):
    al = cfg["alignment"]; mode = al.get("mode", "as_is")
    info = {"mode": mode}
    if mode == "matrix":
        T = np.array(al["matrix"], float).reshape(4, 4)
        device.apply_transform(T)
    elif mode == "landmarks":
        T, rms = kabsch(al["device_points"], al["scan_points"])
        device.apply_transform(T); info["landmark_rms_mm"] = rms
        log(f"landmark hizalama RMS = {rms:.2f} mm")
    if cfg["settle"]["enabled"]:
        gap = cfg["settle"]["gap_mm"]
        if gap is None:
            gap = cfg["clearance_mm"] + cfg["wall_mm"]
        # cihaz yuzeyinden yogun ornek; her noktadan n boyunca cilde mesafe (negatif = cilde gomulu)
        pts = np.vstack([device.sample(6000), device.vertices[:2000]])
        L = float(device.extents.max()) + 20.0
        pen_max = cfg["settle"].get("max_penetration_mm", 6.0)
        # taramayi cihazin n-izdusumu etrafina kirp (bellek/hiz)
        P = np.eye(3) - np.outer(n, n)
        ctr = device.bounds.mean(0); rad = float(np.linalg.norm(device.extents)) / 2 + 5
        fc = scan.triangles_center - ctr
        near = np.linalg.norm(fc @ P, axis=1) < rad
        sc = scan.submesh([np.where(near)[0]], append=True) if near.any() else scan
        org = pts - n * L
        locs_l, ridx_l = [], []
        for k0 in range(0, len(pts), 1000):
            lc, ri, _ = sc.ray.intersects_location(org[k0:k0 + 1000], np.tile(n, (len(org[k0:k0 + 1000]), 1)), multiple_hits=True)
            locs_l.append(lc); ridx_l.append(ri + k0)
        locs = np.vstack(locs_l); ridx = np.concatenate(ridx_l)
        if len(ridx):
            t = np.einsum("ij,j->i", locs - org[ridx], n) - L      # nokta -> cilt (n boyunca)
            ok = t > -pen_max
            g = np.full(len(pts), np.inf)
            np.minimum.at(g, ridx[ok], t[ok])
            g = g[np.isfinite(g)]
        else:
            g = np.array([])
        if len(g):
            dmin = float(g.min())
            shift = dmin - gap
            device.apply_translation(n * shift)
            info["settle_shift_mm"] = round(shift, 3)
            info["skin_hit_frac"] = round(len(g) / len(pts), 3)
            log(f"settle: cihaz temas yonunde {shift:+.2f} mm kaydirildi (en yakin cilt {dmin:+.2f} mm idi)")
        else:
            info["settle_warning"] = "cihazdan temas yonunde tarama bulunamadi; contact_dir'i kontrol edin"
            log("UYARI:", info["settle_warning"])
    return info

# ---------------------------------------------------------------- yardimcilar
def rot_to_z(n):
    n = n / np.linalg.norm(n); z = np.array([0, 0, 1.0])
    v = np.cross(n, z); s = np.linalg.norm(v); c = float(n @ z)
    if s < 1e-9:
        return np.eye(3) if c > 0 else np.diag([1, -1, -1.0])
    vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + vx + vx @ vx * ((1 - c) / s ** 2)

def to_idx(pts, origin, pitch, shape):
    ijk = np.round((pts - origin) / pitch).astype(int)
    ok = np.all((ijk >= 0) & (ijk < np.array(shape)), 1)
    return ijk[ok]

def closest_chunked(mesh, pts, chunk=8000):
    """trimesh closest_point'i parca parca cagir (buyuk ucgenli meshlerde bellek patlamasin)."""
    cps, ds, ts = [], [], []
    for k in range(0, len(pts), chunk):
        cp, d, t = trimesh.proximity.closest_point(mesh, pts[k:k + chunk])
        cps.append(cp); ds.append(d); ts.append(t)
    return np.vstack(cps), np.concatenate(ds), np.concatenate(ts)

def surface_points(mesh, max_edge):
    v, f = trimesh.remesh.subdivide_to_size(mesh.vertices, mesh.faces, max_edge=max_edge, max_iter=20)
    return v

def occupancy_closed(mesh, origin, pitch, shape):
    occ = np.zeros(shape, bool)
    ijk = to_idx(surface_points(mesh, pitch * 0.5), origin, pitch, shape)
    occ[tuple(ijk.T)] = True
    return ndimage.binary_fill_holes(occ)

def safe_simplify(m, faces):
    """Gerekirse sadelestir; fast_simplification yoksa/calismazsa (or. Rhino'nun Python 3.9'u) oldugu gibi birak."""
    if len(m.faces) <= faces:
        return m
    try:
        return m.simplify_quadric_decimation(face_count=faces)
    except Exception:
        return m

def largest_body(m):
    """Marching cubes sonrasi kopan minik parcalari at, en buyuk govdeyi tut."""
    parts = m.split(only_watertight=False)
    if len(parts) > 1:
        m = max(parts, key=lambda q: abs(q.volume) if q.is_watertight else q.area * 1e-3)
    m.fix_normals()
    if m.volume < 0:
        m.invert()
    return m

def cav_ring(dist_out, c, t):
    # cihaz etrafindaki asil duvar opening ile asinmasin
    return dist_out <= c + t

# ---------------------------------------------------------------- 3-5) kilif
def build_shell(scan_w, device_w, cfg, n):
    p = cfg["pitch_mm"]; c = cfg["clearance_mm"]; t = cfg["wall_mm"]
    R = rot_to_z(n)
    Tr = np.eye(4); Tr[:3, :3] = R
    scan = scan_w.copy(); scan.apply_transform(Tr)
    dev = device_w.copy(); dev.apply_transform(Tr)

    lo, hi = dev.bounds
    m = c + t + 2 * p
    roi_lo = lo - [m, m, m]
    roi_hi = hi + [m, m, cfg["bridge_max_mm"] + m]
    # taramayi ROI'ye kirp
    keep = np.all((scan.triangles_center > roi_lo - 2) & (scan.triangles_center < roi_hi + 2), 1)
    scan = scan.submesh([np.where(keep)[0]], append=True) if keep.any() else scan
    shape = tuple(np.ceil((roi_hi - roi_lo) / p).astype(int) + 1)
    log(f"izgara {shape} = {np.prod(shape)/1e6:.1f} M voksel, pitch {p} mm")

    D = occupancy_closed(dev, roi_lo, p, shape)                  # cihaz
    dist_out = ndimage.distance_transform_edt(~D, sampling=p)    # cihaza uzaklik
    cav = dist_out <= c                                          # oyuk (kaba; asagida tam mesafe ile duzeltilir)
    outer = dist_out <= c + t                                    # dis govde

    S = np.zeros(shape, bool)
    S[tuple(to_idx(surface_points(scan, p * 0.5), roi_lo, p, shape).T)] = True
    S = ndimage.binary_dilation(S, iterations=1)                 # taramadaki minik bosluklari kapat
    beyond = np.cumsum(outer, axis=2) > 0                        # dis govdenin cilt tarafi kolonlari
    blocked = np.cumsum(S & beyond & ~D, axis=2) > 0             # cilt ve otesi (dolu kabul)

    z = (np.arange(shape[2]) * p + roi_lo[2])[None, None, :]
    zmin, zmax = lo[2], hi[2]
    col_has_skin = (blocked & (z <= zmax + cfg["bridge_max_mm"] + p)).any(axis=2)
    bridge = beyond & ~blocked & (z <= zmax + cfg["bridge_max_mm"])
    if cfg.get("bridge_only_where_skin", True):
        # cilde ulasamayan kolonlarda kopru yapma (bosluga uzanan plaka olusmasin)
        bridge &= col_has_skin[:, :, None]
    leak = (outer.any(axis=2) & ~col_has_skin).sum() / max(outer.any(axis=2).sum(), 1)

    # sarma kesimi kolon bazinda: her (x,y) kolonunda cihazin o noktadaki kalinligina gore
    zz = np.arange(shape[2]) * p + roi_lo[2]
    has = D.any(axis=2)
    zlo_c = np.where(has, zz[np.argmax(D, axis=2)], np.nan)
    zhi_c = np.where(has, zz[shape[2] - 1 - np.argmax(D[:, :, ::-1], axis=2)], np.nan)
    # yerel zarf: cihazin dar boyutu kadar pencerede en ust/en alt (kenar kolonlari ince oldugu icin)
    win = max(3, int(min(hi[0] - lo[0], hi[1] - lo[1]) / p) | 1)
    zhi_e = ndimage.maximum_filter(np.where(has, zhi_c, -1e9), size=win)
    zlo_e = -ndimage.maximum_filter(np.where(has, -zlo_c, -1e9), size=win)
    zc_col = np.where(has, zhi_e - cfg["wrap"] * (zhi_e - zlo_e), np.nan)
    _, (ii, jj) = ndimage.distance_transform_edt(~has, return_indices=True)
    zc_col = zc_col[ii, jj]                                     # cihaz disindaki kolonlar: en yakin kolon
    z_cut = zc_col[:, :, None]
    # kopruyu cildin 3 voksel icine kadar uzat; asil cilt yuzeyi asagida tam mesafeyle kesilir
    blocked_core = np.zeros_like(blocked); blocked_core[:, :, 3:] = blocked[:, :, :-3]
    solid = (outer | bridge | (beyond & blocked & ~blocked_core & (z <= zmax + cfg["bridge_max_mm"]))) & ~blocked_core & (z >= z_cut)
    shell = solid & ~cav

    # havalandirma
    v = cfg["vents"]; n_vents = 0
    if v["enabled"]:
        foot = D.any(axis=2)
        foot = ndimage.binary_erosion(foot, iterations=max(1, int(v["edge_margin_mm"] / p)))
        xs = np.arange(shape[0]) * p; ys = np.arange(shape[1]) * p
        X, Y = np.meshgrid(xs, ys, indexing="ij")
        s = v["spacing_mm"]; r = v["diameter_mm"] / 2
        holes = np.zeros(foot.shape, bool)
        for j, yc in enumerate(np.arange(0, ys[-1] + s, s * np.sqrt(3) / 2)):
            for xc in np.arange((j % 2) * s / 2, xs[-1] + s, s):
                disk = (X - xc) ** 2 + (Y - yc) ** 2 <= r * r
                if disk.any() and np.all(foot[disk]):
                    holes |= disk; n_vents += 1
        zc = (zmin + zmax) / 2
        shell &= ~(holes[:, :, None] & (z > zc))

    # ince kanatlari temizle (baskida kirilir, cildi keser)
    rr = int(round(cfg["min_feature_mm"] / 2 / p))
    if rr > 0:
        ball = ndimage.generate_binary_structure(3, 1)
        ball = ndimage.iterate_structure(ball, rr)
        shell = ndimage.binary_opening(shell, structure=ball) | (shell & cav_ring(dist_out, c, t))

    # en buyuk bilesen
    lab, nl = ndimage.label(shell)
    if nl > 1:
        sizes = ndimage.sum(shell, lab, range(1, nl + 1))
        shell = lab == (1 + int(np.argmax(sizes)))

    # min duvar kalinligi (medial eksen yaklasimi)
    dt = ndimage.distance_transform_edt(shell, sampling=p)
    ridge = (dt == ndimage.maximum_filter(dt, size=3)) & shell & (dt > 0)
    thick = 2 * dt[ridge]
    min_wall = float(np.percentile(thick, 2)) if len(thick) else 0.0

    # SDF + yumusatma + marching cubes
    from skimage import measure
    pad = 2
    sh = np.pad(shell, pad)
    sdf = ndimage.distance_transform_edt(~sh) - ndimage.distance_transform_edt(sh)   # voksel birimi, icerisi <0
    if cfg["smooth_sigma_vox"] > 0:
        sdf = ndimage.gaussian_filter(sdf.astype(np.float32), cfg["smooth_sigma_vox"])
    # oyuk yuzeyini voksel cozunurlugunden bagimsiz yap: cihaza TAM isaretli mesafe (bant icinde)
    band = (np.abs(dist_out - c) <= 2.0 * p) & (ndimage.binary_dilation(shell, iterations=3) | cav)
    bi = np.argwhere(band)
    if len(bi):
        dq = safe_simplify(dev, 60000)
        pts = bi * p + roi_lo
        cpd, dd, tidd = closest_chunked(dq, pts)
        sd = np.einsum("ij,ij->i", pts - cpd, dq.face_normals[tidd])
        vox_out = dist_out[tuple(bi.T)] > 0                                    # yedek isaret: voksel
        sign = np.where(np.abs(sd) > 1e-4, np.sign(sd), np.where(vox_out, 1.0, -1.0))
        d_exact = sign * dd                                                    # >0 cihaz disinda
        cav_sdf = (c - d_exact) / p                                           # >0 => oyuk icinde => kilif disinda
        sub = tuple((bi + pad).T)
        sdf[sub] = np.maximum(sdf[sub], cav_sdf)
    # cilt yuzeyi: taramaya TAM mesafe (bant icinde), blocked tarafi = cilt ici
    band2 = ndimage.binary_dilation(S, iterations=3) & ndimage.binary_dilation(shell, iterations=3)
    bi2 = np.argwhere(band2)
    if len(bi2):
        pts2 = bi2 * p + roi_lo
        cp, dsk, tid = closest_chunked(scan, pts2)
        fn = scan.face_normals[tid] * np.sign(scan.face_normals[tid][:, 2:3] + 1e-12)  # cilt ici = +z tarafi
        side = np.einsum("ij,ij->i", pts2 - cp, fn)
        sgn = np.where(np.abs(side) > 1e-6 * np.maximum(dsk, 1e-9), np.sign(side), np.where(blocked[tuple(bi2.T)], 1.0, -1.0))
        skin_sdf = (sgn * dsk + cfg["skin_offset_mm"]) / p      # >0 => kilif disinda
        sub2 = tuple((bi2 + pad).T)
        sdf[sub2] = np.maximum(sdf[sub2], skin_sdf)
    verts, faces, _, _ = measure.marching_cubes(sdf, 0.0, allow_degenerate=False)
    verts = (verts - pad) * p + roi_lo
    out = trimesh.Trimesh(verts, faces[:, ::-1], process=True)
    if cfg["taubin_iters"]:
        trimesh.smoothing.filter_taubin(out, iterations=cfg["taubin_iters"])
    out = largest_body(out)
    Ti = np.eye(4); Ti[:3, :3] = R.T
    out.apply_transform(Ti)
    stats = {"grid": list(map(int, shape)), "vents": n_vents,
             "min_wall_mm_p2": round(min_wall, 2),
             "columns_without_skin_frac": round(float(leak), 3),
             "skin_contact_area_mm2": round(float((np.diff(blocked.astype(np.int8), axis=2) > 0)[ (solid[:, :, :-1]) ].sum() * p * p), 1)}
    return out, stats

# ---------------------------------------------------------------- 3-5b) yonsuz (offset) kilif
def build_shell_offset(scan, dev, cfg, n=None):
    """Yon gerektirmeyen kilif: cihaz ile cilt arasindaki bosluk, iki yuzeye olan mesafelerin
    toplami ile bulunur (d_cihaz + d_cilt <= gap_fill_mm). Kivrik cihazlarda ve ince kulak
    kepcesi taramalarinda tek yonlu uzatmadan daha dogru. Sarma: cihazin cilde 'wrap_reach_mm'
    mesafedeki kismi duvarla sarilir (yarim kalinligi gecerse snap alt-kesiti olusur)."""
    from skimage import measure
    p = cfg["pitch_mm"]; c = cfg["clearance_mm"]; t = cfg["wall_mm"]
    G = cfg["gap_fill_mm"]; Rw = cfg["wrap_reach_mm"]
    lo, hi = dev.bounds
    m = max(G, Rw) + t + 2
    roi_lo = lo - m; roi_hi = hi + m
    keep = np.all((scan.triangles_center > roi_lo - 2) & (scan.triangles_center < roi_hi + 2), 1)
    if not keep.any():
        raise ValueError("tarama cihazin yakininda degil (hizalamayi kontrol edin)")
    sc = scan.submesh([np.where(keep)[0]], append=True)
    shape = tuple(np.ceil((roi_hi - roi_lo) / p).astype(int) + 1)
    log(f"izgara {shape} = {np.prod(shape)/1e6:.1f} M voksel, pitch {p} mm (offset modu)")
    D = occupancy_closed(dev, roi_lo, p, shape)
    dist_out, idx_d = ndimage.distance_transform_edt(~D, sampling=p, return_indices=True)
    cav = dist_out <= c
    outer = dist_out <= c + t
    S = np.zeros(shape, bool)
    S[tuple(to_idx(surface_points(sc, p * 0.5), roi_lo, p, shape).T)] = True
    S &= ~D                                                   # cihazin icindeki tarama yok sayilir
    d_skin, idx_s = ndimage.distance_transform_edt(~S, sampling=p, return_indices=True)
    # ayni taraf testi: x, cilt yuzeyinin cihazla ayni tarafinda mi?
    grid = np.indices(shape, dtype=np.int32)
    v1 = (grid - idx_s).astype(np.float32)                    # en yakin cilt -> x
    v2 = (idx_d[:, idx_s[0], idx_s[1], idx_s[2]] - idx_s).astype(np.float32)  # en yakin cilt -> ona en yakin cihaz
    del grid
    same = (np.einsum("i...,i...->...", v1, v2) > 0) | (d_skin <= p)
    # sarma acisi: x'in en yakin cihaz noktasindan bakis yonu ile temas yonu n arasindaki aci
    ang_ok = np.ones(shape, bool)
    if n is not None and cfg.get("wrap_angle_deg", 180) < 180:
        nn = np.asarray(n, float) / np.linalg.norm(n)
        proj = np.zeros(shape, np.float32); nrm2 = np.zeros(shape, np.float32)
        for a in range(3):
            ar = np.arange(shape[a], dtype=np.float32).reshape([-1 if k == a else 1 for k in range(3)])
            wa = ar - idx_d[a].astype(np.float32)
            proj += wa * np.float32(nn[a]); nrm2 += wa * wa
            del wa
        ang_ok = proj >= np.float32(np.cos(np.radians(cfg["wrap_angle_deg"]))) * (np.sqrt(nrm2) + 1e-6)
        del proj, nrm2
    del v1, v2, idx_d
    filler = (dist_out + d_skin <= G) & same & ~D
    wall = outer & (d_skin <= Rw) & same
    shell = (filler | wall) & ~cav & same & ang_ok
    # ince kanat temizligi + en buyuk bilesen
    rr = int(round(cfg["min_feature_mm"] / 2 / p))
    if rr > 0:
        ball = ndimage.iterate_structure(ndimage.generate_binary_structure(3, 1), rr)
        shell = ndimage.binary_opening(shell, structure=ball) | (shell & outer)
    lab, nl = ndimage.label(shell)
    if nl > 1:
        sizes = ndimage.sum(shell, lab, range(1, nl + 1))
        shell = lab == (1 + int(np.argmax(sizes)))
    dt = ndimage.distance_transform_edt(shell, sampling=p)
    ridge = (dt == ndimage.maximum_filter(dt, size=3)) & shell & (dt > 0)
    thick = 2 * dt[ridge]
    min_wall = float(np.percentile(thick, 2)) if len(thick) else 0.0
    pad = 2
    sh = np.pad(shell, pad)
    sdf = ndimage.distance_transform_edt(~sh) - ndimage.distance_transform_edt(sh)
    sdf = ndimage.gaussian_filter(sdf.astype(np.float32), cfg["smooth_sigma_vox"])
    # cihaz yuvasi: tam mesafe
    band = (np.abs(dist_out - c) <= 2.0 * p) & ndimage.binary_dilation(shell, iterations=3)
    bi = np.argwhere(band)
    if len(bi):
        dq = safe_simplify(dev, 60000)
        pts = bi * p + roi_lo
        cpd, dd, tidd = closest_chunked(dq, pts)
        sd = np.einsum("ij,ij->i", pts - cpd, dq.face_normals[tidd])
        sign = np.where(np.abs(sd) > 1e-4, np.sign(sd), np.where(dist_out[tuple(bi.T)] > 0, 1.0, -1.0))
        sub = tuple((bi + pad).T)
        sdf[sub] = np.maximum(sdf[sub], (c - sign * dd) / p)
    # cilt yuzeyi: tam mesafe, isaret = ayni taraf testi
    band2 = (d_skin <= 3 * p) & ndimage.binary_dilation(shell, iterations=3)
    bi2 = np.argwhere(band2)
    if len(bi2):
        pts2 = bi2 * p + roi_lo
        _, dsk, _ = closest_chunked(sc, pts2)
        sgn = np.where(same[tuple(bi2.T)], -1.0, 1.0)            # +: cildin otesi
        sub2 = tuple((bi2 + pad).T)
        sdf[sub2] = np.maximum(sdf[sub2], (sgn * dsk + cfg["skin_offset_mm"]) / p)
    verts, faces, _, _ = measure.marching_cubes(sdf, 0.0, allow_degenerate=False)
    verts = (verts - pad) * p + roi_lo
    out = trimesh.Trimesh(verts, faces[:, ::-1], process=True)
    if cfg["taubin_iters"]:
        trimesh.smoothing.filter_taubin(out, iterations=cfg["taubin_iters"])
    out = largest_body(out)
    # cilde gomulu cihaz hacmi (montajda cihaz taramanin icine giriyorsa)
    stats = {"grid": list(map(int, shape)), "vents": 0, "min_wall_mm_p2": round(min_wall, 2),
             "columns_without_skin_frac": 0.0,
             "skin_contact_area_mm2": round(float((shell & (d_skin <= p)).sum() * p * p), 1)}
    return out, stats

# ---------------------------------------------------------------- 6) kontroller
def best_orientation(mesh, overhang_deg):
    res = []
    cth = np.cos(np.radians(90 - overhang_deg))
    for name, up in {"+X": [1,0,0], "-X": [-1,0,0], "+Y": [0,1,0], "-Y": [0,-1,0], "+Z": [0,0,1], "-Z": [0,0,-1]}.items():
        up = np.array(up, float)
        h = mesh.vertices @ up
        fz = mesh.triangles_center @ up
        down = (mesh.face_normals @ up) < -cth
        on_bed = fz < h.min() + 0.3
        res.append((float(mesh.area_faces[down & ~on_bed].sum()), name))
    res.sort()
    return res

def device_gap(shell, device):
    """Cihaz-yuva boslugu: girisim hacmi (boolean, guvenilir) + yuzey mesafeleri."""
    pts = device.sample(4000, return_index=False)
    _, dist, _ = closest_chunked(shell, pts, chunk=1000)
    near = dist < 1.0
    cover = float(near.mean())
    inter = 0.0
    try:
        import manifold3d as mf
        M = lambda t: mf.Manifold(mf.Mesh(vert_properties=np.asarray(t.vertices, np.float32),
                                         tri_verts=np.asarray(t.faces, np.uint32)))
        inter = float((M(shell) ^ M(device)).volume())
    except Exception:
        pass
    gmin = float(dist[near].min()) if near.any() else float("nan")
    if inter > 0.5:
        gmin = -gmin
    return gmin, float(np.median(dist[near])) if near.any() else float("nan"), cover, inter

def preview(scan, dev, shell, path, n):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    R = rot_to_z(n); T = np.eye(4); T[:3, :3] = R          # cilt yonu asagi (-z) gorunsun diye
    flip = np.diag([1, 1, -1, 1.0]) @ np.diag([1, -1, 1, 1.0])  # det=+1
    T = flip @ T
    sh = shell.copy(); sh.apply_transform(T)
    dv = dev.copy(); dv.apply_transform(T)
    sc = scan.copy(); sc.apply_transform(T)
    c = sh.bounds.mean(0); r = sh.extents.max() * 0.42
    near = np.all(np.abs(sc.triangles_center - c) < r * 1.2, 1)
    sc = sc.submesh([np.where(near)[0]], append=True) if near.any() else sc
    fig = plt.figure(figsize=(16, 9))
    ls = matplotlib.colors.LightSource(azdeg=225, altdeg=45)
    def add(ax, m, col, a, maxf=30000):
        m = m if len(m.faces) <= maxf else m.simplify_quadric_decimation(face_count=maxf)
        ax.add_collection3d(Poly3DCollection(m.triangles, facecolors=col, edgecolor="none", alpha=a, shade=True, lightsource=ls))
    views = [(25, -60, "Montaj: tarama (ten) + cihaz (gri) + kilif (mavi)", True, True),
             (55, -70, "Kilif - cihaz yuvasi (ustten)", False, False),
             (-55, -70, "Kilif - cilt tarafi ve havalandirma (alttan)", False, False)]
    for k, (el, az, title, show_scan, show_dev) in enumerate(views):
        ax = fig.add_subplot(2, 2, k + 1, projection="3d")
        if show_scan: add(ax, sc, "#e8c4a8", 0.45)
        if show_dev: add(ax, dv, "#666666", 1.0)
        add(ax, sh, "#2a7fd4", 0.95)
        ax.set_xlim(c[0] - r, c[0] + r); ax.set_ylim(c[1] - r, c[1] + r); ax.set_zlim(c[2] - r, c[2] + r)
        ax.view_init(el, az); ax.set_box_aspect((1, 1, 1)); ax.set_title(title, fontsize=10); ax.set_axis_off()
    ax = fig.add_subplot(2, 2, 4)
    o = c.copy()
    for m, col, lw, lab in ((sc, "#c98a5e", 1.5, "cilt (tarama)"), (dv, "#444444", 1.2, "cihaz"), (sh, "#2a7fd4", 1.8, "kilif")):
        sec = m.section(plane_origin=o, plane_normal=[1, 0, 0])
        if sec is None: continue
        first = True
        for e in [sec.vertices[ent.points] for ent in sec.entities]:  # acik egriler de dahil
            ax.plot(e[:, 1], e[:, 2], color=col, lw=lw, label=lab if first else None); first = False
    ax.set_aspect("equal"); ax.set_xlim(c[1] - r * 0.6, c[1] + r * 0.6); ax.set_ylim(c[2] - r * 0.5, c[2] + r * 0.5)
    ax.set_title("Orta kesit (cilt asagida)", fontsize=10); ax.legend(fontsize=8, loc="upper right"); ax.set_xlabel("mm"); ax.set_ylabel("mm")
    plt.tight_layout(); plt.savefig(path, dpi=100); plt.close(fig)

# ---------------------------------------------------------------- ana akis
def make_cfg(overrides=None):
    """Varsayilanlarin kopyasi + istege bagli degisiklikler (sozluk)."""
    cfg = json.loads(json.dumps(DEFAULTS))
    if overrides:
        deep_update(cfg, overrides)
    return cfg

def prepare_device(dev):
    dev = dev.copy()
    if not dev.is_watertight:
        log("UYARI: cihaz meshi kapali degil; doldurmaya calisiliyor")
        trimesh.repair.fill_holes(dev)
    return dev

def align_step(scan, dev, cfg):
    """ADIM 1: hizalama + temas yonu + oturtma. Girdiler degismez; hizali cihaz kopyasi doner."""
    cfg = json.loads(json.dumps(cfg))
    dev = prepare_device(dev)
    if isinstance(cfg["contact_dir"], str):
        # hizalamayi once yap (settle olmadan), sonra cihazin cilde en yakin kismindan yonu tahmin et
        settle = cfg["settle"]["enabled"]; cfg["settle"]["enabled"] = False
        align_device(dev, scan, cfg, np.array([0, 0, -1.0]))
        cfg["settle"]["enabled"] = settle; cfg["alignment"] = {"mode": "as_is"}
        pts = dev.sample(3000)
        cp, d, _ = closest_chunked(scan, pts)
        k = d <= np.percentile(d, 10)
        v = cp[k] - pts[k]; v /= np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9)
        n = v.mean(0); n /= np.linalg.norm(n)
        log(f"contact_dir otomatik: {np.round(n, 3).tolist()}")
    else:
        n = np.array(cfg["contact_dir"], float); n /= np.linalg.norm(n)
    align_info = align_device(dev, scan, cfg, n)
    align_info["contact_dir"] = np.round(n, 4).tolist()
    return dev, n, align_info

def shell_step(scan, dev, n, cfg, align_info=None):
    """ADIM 2: kilif uretimi + olcumler. Hizalanmis cihaz ve temas yonu ile calisir."""
    t0 = time.time()
    n = np.asarray(n, float); n = n / np.linalg.norm(n)
    if cfg.get("mode", "directional") == "offset":
        shell, stats = build_shell_offset(scan, dev, cfg, n)
    else:
        shell, stats = build_shell(scan, dev, cfg, n)
    gap_min, gap_med, cover, inter = device_gap(shell, dev)
    vol = float(shell.volume)
    orient = best_orientation(shell, cfg["overhang_deg"])
    report = {
        "alignment": align_info or {},
        "shell": {
            "watertight": bool(shell.is_watertight),
            "faces": int(len(shell.faces)),
            "volume_mm3": round(vol, 1),
            "mass_g": {k: round(vol / 1000 * d, 2) for k, d in cfg["density_g_cm3"].items()},
            "bbox_mm": [round(float(x), 1) for x in shell.extents],
            "device_clearance_min_mm": round(gap_min, 3),
            "device_clearance_median_mm": round(gap_med, 3),
            "device_surface_covered_frac": round(cover, 2),
            "device_interference_mm3": round(inter, 2),
            **stats,
        },
        "print_orientation": {"best_up_axis": orient[0][1],
                              "overhang_area_mm2": {nm: round(a, 1) for a, nm in orient}},
        "params": cfg,
        "runtime_s": round(time.time() - t0, 1),
    }
    warn = []
    if not shell.is_watertight: warn.append("kilif watertight degil")
    if inter > 0.5: warn.append(f"cihaz kilifla {inter:.1f} mm3 cakisiyor (clearance/pitch artirin)")
    if stats["min_wall_mm_p2"] < 0.8: warn.append("ince duvar bolgeleri var (<0.8 mm)")
    if stats["columns_without_skin_frac"] > 0.2: warn.append("cihaz izdusumunun buyuk kismi taramada cilde ulasmiyor (contact_dir / tarama kapsamini kontrol edin)")
    report["warnings"] = warn
    log(f"bitti ({report['runtime_s']} s): hacim {vol:.0f} mm3, PLA {report['shell']['mass_g']['PLA']} g, "
        f"watertight={shell.is_watertight}, min bosluk {gap_min:.2f} mm, uyarilar: {warn or 'yok'}")
    return shell, report

def run(scan_path, device_path, cfg, out_dir, make_preview=True):
    t0 = time.time()
    os.makedirs(out_dir, exist_ok=True)
    scan = load_mesh(scan_path, cfg["units"])
    dev0 = load_mesh(device_path, cfg["units"])
    dev, n, align_info = align_step(scan, dev0, cfg)
    shell, report = shell_step(scan, dev, n, cfg, align_info)
    report["inputs"] = {"scan": scan_path, "device": device_path}
    report["runtime_s"] = round(time.time() - t0, 1)
    shell.export(os.path.join(out_dir, "kilif.stl"))
    dev.export(os.path.join(out_dir, "hizalanmis_cihaz.stl"))
    with open(os.path.join(out_dir, "rapor.json"), "w") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    if make_preview:
        preview(scan, dev, shell, os.path.join(out_dir, "onizleme.png"), n)
    return report

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scan", required=True, help="kulak taramasi (STL/OBJ/PLY)")
    ap.add_argument("--device", required=True, help="cihaz modeli (STL/OBJ/PLY)")
    ap.add_argument("--config", help="JSON ayar dosyasi (varsayilanlari ezer)")
    ap.add_argument("--out", default="cikti")
    ap.add_argument("--no-preview", action="store_true")
    a = ap.parse_args()
    cfg = make_cfg()
    if a.config:
        with open(a.config) as f:
            deep_update(cfg, json.load(f))
    run(a.scan, a.device, cfg, a.out, not a.no_preview)

if __name__ == "__main__":
    main()
