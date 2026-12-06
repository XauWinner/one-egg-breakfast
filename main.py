# One Egg, One Legendary Breakfast — entry program.
# Draws a 1024x1024 PNG of a legendary one-egg breakfast, stdlib only.
# The dish: ONE sunny-side-up egg, yolk like a little sun, nested in a crisp
# golden hash-brown nest, with buttered toast soldiers, cherry-tomato halves,
# fresh herbs, steam and warm morning light on a wooden table.
# One egg stretched cleverly: the single yolk is the hero, the white spreads
# over the nest, and plain pantry staples (potato, bread, tomato, herbs) make
# the plate generous instead of thin.
# Deterministic: seeded RNG only, no time, no network, no external files.
# Gate: /output/entry.png, whole PNG, 1024x1024, at most 1 MiB.
import math
import os
import random
import struct
import zlib

W = H = 1024
cv = bytearray(W * H * 3)
rng = random.Random(20261206)


def set_px(x, y, r, g, b):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        cv[i] = r
        cv[i + 1] = g
        cv[i + 2] = b


def blend_px(x, y, r, g, b, a):
    """Blend color (r,g,b) over pixel (x,y) with alpha a in [0,1]."""
    if 0 <= x < W and 0 <= y < H and a > 0:
        if a >= 1:
            set_px(x, y, r, g, b)
            return
        i = (y * W + x) * 3
        ia = int(a * 255)
        cv[i] = (cv[i] * (255 - ia) + r * ia) // 255
        cv[i + 1] = (cv[i + 1] * (255 - ia) + g * ia) // 255
        cv[i + 2] = (cv[i + 2] * (255 - ia) + b * ia) // 255


def clamp(v, lo=0, hi=255):
    return lo if v < lo else hi if v > hi else int(v)


# ---------------------------------------------------------------- table ----
# Warm wooden table: vertical gradient + plank seams + grain streaks.
for y in range(H):
    t = y / (H - 1)
    r = int(150 + (108 - 150) * t)
    g = int(98 + (64 - 98) * t)
    b = int(60 + (36 - 60) * t)
    row = bytes((r, g, b)) * W
    cv[y * W * 3:(y + 1) * W * 3] = row

# Grain streaks: long thin darker wavy lines along the planks.
for _ in range(150):
    y0 = rng.randrange(0, H)
    x0 = rng.randrange(-80, W)
    ln = rng.randrange(220, 720)
    dark = rng.randrange(18, 46)
    wob = rng.uniform(0.4, 1.4)
    ph = rng.uniform(0, 6.28)
    for s in range(ln):
        x = x0 + s
        if x < 0 or x >= W:
            continue
        yy = y0 + int(3.0 * math.sin(s / 90.0 * wob + ph))
        blend_px(x, yy, 70, 44, 22, dark / 255.0 * 0.55)
        if rng.random() < 0.35:
            blend_px(x, yy + 1, 70, 44, 22, dark / 255.0 * 0.3)

# Plank seams: dark line + faint highlight below it.
for sy in (170, 340, 510, 680, 850):
    for x in range(W):
        blend_px(x, sy, 52, 32, 16, 0.5)
        blend_px(x, sy + 1, 52, 32, 16, 0.35)
        blend_px(x, sy + 2, 214, 164, 110, 0.12)


def ellipse_blend(cx, cy, rx, ry, r, g, b, a_max):
    """Soft filled ellipse: alpha falls off radially to the edge."""
    x0 = max(0, int(cx - rx))
    x1 = min(W - 1, int(cx + rx))
    y0 = max(0, int(cy - ry))
    y1 = min(H - 1, int(cy + ry))
    for y in range(y0, y1 + 1):
        ny = (y - cy) / ry
        for x in range(x0, x1 + 1):
            nx = (x - cx) / rx
            q = nx * nx + ny * ny
            if q < 1.0:
                blend_px(x, y, r, g, b, a_max * (1.0 - q))


# Soft drop shadow under the plate, offset down-right.
ellipse_blend(522, 566, 402, 384, 30, 16, 8, 0.30)
ellipse_blend(520, 562, 392, 374, 30, 16, 8, 0.22)

# ---------------------------------------------------------------- plate ----
PCX, PCY, PR = 512, 545, 385
WELL = 330
for y in range(PCY - PR, PCY + PR + 1):
    for x in range(PCX - PR, PCX + PR + 1):
        nx = (x - PCX) / PR
        ny = (y - PCY) / PR
        q = nx * nx + ny * ny
        if q > 1.0:
            continue
        rn = math.sqrt(q)
        # Light from the top-left.
        light = 1.07 - 0.09 * nx - 0.07 * ny
        if rn > WELL / PR:
            # Rim: warm cream.
            r, g, b = 246, 239, 226
            # Thin gold rim line near the outer edge.
            if abs(rn - 378.0 / PR) < 0.006:
                r, g, b = 201, 168, 106
        else:
            # Well: brighter cream, gently darker toward the rim.
            r, g, b = 251, 246, 234
            if rn > 0.80:
                f = 0.94 + 0.06 * (0.94 - rn) / 0.14
                r, g, b = int(r * f), int(g * f), int(b * f)
        set_px(x, y, clamp(r * light), clamp(g * light), clamp(b * light))

# ------------------------------------------------------- hash-brown nest ---
NCX, NCY, NR_OUT, NR_IN = 512, 545, 300, 150
for y in range(NCY - NR_OUT, NCY + NR_OUT + 1):
    for x in range(NCX - NR_OUT, NCX + NR_OUT + 1):
        dx, dy = x - NCX, y - NCY
        d = math.sqrt(dx * dx + dy * dy)
        if d < NR_IN or d > NR_OUT:
            continue
        t = (d - NR_IN) / (NR_OUT - NR_IN)
        # Golden-brown radial gradient + angular variation for texture.
        ang = math.atan2(dy, dx)
        jit = 10 * math.sin(ang * 9.0 + 1.7) + 6 * math.sin(ang * 23.0)
        r = 168 + int(42 * (1 - t)) + int(jit)
        g = 108 + int(34 * (1 - t)) + int(jit * 0.7)
        b = 34 + int(22 * (1 - t)) + int(jit * 0.4)
        set_px(x, y, clamp(r), clamp(g), clamp(b))

# Crisp shreds: short strokes stamped along the nest, golden palette.
PALETTE = [(224, 170, 82), (201, 143, 61), (168, 111, 36),
           (138, 90, 29), (240, 192, 106), (122, 77, 22), (232, 178, 92)]
for _ in range(1300):
    th = rng.uniform(0, 2 * math.pi)
    rad = rng.uniform(NR_IN + 6, NR_OUT - 6)
    sx = NCX + rad * math.cos(th)
    sy = NCY + rad * math.sin(th)
    direction = th + math.pi / 2 + rng.uniform(-0.5, 0.5)
    ln = rng.uniform(12, 30)
    col = PALETTE[rng.randrange(len(PALETTE))]
    steps = int(ln / 2)
    for s in range(steps):
        px = int(sx + 2 * s * math.cos(direction))
        py = int(sy + 2 * s * math.sin(direction))
        for ox in (-1, 0, 1):
            for oy in (-1, 0, 1):
                blend_px(px + ox, py + oy, col[0], col[1], col[2], 0.8)

# Darker crisp bits near the outer edge of the nest.
for _ in range(320):
    th = rng.uniform(0, 2 * math.pi)
    rad = rng.uniform(NR_OUT - 26, NR_OUT - 4)
    px = int(NCX + rad * math.cos(th))
    py = int(NCY + rad * math.sin(th))
    blend_px(px, py, 96, 58, 16, 0.75)
    blend_px(px + 1, py, 96, 58, 16, 0.5)

# Crisp variation across the whole nest: darker crunchy spots + brighter
# golden patches, scattered irregularly so it reads as fried potato, not hay.
for _ in range(240):
    th = rng.uniform(0, 2 * math.pi)
    rad = rng.uniform(NR_IN + 8, NR_OUT - 8)
    px = int(NCX + rad * math.cos(th))
    py = int(NCY + rad * math.sin(th))
    if rng.random() < 0.55:
        # Dark crisp spot.
        ellipse_blend(px, py, rng.randrange(2, 5), rng.randrange(2, 4),
                      88, 52, 14, rng.uniform(0.45, 0.75))
    else:
        # Bright golden patch.
        ellipse_blend(px, py, rng.randrange(3, 7), rng.randrange(2, 5),
                      244, 198, 112, rng.uniform(0.4, 0.65))

# ------------------------------------------------------------ toast soldiers
def draw_soldier(cx, cy, ang_deg, length=205, width=54):
    ang = math.radians(ang_deg)
    co, si = math.cos(ang), math.sin(ang)
    # Soft shadow first, offset down-right.
    for u in range(-length // 2, length // 2):
        for v in range(-width // 2, width // 2):
            x = int(cx + u * co - v * si + 7)
            y = int(cy + u * si + v * co + 11)
            blend_px(x, y, 40, 24, 10, 0.22)
    for u in range(-length // 2, length // 2):
        for v in range(-width // 2, width // 2):
            x = int(cx + u * co - v * si)
            y = int(cy + u * si + v * co)
            if not (0 <= x < W and 0 <= y < H):
                continue
            edge = abs(v) > width // 2 - 8 or abs(u) > length // 2 - 8
            if edge:
                # Crust: deep golden brown, darker at the far end.
                f = 0.9 + 0.2 * (u + length // 2) / length
                set_px(x, y, clamp(158 * f), clamp(92 * f), clamp(28 * f))
            else:
                # Crumb: golden (richer than before), lighter toward the tip.
                f = 0.92 + 0.16 * (u + length // 2) / length
                r, g, b = clamp(240 * f), clamp(196 * f), clamp(108 * f)
                # Melted-butter sheen near the tip: gradient, strongest at
                # the tip end so it reads as gloss, not a flat block.
                if 30 < u < 85 and abs(v) < 17:
                    sa = 0.78 - 0.5 * (u - 30) / 55.0
                    r = int(r * (1 - sa) + 255 * sa)
                    g = int(g * (1 - sa) + 232 * sa)
                    b = int(b * (1 - sa) + 150 * sa)
                set_px(x, y, r, g, b)
    # Toast blotches: irregular golden-brown patches (seeded, organic),
    # replacing the old regular stipple grid that read like sponge.
    for _ in range(42):
        bu = rng.uniform(-length // 2 + 12, length // 2 - 12)
        bv = rng.uniform(-width // 2 + 10, width // 2 - 10)
        br = rng.uniform(4, 12)
        shade = rng.choice([(198, 138, 58), (214, 158, 76),
                            (226, 178, 96), (186, 124, 48)])
        bx = int(cx + bu * co - bv * si)
        by = int(cy + bu * si + bv * co)
        ellipse_blend(bx, by, int(br), int(br * rng.uniform(0.5, 0.8)),
                      shade[0], shade[1], shade[2], rng.uniform(0.22, 0.45))
    # Butter highlight line along the sheen.
    for u in range(32, 82):
        x = int(cx + u * co - (-10) * si)
        y = int(cy + u * si + (-10) * co)
        blend_px(x, y, 255, 246, 205, 0.7)


draw_soldier(798, 398, -28)
draw_soldier(848, 472, -16)
draw_soldier(756, 348, -40)

# ------------------------------------------------------------ cherry tomatoes
def draw_tomato(cx, cy, r):
    for y in range(cy - r, cy + r + 1):
        for x in range(cx - r, cx + r + 1):
            dx, dy = x - cx, y - cy
            d = math.sqrt(dx * dx + dy * dy)
            if d > r:
                continue
            t = d / r
            # Skin: bright red centre to deep red rim.
            cr = int(224 - 58 * t)
            cg = int(62 - 34 * t)
            cb = int(44 - 24 * t)
            if t < 0.66:
                # Cut flesh: lighter, juicy.
                cr, cg, cb = 245, 122, 92
                # Seed pockets.
                for sx, sy, sr in ((-14, -8, 9), (14, 6, 9), (0, 16, 7)):
                    if (x - (cx + sx)) ** 2 + (y - (cy + sy)) ** 2 < sr * sr:
                        cr, cg, cb = 250, 190, 150
            set_px(x, y, cr, cg, cb)
    ellipse_blend(cx - r // 3, cy - r // 3, r // 3, r // 4, 255, 210, 190, 0.45)


draw_tomato(305, 690, 46)
draw_tomato(360, 752, 40)

# ---------------------------------------------------------------- egg white --
ECX, ECY = 512, 530
for y in range(ECY - 200, ECY + 200 + 1):
    for x in range(ECX - 200, ECX + 200 + 1):
        dx, dy = x - ECX, y - ECY
        d = math.sqrt(dx * dx + dy * dy)
        if d > 210:
            continue
        th = math.atan2(dy, dx)
        edge = 185 + 18 * math.sin(3 * th + 1.2) + 10 * math.sin(7 * th + 0.4) + 6 * math.sin(13 * th)
        if d > edge + 4:
            continue
        t = d / edge
        # White: bright centre, warm cream toward the edge, with gentle
        # organic tonal mottling so the surface reads as cooked egg,
        # not flat paper.
        mottle = 5.0 * math.sin(x * 0.11 + 2.0) * math.sin(y * 0.13 + 0.7) \
            + 4.0 * math.sin(x * 0.031 - 1.1) * math.sin(y * 0.043 + 0.3)
        r = clamp(255 - 12 * t + mottle)
        g = clamp(253 - 19 * t + mottle * 0.8)
        b = clamp(246 - 32 * t + mottle * 0.5)
        if d < 115:
            # Warm glow hugging the yolk.
            r, g, b = 255, 244, 214
        if t > 0.82:
            # Golden, lightly crisped outer rim: the white browns a little
            # where it thins out at the edge.
            gf = (t - 0.82) / 0.18 * 0.55
            r = int(r * (1 - gf) + 228 * gf)
            g = int(g * (1 - gf) + 190 * gf)
            b = int(b * (1 - gf) + 128 * gf)
        if d > edge - 4:
            # Feathered lace edge.
            a = (edge + 4 - d) / 8.0
            blend_px(x, y, r, g, b, a)
        else:
            set_px(x, y, r, g, b)

# Lacy browned spots near the white's edge (fried lace), more of them
# and slightly larger so the crisped rim reads at a glance.
for _ in range(34):
    th = rng.uniform(0, 2 * math.pi)
    rad = rng.uniform(148, 184)
    px = int(ECX + rad * math.cos(th))
    py = int(ECY + rad * math.sin(th))
    ellipse_blend(px, py, rng.randrange(2, 6), rng.randrange(2, 5), 217, 179, 128, 0.55)
    if rng.random() < 0.4:
        ellipse_blend(px + 2, py + 1, rng.randrange(1, 3), rng.randrange(1, 3),
                      190, 140, 84, 0.5)

# Glossy sheen on the white, top-left — stronger now, plus a broad soft
# highlight over the top of the white so it reads moist, not paper-dry.
ellipse_blend(448, 458, 96, 46, 255, 255, 255, 0.34)
ellipse_blend(500, 428, 150, 58, 255, 252, 244, 0.12)
ellipse_blend(600, 620, 74, 32, 255, 255, 255, 0.22)

# Salt and pepper specks on the white.
for _ in range(46):
    th = rng.uniform(0, 2 * math.pi)
    rad = rng.uniform(105, 175)
    px = int(ECX + rad * math.cos(th))
    py = int(ECY + rad * math.sin(th))
    if rng.random() < 0.5:
        blend_px(px, py, 255, 255, 255, 0.85)
    else:
        blend_px(px, py, 58, 48, 38, 0.7)

# --------------------------------------------------------------------- yolk --
YCX, YCY, YR = 508, 512, 92
for y in range(YCY - YR, YCY + YR + 1):
    for x in range(YCX - YR, YCX + YR + 1):
        dx, dy = x - YCX, y - YCY
        d = math.sqrt(dx * dx + dy * dy)
        if d > YR:
            continue
        t = d / YR
        if t < 0.55:
            f = t / 0.55
            r = int(255 - 6 * f)
            g = int(207 - 42 * f)
            b = int(77 - 51 * f)
        else:
            f = (t - 0.55) / 0.45
            r = int(249 - 32 * f)
            g = int(165 - 50 * f)
            b = int(26 - 20 * f)
        # Dome shading: light from the top-left.
        nx, ny = dx / YR, dy / YR
        light = 1.10 - 0.12 * nx - 0.10 * ny
        light = max(0.86, min(1.12, light))
        set_px(x, y, clamp(r * light), clamp(g * light), clamp(b * light))

# Runny yolk drip escaping to the right (bigger, so it reads at a glance).
ellipse_blend(612, 514, 22, 15, 240, 150, 18, 0.95)
ellipse_blend(592, 510, 20, 11, 244, 158, 22, 0.9)

# Specular highlights: the glossy "sun" of the yolk.
ellipse_blend(478, 478, 30, 18, 255, 248, 220, 0.9)
ellipse_blend(542, 548, 16, 10, 255, 240, 200, 0.35)

# --------------------------------------------------------------------- herbs --
def draw_leaf(cx, cy, ang_deg, ln=26, wd=10):
    ang = math.radians(ang_deg)
    co, si = math.cos(ang), math.sin(ang)
    for u in range(-ln // 2, ln // 2):
        half = wd / 2 * math.sqrt(max(0.0, 1 - (u / (ln / 2)) ** 2))
        for v in range(int(-half), int(half) + 1):
            x = int(cx + u * co - v * si)
            y = int(cy + u * si + v * co)
            f = 0.9 + 0.2 * (1 - abs(u) / (ln / 2))
            set_px(x, y, clamp(74 * f), clamp(138 * f), clamp(53 * f))
    # Vein.
    for u in range(-ln // 2 + 2, ln // 2 - 2):
        x = int(cx + u * co)
        y = int(cy + u * si)
        blend_px(x, y, 46, 96, 32, 0.8)


for (lx, ly, la) in [(350, 482, 25), (682, 428, -35), (700, 652, 60),
                     (418, 722, 15), (622, 732, -20), (298, 562, 70),
                     (742, 560, -55), (468, 352, 10), (660, 380, 40),
                     (330, 640, -15), (712, 700, 30), (452, 742, -40),
                     (380, 380, 55), (640, 700, -65), (700, 470, 15)]:
    draw_leaf(lx, ly, la, ln=rng.randrange(22, 32), wd=rng.randrange(8, 12))

# Chopped chives sprinkled over the nest and the white's edge.
for _ in range(26):
    th = rng.uniform(0, 2 * math.pi)
    rad = rng.uniform(160, 285)
    px = int(NCX + rad * math.cos(th))
    py = int(NCY + rad * math.sin(th))
    for ox in range(6):
        blend_px(px + ox, py, 74, 150, 58, 0.9)
        blend_px(px + ox, py + 1, 58, 122, 46, 0.9)

# --------------------------------------------------------------------- steam --
# Steam must actually read: stronger alpha and wider columns than v1,
# where it was nearly invisible against the wood. Four wavy columns,
# clearly visible at a glance but still soft.
for (sx0, ph) in ((430, 0.0), (480, 1.4), (540, 2.8), (600, 4.2)):
    for y in range(110, 342):
        xoff = 16 * math.sin(y / 55.0 + ph) + 6 * math.sin(y / 23.0 + ph * 2)
        cx = sx0 + xoff
        strength = 0.48 * (0.45 + 0.55 * (y - 110) / 230.0)
        for x in range(int(cx - 30), int(cx + 30) + 1):
            q = 1 - abs(x - cx) / 30.0
            if q > 0:
                blend_px(x, y, 255, 250, 240, strength * q)

# ---------------------------------------------------------------------- fork --
# Simple fork resting on the table at the plate's right, tines up.
# Metal gradient across the handle: dark edge, bright spine, darker far edge.
for y in range(640, 972):
    for x in range(936, 953):
        t = (x - 936) / 16.0
        if t < 0.18:
            f = 0.72 + 0.5 * t / 0.18
        elif t < 0.45:
            f = 1.22 - 0.25 * (t - 0.18) / 0.27
        else:
            f = 0.97 - 0.18 * (t - 0.45) / 0.55
        set_px(x, y, clamp(186 * f), clamp(190 * f), clamp(196 * f))
# Bright metallic highlight stripe down the handle.
for y in range(645, 968):
    blend_px(938, y, 235, 238, 242, 0.85)
    blend_px(939, y, 235, 238, 242, 0.5)
ellipse_blend(944, 968, 9, 7, 200, 204, 210, 1.0)
for y in range(600, 646):
    for x in range(930, 959):
        set_px(x, y, 178, 182, 188)
for t in range(4):
    tx = 928 + t * 10
    for y in range(545, 612):
        for x in range(tx, tx + 8):
            # Bright spine in the middle of each tine, darker edges.
            f = 0.85 + 0.3 * (1 - abs(x - (tx + 4)) / 4.0)
            set_px(x, y, clamp(190 * f), clamp(194 * f), clamp(200 * f))
    ellipse_blend(tx + 4, 546, 4, 3, 220, 224, 230, 1.0)
for y in range(606, 626):
    for x in range(926, 965):
        set_px(x, y, 176, 180, 186)

# ------------------------------------------------------- final light + grade --
# Warm morning light from the top-left, gentle vignette, warm grade.
for y in range(H):
    for x in range(W):
        i = (y * W + x) * 3
        nx = (x - 512) / 512.0
        ny = (y - 512) / 512.0
        v = 1.0 - 0.15 * (nx * nx + ny * ny)
        if v < 0.85:
            v = 0.85
        dl = math.sqrt((x - 300) ** 2 + (y - 200) ** 2) / 900.0
        warm = 16.0 * max(0.0, 1.0 - dl)
        cv[i] = clamp((cv[i] + warm) * 1.02 * v)
        cv[i + 1] = clamp((cv[i + 1] + warm * 0.6) * 1.0 * v)
        cv[i + 2] = clamp(cv[i + 2] * 0.96 * v)


# ------------------------------------------------------------------ PNG out --
def write_png(path, w, h, rgb):
    def chunk(typ, data):
        c = struct.pack(">I", len(data)) + typ + data
        c += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
        return c

    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)  # filter: none
        raw += rgb[y * stride:(y + 1) * stride]
    data = zlib.compress(bytes(raw), 9)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", data)
    png += chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)


write_png("/output/entry.png", W, H, cv)
print("wrote /output/entry.png")
