"""Cedar wall shingles: staggered courses, uneven butts, a little weathering. Neutral, so each house can tint it."""
import numpy as np, cv2, sys
sys.argv = ["x", "/tmp/_tx"]; exec(open("/home/claude/halloween/h2/tex.py").read().split("# --- neutral brushed paint")[0])
OUT = "/home/claude/scan/web"; n = 1024; R = np.random.default_rng(3); C = 10                 # ten courses in 1.5 m
g_ = lum(col("weathered_planks", n)); g_ = np.clip(norm(g_).T if g_.shape[0] == g_.shape[1] else norm(g_), .5, 1.6)
hgt = np.zeros((n, n), np.float32); tone = np.ones((n, n), np.float32); ch = n / C
for r in range(C):
    x = R.uniform(0, 60); xs = [x]
    while xs[-1] < x + n - 40: xs.append(xs[-1] + R.uniform(52, 128))
    xs = xs[:-1] + [x + n]; y0, y1 = int(r * ch), int((r + 1) * ch)
    for a, b in zip(xs[:-1], xs[1:]):
        dy = R.integers(-4, 5); yy = np.arange(y0 - 8, y1 + dy); ix = np.arange(int(a) + 2, int(b) - 1) % n; t = (yy - y0) / ch; s = np.ix_(yy % n, ix); tn = R.uniform(.8, 1.12); tl = R.uniform(-.1, .1)
        hgt[s] = (.25 + .75 * np.clip(t, 0, 1.1))[:, None] + tl * np.linspace(-1, 1, len(ix))[None]; tone[s] = tn * (1 - .25 * np.clip((t - .82) / .2, 0, 1) ** 2)[:, None]
gap = (hgt == 0); hgt = np.where(gap, .05, hgt); d = tone * (.75 + .25 * g_) * np.where(gap, .3, 1); under = np.roll(hgt, 7, 0) - hgt; d *= 1 - .45 * np.clip(under, 0, 1); d *= .9 + .2 * fbm(n, 9)
c = np.stack([d, d * .985, d * .96], -1) * .62; save("shake", c, from_h(cv2.GaussianBlur(hgt + g_ * .12, (0, 0), .8), 2.2), .72 + .2 * np.random.default_rng(1).random((n, n)).astype(np.float32) * .5)
