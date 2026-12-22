"""Turn the raw scans into the site's texture set (tileable, recoloured where the house needs it)."""
import cv2, numpy as np, os, json, sys
TX, OUT = "/home/claude/scan/tx", sys.argv[1] if len(sys.argv) > 1 else "/home/claude/scan/web"
os.makedirs(OUT, exist_ok=True)
lin = lambda x: np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4)
srgb = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.clip(x, 0, None) ** (1 / 2.4) - .055)
def rd(k, ch, n): return cv2.resize(cv2.imread(f"{TX}/{k}_{ch}.jpg"), (n, n), interpolation=cv2.INTER_AREA)
def col(k, n): return lin(rd(k, "diff", n)[..., ::-1] / 255.).astype(np.float32)
def g(k, ch, n): return (rd(k, ch, n)[..., 0] / 255.).astype(np.float32)
def save(name, c, nor, rough, ao=None, q=82):
    cv2.imwrite(f"{OUT}/{name}_c.webp", (srgb(np.clip(c, 0, 1))[..., ::-1] * 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, q])
    cv2.imwrite(f"{OUT}/{name}_n.webp", nor, [cv2.IMWRITE_WEBP_QUALITY, 84])
    a = np.ones_like(rough) if ao is None else ao
    cv2.imwrite(f"{OUT}/{name}_r.webp", (np.stack([np.zeros_like(rough), np.clip(rough, .04, 1), a], -1) * 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 80])   # R=ao G=rough
def from_h(h, k):   # height -> GL normal (tileable)
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k
    n = np.stack([-gx, gy, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); return ((n[..., ::-1] * .5 + .5) * 255).astype(np.uint8)
def blur(x, s): return cv2.GaussianBlur(np.tile(x, (3, 3)) if x.ndim == 2 else np.tile(x, (3, 3, 1)), (0, 0), s)[x.shape[0]:2 * x.shape[0], x.shape[1]:2 * x.shape[1]]
norm = lambda x: x / x.mean()
lum = lambda c: c @ np.array((.2126, .7152, .0722), np.float32)
ss = lambda x, a, b: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))
N = 1024
def noise(n, cells, seed):
    r = np.random.default_rng(seed).random((cells, cells)).astype(np.float32); t = np.tile(r, (3, 3)); b = cv2.resize(t, (3 * n, 3 * n), interpolation=cv2.INTER_CUBIC)[n:2 * n, n:2 * n]; return b
fbm = lambda n, s: sum(noise(n, 4 * 2 ** i, s + i) * .5 ** i for i in range(5)) / 1.94

# --- neutral brushed paint (tinted per material), with hairline cracks and handling dirt
p = lum(col("PaintedWood006A", N)); d = norm(p); d = np.clip(1 + (d - blur(d, 40)) * .9, .55, 1.3); pn = rd("PaintedWood006A", "nor", N); pr = g("PaintedWood006A", "rough", N)
dirt = fbm(N, 3); d = 1 + (d - 1) * .6; paint = d * (.95 + .07 * ss(dirt, .3, .7)); c = np.stack([paint * 1.0, paint * .992, paint * .975], -1) * .8 / paint.mean()
save("paint", c, pn, .42 + .4 * (pr - pr.min()) / np.ptp(pr))
# --- the same paint gone to flakes: bare grey-brown wood shows through
w = col("wood_peeling_paint_weathered", N); wl = lum(w); hue = w[..., 0] / (w[..., 2] + .01); bare = ss(hue, 1.25, 2.2); wn = rd("wood_peeling_paint_weathered", "nor", N)
wear = ss(fbm(N, 11), .52, .68); chip = cv2.GaussianBlur((bare * wear).astype(np.float32), (0, 0), .7)
wood = col("weathered_planks", N); wood = norm(lum(wood))[..., None] * np.array((.27, .2, .14), np.float32)
mixn = lambda a, b, m: (a * (1 - m[..., None]) + b * m[..., None]).astype(np.uint8)
save("paint_worn", c * (1 - chip[..., None]) + wood * chip[..., None], mixn(pn, wn, np.clip(chip * 1.3, 0, 1)), np.clip(.45 + .15 * dirt, 0, 1) * (1 - chip) + .85 * chip)
red = np.array((.155, .042, .03), np.float32); wear2 = ss(fbm(N, 23), .44, .62); chip2 = cv2.GaussianBlur((np.clip(bare + .35, 0, 1) * wear2).astype(np.float32), (0, 0), .8)
save("paint_floor", (d[..., None] * red * (.8 + .4 * dirt[..., None])) * (1 - chip2[..., None] * .75) + wood * .8 * chip2[..., None] * .75, mixn(pn, wn, chip2), (.34 + .3 * dirt) * (1 - chip2) + .8 * chip2)
# --- stained beadboard, door veneers
for nm, s, tint in (("stain", "dark_wood", (.085, .045, .026)), ("honey", "oak_veneer_01", (.36, .165, .062)), ("walnut", "wood_table_001", (.09, .045, .026))):
    l = norm(lum(col(s, N))); l = l.T if nm != "stain" else l; save(nm, (l[..., None] ** 1.1) * np.array(tint, np.float32) * (.75 + .5 * fbm(N, 7)[..., None]), rd(s, "nor", N), .25 + .35 * g(s, "rough", N))
# --- asphalt shingles: charcoal, granular, streaked
r = col("RoofingTiles003", 2048); l = norm(lum(r)); n2 = np.random.default_rng(2).random((2048, 2048)).astype(np.float32)
sh = .034 * l ** .55 * (.75 + .5 * n2) * (.75 + .5 * fbm(2048, 31)); save("shingle", np.stack([sh * 1.02, sh, sh * .98], -1), rd("RoofingTiles003", "nor", 2048), np.clip(.78 + .15 * n2, 0, 1), q=78)
def scan(nm, s, n=2048, tint=None, k=1.0, rmul=1.0, q=80):
    c = col(s, n) * k
    if tint is not None: c = c * np.array(tint, np.float32)
    save(nm, c, rd(s, "nor", n), np.clip(g(s, "rough", n) * rmul, 0, 1), g(s, "ao", n) if os.path.exists(f"{TX}/{s}_ao.jpg") else None, q)
scan("brick", "brick_wall_10", 1024, k=.8); scan("stone", "rustic_stone_wall", 1024, (.75, .78, .85), .8); scan("concrete", "concrete_floor_worn_001", 2048, (1.25, 1.2, 1.1)); scan("granite", "rock_08", 1024, (.62, .78, 1.12), .85)
scan("mulch", "yellow_flower_mulch", 2048, (.8, .62, .55), .55); scan("litter", "leaves_forest_ground", 2048, (.85, .62, .5), .55); scan("lawn", "leafy_grass", 2048, (.72, .78, .6), .6); scan("bark", "tree_bark_03", 1024, (.6, .5, .42), .55)
scan("plaster", "painted_plaster_wall", 1024, (1, .95, .86), 1.0)
# --- street: asphalt with damp patches (roughness drops where water would sit)
a = col("asphalt_02", 2048); h = g("asphalt_02", "disp", 2048); wet = ss(fbm(2048, 41) - (h - h.mean()) * 1.2, .47, .62); ar = g("asphalt_02", "rough", 2048)
save("asphalt", a * (.62 - .3 * wet[..., None]), rd("asphalt_02", "nor", 2048), np.clip(ar * (1 - .62 * wet), .12, 1), q=80)
cw = col("concrete_floor_worn_001", 1024)
# --- leaves: one 2k atlas, 4x4 cells maple reds (left) and dry browns (right), alpha cut
def leafset(k, n=1024):
    c = col(k, n); op = g(k, "op", n); return c, op, rd(k, "nor", n), g(k, "rough", n)
L1, L2 = leafset("LeafSet028"), leafset("LeafSet030"); C = np.concatenate([L1[0] * (.8, .62, .55), L2[0] * (.75, .65, .6)], 1); O = np.concatenate([L1[1], L2[1]], 1)
rgba = np.dstack([(srgb(np.clip(C, 0, 1))[..., ::-1] * 255), O * 255]).astype(np.uint8)
cv2.imwrite(f"{OUT}/leaves_c.webp", rgba, [cv2.IMWRITE_WEBP_QUALITY, 84]); cv2.imwrite(f"{OUT}/leaves_c.png", rgba); cv2.imwrite(f"{OUT}/leaves_n.webp", np.concatenate([L1[2], L2[2]], 1), [cv2.IMWRITE_WEBP_QUALITY, 80])
# tight cell boxes so cards hug the leaf
box = []
for si, op in enumerate((L1[1], L2[1])):
    for j in range(4):
        for i in range(4):
            y, x = np.nonzero(op[j * 256:(j + 1) * 256, i * 256:(i + 1) * 256] > .4)
            if len(x) < 200: box.append(None); continue
            box.append([(si * 1024 + i * 256 + x.min()) / 2048, 1 - (j * 256 + y.max()) / 1024, (si * 1024 + i * 256 + x.max()) / 2048, 1 - (j * 256 + y.min()) / 1024])
json.dump(box, open(f"{OUT}/leafboxes.json", "w"))
# --- wet-look grass blades card
im = np.zeros((512, 1024, 4), np.uint8); R = np.random.default_rng(5)
for i in range(64):
    x = R.uniform(20, 1004); H = R.uniform(120, 480); bx = x + R.uniform(-90, 90); wd = R.uniform(5, 8); t = np.linspace(0, 1, 14); cx = x + (bx - x) * t ** 2; y = 511 - H * t; ww = wd * (1 - t ** 1.6)
    pts = np.r_[np.c_[cx - ww, y], np.c_[cx + ww, y][::-1]].astype(np.int32); s = R.uniform(.5, 1); base = np.array((40, 86, 78)) if R.random() < .62 else np.array((56, 104, 128)); cv2.fillPoly(im, [pts], (*[int(v * s) for v in base], 255), cv2.LINE_AA)
cv2.imwrite(f"{OUT}/grass_c.webp", im, [cv2.IMWRITE_WEBP_QUALITY, 84]); cv2.imwrite(f"{OUT}/grass_c.png", im)
# --- wavy old glass normal
save("glass", np.ones((512, 512, 3), np.float32), from_h(blur(fbm(512, 61), 5) + .25 * fbm(512, 71), 5), np.full((512, 512), .03, np.float32))
print(sum(os.path.getsize(f"{OUT}/{f}") for f in os.listdir(OUT) if f.endswith("webp")) // 1024, "KB")
