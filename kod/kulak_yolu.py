"""Kulak kokunu saran yollar: deri mesafesi alani ve deriye yaslanan egriler (kilif_eyer.py ve oturma_testi.py kullanir)."""
import numpy as np
from scipy.ndimage import map_coordinates
import kilif_besik as KB

PITCH = 0.5


class Skin:
    def __init__(self, scan, ref_device):
        self.c, self.E = KB.frame(ref_device, KB.DEF["outward"])
        for margin in (20, 18, 16, 14):                 # genis alanda acik taramanin ici disari sizabilir
            try:
                self.lo, _, flesh, hair = KB.skin_fields(scan, ref_device, KB.DEF, self.c, self.E, margin, PITCH)
                break
            except ValueError:
                if margin == 14:
                    raise
        # sac yuzeyi 3 mm ezilebilir kabul edilir
        self.d = np.minimum(KB.signed(flesh, PITCH) + 3, KB.signed(flesh & ~hair, PITCH))
        self.g = np.stack(np.gradient(self.d, PITCH), -1)

    def _at(self, a, q):
        return map_coordinates(a, ((q - self.lo) / PITCH).T, order=1, mode="nearest")

    def dist(self, q):
        return self._at(self.d, q)

    def normal(self, q):
        n = np.stack([self._at(self.g[..., k], q) for k in range(3)], -1)
        return n / (np.linalg.norm(n, axis=1)[:, None] + 1e-9)

    def world(self, q):
        return np.asarray(q, float) @ self.E + self.c


def _resample(q, n):
    q = np.array(q, float); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    return np.stack([np.interp(np.linspace(0, t[-1], n), t, q[:, k]) for k in range(3)], 1)


def _push_out(skin, w, i, r, d):
    w[i] += (r - d[i])[:, None] * skin.normal(w[i])


def cord_path(skin, a, b, via, r=1.0, n=120, iters=4000):
    """Iki ucu sabit, deriden en az r uzakta kalan en kisa yol."""
    w = skin.world(_resample([a, *via, b], n))
    for _ in range(iters):
        w[1:-1] += .45 * (w[:-2] + w[2:] - 2 * w[1:-1])
        d = skin.dist(w); i = d < r; i[[0, -1]] = False
        if i.any():
            _push_out(skin, w, i, r, d)
    return w


def back_path(skin, cfg):
    """Kulak arkasindaki kivrimdan inip kulak memesi kokunun altina donen destek."""
    r = cfg["r_mm"] + cfg["gap_mm"]
    w = cord_path(skin, cfg["front"][0], cfg["back_start"], cfg["via"], r, iters=3000)[::-1]
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(w, axis=0), axis=1))]
    return w[d <= cfg["back_len_mm"]]


def front_path(skin, cfg, iters=300):
    """Kulagin onunden inen kol: verilen noktalardan gecer, deriye dogru yaslanir."""
    r = cfg["r_mm"] + cfg["gap_mm"]; w = skin.world(_resample(cfg["front"], 40))
    for _ in range(iters):
        w[1:-1] += .2 * (w[:-2] + w[2:] - 2 * w[1:-1]); w -= .03 * skin.normal(w)
        d = skin.dist(w); i = d < r
        if i.any():
            _push_out(skin, w, i, r, d)
    return w
