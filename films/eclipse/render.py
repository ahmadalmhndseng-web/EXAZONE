"""Silent explainer: why there is no solar eclipse every month. PIL+numpy -> ffmpeg. 1920x1080 @60.
Usage: python3 render.py out.mp4 | python3 render.py --still T out.png"""
import sys, math, subprocess, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from multiprocessing import Pool

W, H, FPS, DUR = 1920, 1080, 60, 26.0
N = int(DUR * FPS)
S = 2                              # supersample for geometry layers
CX, CY = 960, 600
R, RE, RM = 420.0, 50.0, 18.0      # orbit radius, Earth, Moon (px, not to scale)
TILT = math.radians(14)            # real: 5.1 deg. exaggerated, and labelled so.
AZ = math.radians(18)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONTB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x):
    x = clamp(x); return x * x * (3 - 2 * x)
def eout(x):
    x = clamp(x); return 1 - (1 - x) ** 3
def seg(t, a, b, va, vb): return va + (vb - va) * ease((t - a) / (b - a))

# ---------- timeline of the physics ----------
def period(t):
    if t < 17.4: return 1.8
    if t < 19.0: return 1.8 + (0.35 - 1.8) * ease((t - 17.4) / 1.6)
    return 0.35
def phi_deg(t):          # node line vs. Sun direction
    if t < 0.9: return 0.0
    if t < 3.6: return seg(t, 0.9, 3.6, 0, 90)
    if t < 11.0: return 90.0
    if t < 17.0: return seg(t, 11.0, 17.0, 90, 0)
    if t < 19.2: return 0.0
    if t < 23.4: return 360.0 * (t - 19.2) / 4.2
    return 360.0
def elev_deg(t):
    if t < 7.0: return 26.0
    if t < 9.5: return seg(t, 7.0, 9.5, 26, 5)
    if t < 13.8: return 5.0
    if t < 15.8: return seg(t, 13.8, 15.8, 5, 24)
    return 24.0

SUB = 4
lam = np.zeros(N * SUB + 1)
lam[0] = math.pi + 2 * math.pi * (0 - 0.55) / 1.8
T_TAIL, TAIL = 23.2, 1.5
for k in range(1, len(lam)):
    t = k / (FPS * SUB)
    if t <= T_TAIL:
        lam[k] = lam[k - 1] + 2 * math.pi / period(t) / (FPS * SUB)
    else:
        if t - 1 / (FPS * SUB) <= T_TAIL:
            l0 = lam[k - 1]; tgt = math.pi + 2 * math.pi * math.ceil((l0 - math.pi) / (2 * math.pi) + 1.0)
            D = tgt - l0
        lam[k] = l0 + D * eout((t - T_TAIL) / TAIL)
        if t >= T_TAIL + TAIL: lam[k] = tgt
def lam_at(t): return float(np.interp(t * FPS * SUB, np.arange(len(lam)), lam))

def moon3d(l, phi):
    s = math.sin(TILT) * math.sin(l - phi)
    k = math.sqrt(max(0.0, 1 - s * s))
    return (R * k * math.cos(l), R * s, R * k * math.sin(l))

# new-moon events
EVENTS = []
for k in range(1, len(lam)):
    a, b = (lam[k - 1] - math.pi) / (2 * math.pi), (lam[k] - math.pi) / (2 * math.pi)
    if math.floor(b + 1e-9) > math.floor(a + 1e-9):
        t = k / (FPS * SUB); ph = math.radians(phi_deg(t))
        y = R * math.sin(TILT) * math.sin(math.pi - ph)
        EVENTS.append((t, abs(y) < RE * 0.95))
YEAR = [e for e in EVENTS if 19.0 <= e[0] <= 23.25]

# ---------- projection ----------
def proj(p, e):
    x, y, z = p
    x1 = x * math.cos(AZ) + z * math.sin(AZ)
    z1 = -x * math.sin(AZ) + z * math.cos(AZ)
    Y = y * math.cos(e) - z1 * math.sin(e)
    k = 1 + z1 * 0.00035
    return (CX + x1 * k) * S, (CY - Y * k) * S, z1, k

# ---------- cached art ----------
def sphere(size, base, light=(-0.78, 0.25, 0.58), night=0.05, detail=None, rim=None):
    n = size
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    x = (xx - n / 2 + .5) / (n / 2); y = (yy - n / 2 + .5) / (n / 2)
    r2 = x * x + y * y; m = r2 <= 1
    z = np.sqrt(np.clip(1 - r2, 0, 1))
    L = np.array(light, np.float32); L /= np.linalg.norm(L)
    d = np.clip(x * L[0] + (-y) * L[1] + z * L[2], 0, 1)
    d = night + (1 - night) * d ** 0.85
    col = np.zeros((n, n, 3), np.float32) + np.array(base, np.float32)
    if detail is not None: col = detail(x, y, z, col)
    col = col * d[..., None]
    if rim is not None:
        f = ((1 - z) ** 3 * np.clip(d + .15, 0, 1))[..., None]
        col = col + np.array(rim, np.float32) * f
    a = np.clip((1 - np.sqrt(r2)) * n / 2 * 1.2, 0, 1) * 255
    out = np.dstack([np.clip(col, 0, 255), a]).astype(np.uint8)
    return Image.fromarray(out, "RGBA")

def earth_detail(x, y, z, col):
    land = (np.sin(x * 5.1 + 1) * np.cos(y * 4.3 - .4) + .6 * np.sin(x * 11 + y * 7) * np.cos(y * 9 - x * 3)
            + .45 * np.sin(y * 17 + x * 5) * np.sin(x * 13 - 2) )
    m = (land > .42)[..., None]
    green = np.array([70, 140, 80], np.float32); sand = np.array([170, 150, 90], np.float32)
    land_col = np.where((land > .85)[..., None], sand, green)
    col = np.where(m, land_col, col)
    cl = (np.sin(x * 9 + y * 3) * np.sin(y * 12 - x * 4) > .55)[..., None]
    return np.where(cl, col * .35 + 255 * .65, col)
def moon_detail(x, y, z, col):
    rng = np.random.default_rng(3)
    for _ in range(26):
        cx, cy, rr = rng.uniform(-.8, .8), rng.uniform(-.8, .8), rng.uniform(.05, .17)
        col = col * (1 - .35 * np.exp(-(((x - cx) ** 2 + (y - cy) ** 2) / rr ** 2)))[..., None]
    return col

EARTH = sphere(512, (45, 105, 205), night=0.04, detail=earth_detail, rim=(60, 120, 255))
MOON = sphere(256, (205, 205, 210), night=0.05, detail=moon_detail)

def make_bg():
    rng = np.random.default_rng(7)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    g = np.clip(yy / H, 0, 1)[..., None]
    img = np.array([5, 9, 22], np.float32) * (1 - g) + np.array([12, 24, 52], np.float32) * g
    img = np.broadcast_to(img, (H, W, 3)).copy()
    # sunlit haze: soft beam running right from the Sun, fading with distance
    sx, sy = 105, CY
    dy = (yy - sy) / 330.0
    haze = np.exp(-dy ** 2) * np.clip(1 - (xx - sx) / 2300, 0, 1) ** 1.5 * (xx > -9999)
    img += haze[..., None] * np.array([80, 56, 22], np.float32) * .55
    glow = np.exp(-(((xx - sx) ** 2 + (yy - sy) ** 2) / 170.0 ** 2))
    img += glow[..., None] * np.array([255, 170, 60], np.float32) * .55
    core = np.clip(1 - np.sqrt((xx - sx) ** 2 + (yy - sy) ** 2) / 62, 0, 1)
    img = img * (1 - core[..., None]) + np.array([255, 236, 190], np.float32) * core[..., None]
    for _ in range(260):
        x, y = rng.integers(0, W), rng.integers(0, H); b = rng.uniform(60, 200)
        if x < 350 and abs(y - sy) < 250: continue
        img[y, x] = np.minimum(255, img[y, x] + b)
        if b > 150 and 1 < x < W - 1: img[y, x + 1] += 40
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB")
    return im.resize((W * S, H * S), Image.BILINEAR).convert("RGBA")
BG = make_bg()
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = (1 - .38 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) ** 1.2)[..., None]

def F(sz, bold=False): return ImageFont.truetype(FONTB if bold else FONT, sz, layout_engine=ImageFont.Layout.RAQM)

def text_c(layer, xy, s, sz, alpha, rgb=(245, 247, 255), bold=False, shadow=True):
    d = ImageDraw.Draw(layer); f = F(sz, bold)
    kw = dict(font=f, anchor="mm", direction="rtl", language="ar")
    if shadow: d.text((xy[0], xy[1] + 2), s, fill=(0, 0, 0, int(alpha * .55)), **kw)
    d.text(xy, s, fill=rgb + (int(alpha),), **kw)

# script: (t_in, t_out, text)
LINES = [(0.35, 2.45, "كسوف الشمس"),
         (2.8, 6.6, "فلماذا لا يحدث كل شهر؟"),
         (7.0, 10.9, "مدار القمر مائل قليلًا"),
         (11.2, 14.9, "فيمرّ ظلّه فوق الأرض… أو تحتها"),
         (15.2, 18.9, "إلا حين يتقاطع المداران"),
         (19.3, 23.2, "موسما كسوف في السنة"),
         (24.0, 26.0, "الظلّ يخطئ الأرض أغلب الشهور")]

def line_alpha(t, a, b):
    return 255 * ease((t - a) / 0.22) * (1 - ease((t - (b - 0.22)) / 0.22)), 16 * (1 - ease((t - a) / 0.3))

def dashed(d, pts, fill, w, on=14, off=10):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        if L == 0: continue
        n = int(L // (on + off)) + 1
        for i in range(n):
            a = i * (on + off) / L; b = min(1, (i * (on + off) + on) / L)
            if a >= 1: break
            d.line([(x0 + (x1 - x0) * a, y0 + (y1 - y0) * a), (x0 + (x1 - x0) * b, y0 + (y1 - y0) * b)], fill=fill, width=w)

def new_layer(): return Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))

def paste_sprite(canvas, sprite, cx, cy, diam, alpha=1.0):
    d = max(2, int(diam))
    sp = sprite.resize((d, d), Image.LANCZOS)
    if alpha < 1:
        a = sp.getchannel("A").point(lambda v: int(v * alpha)); sp.putalpha(a)
    canvas.alpha_composite(sp, (int(cx - d / 2), int(cy - d / 2)))

def frame(i):
    t = i / FPS
    e = math.radians(elev_deg(t)); ph = math.radians(phi_deg(t)); l = lam_at(t)
    cv = BG.copy()
    emph = ease((t - 7.0) / 1.2) * (1 - ease((t - 15) / 1.5))      # orbit emphasis
    # --- plane and rings
    Ls = new_layer(); d = ImageDraw.Draw(Ls)
    ring = [proj((R * math.cos(a), 0, R * math.sin(a)), e) for a in np.linspace(0, 2 * math.pi, 181)]
    d.polygon([(x, y) for x, y, _, _ in ring], fill=(120, 170, 255, 22))
    back = [(x, y) for x, y, z, _ in ring if z < 0]
    dashed(d, [(x, y) for x, y, _, _ in ring] + [ring[0][:2]], (150, 190, 255, 120), 3 * S // 2, 16 * S // 2, 12 * S // 2)
    orb = [(a, moon3d(a, ph)) for a in np.linspace(0, 2 * math.pi, 241)]
    oc = (130 + int(60 * emph), 215, 255, 150 + int(90 * emph)); ow = int(3 * S + 2 * S * emph)
    pts = [(proj(p, e), a) for a, p in orb]
    seg_b, seg_f = [], []
    for (x, y, z, _), a in pts:
        (seg_b if z < 0 else seg_f).append(None) if False else None
    def runs(front):
        cur = []
        for (x, y, z, _), a in pts:
            if (z >= 0) == front: cur.append((x, y))
            else:
                if len(cur) > 1: yield cur
                cur = []
        if len(cur) > 1: yield cur
    for r in runs(False): d.line(r, fill=oc[:3] + (int(oc[3] * .55),), width=ow, joint="curve")
    cv.alpha_composite(Ls)

    mp = moon3d(l, ph); mx, my, mz, mk = proj(mp, e)
    sunside = mp[0] < 0
    tip3 = ((-0.3 * RE) if sunside else (mp[0] + R * 1.02), mp[1], mp[2]); tx, ty, tz, tk = proj(tip3, e)
    hit = math.hypot(mp[1], mp[2]) < RE * 0.95

    def draw_cone_and_moon():
        Lc = new_layer(); dc = ImageDraw.Draw(Lc)
        dx, dy = tx - mx, ty - my; Ln = math.hypot(dx, dy) or 1
        nx, ny = -dy / Ln, dx / Ln; rr = RM * mk * S * .98
        dc.polygon([(mx + nx * rr, my + ny * rr), (mx - nx * rr, my - ny * rr), (tx, ty)], fill=(2, 3, 9, 215))
        dc.line([(mx + nx * rr, my + ny * rr), (tx, ty)], fill=(255, 255, 255, 70), width=S)
        dc.line([(mx - nx * rr, my - ny * rr), (tx, ty)], fill=(255, 255, 255, 70), width=S)
        cv.alpha_composite(Lc)
        # motion trail
        sp = 2 * math.pi / period(t) / FPS
        nt = int(clamp(sp / 0.06, 0, 6))
        for k in range(nt, 0, -1):
            pp = moon3d(l - sp * k * .22, ph); px, py, _, pk = proj(pp, e)
            paste_sprite(cv, MOON, px, py, 2 * RM * pk * S, alpha=.10 + .04 * (nt - k))
        paste_sprite(cv, MOON, mx, my, 2 * RM * mk * S)
    if mz < 0: draw_cone_and_moon()

    # --- Earth
    ex, ey, _, ek = proj((0, 0, 0), e)
    halo = new_layer(); dh = ImageDraw.Draw(halo)
    dh.ellipse([ex - RE * S * 1.35, ey - RE * S * 1.35, ex + RE * S * 1.35, ey + RE * S * 1.35], fill=(80, 140, 255, 26))
    cv.alpha_composite(halo.filter(ImageFilter.GaussianBlur(14 * S)) if False else halo)
    paste_sprite(cv, EARTH, ex, ey, 2 * RE * ek * S)

    # --- recent new-moon pulse / shadow spot on Earth
    Lf = new_layer(); df = ImageDraw.Draw(Lf)
    for (te, h) in EVENTS:
        age = t - te
        if 0 <= age < 0.9 and (te < 19.0 or te > 23.25 or True):
            if h:
                sxp, syp = proj((-math.sqrt(max(1, RE * RE - mp[1] ** 2 - mp[2] ** 2)), mp[1], mp[2]), e)[:2]
                k = ease(age / .12)
                ra = (1 - ease(age / .9))
                rad = (RE * 0.5 + 70 * ease(age / .9)) * S
                df.ellipse([ex - rad, ey - rad, ex + rad, ey + rad], outline=(255, 196, 70, int(200 * ra)), width=3 * S)
    final_hold = t >= 24.7
    if hit and sunside and abs(mp[2]) < RE * .9:
        sxp, syp = proj((-RE * 0.5, mp[1] * .8, mp[2] * .4), e)[:2]
        r0 = 11 * S
        for q, a in ((r0 * 2.2, 40), (r0 * 1.6, 90), (r0, 235)):
            df.ellipse([sxp - q, syp - q, sxp + q, syp + q], fill=(2, 3, 8, a))
        df.ellipse([sxp - r0 * 1.8, syp - r0 * 1.8, sxp + r0 * 1.8, syp + r0 * 1.8], outline=(255, 196, 70, 230), width=2 * S)
    cv.alpha_composite(Lf)

    # --- front orbit, nodes, tip marker
    Lb = new_layer(); db = ImageDraw.Draw(Lb)
    for r in runs(True): db.line(r, fill=oc, width=ow, joint="curve")
    if 10.2 < t < 19.4:
        na = ease((t - 10.2) / .8) * (1 - ease((t - 18.6) / .8))
        n1 = proj((R * math.cos(ph), 0, R * math.sin(ph)), e); n2 = proj((-R * math.cos(ph), 0, -R * math.sin(ph)), e)
        dashed(db, [n1[:2], n2[:2]], (255, 255, 255, int(110 * na)), 2 * S)
        for n in (n1, n2):
            r0 = 11 * S
            db.ellipse([n[0] - r0, n[1] - r0, n[0] + r0, n[1] + r0], fill=(255, 255, 255, int(235 * na)), outline=(255, 196, 70, int(255 * na)), width=3 * S)
    if mx < CX * S and (6.0 < t):
        pass
    # drop-line from shadow tip to the plane: shows the miss distance
    gx, gy, _, _ = proj((tip3[0], 0, tip3[2]), e)
    near = clamp(1.4 - abs(mp[2]) / 70) if sunside else 0.0   # only at new moon
    if near > 0:
        col = (255, 196, 70) if hit else (255, 120, 120)
        dashed(db, [(tx, ty), (gx, gy)], col + (int(200 * near),), 2 * S, 8 * S // 2, 6 * S // 2)
        r0 = 9 * S
        db.ellipse([tx - r0, ty - r0, tx + r0, ty + r0], outline=col + (int(255 * near),), width=3 * S)
        if not hit:
            q = 5 * S
            db.line([(tx - q, ty - q), (tx + q, ty + q)], fill=col + (int(255 * near),), width=3 * S)
            db.line([(tx - q, ty + q), (tx + q, ty - q)], fill=col + (int(255 * near),), width=3 * S)
        else:
            db.ellipse([tx - 4 * S, ty - 4 * S, tx + 4 * S, ty + 4 * S], fill=col + (int(255 * near),))
    cv.alpha_composite(Lb)
    if mz >= 0: draw_cone_and_moon()

    out = cv.resize((W, H), Image.LANCZOS).convert("RGB")
    arr = np.asarray(out, np.float32) * VIG
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")

    # --- 1x layer: words, labels, timeline
    T = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for (a, b, s) in LINES:
        if a - .05 <= t <= b + .05:
            al, rise = line_alpha(t, a, b)
            if al > 1: text_c(T, (W / 2, 150 + rise), s, 68, al)
    if t > 7.0:
        text_c(T, (W / 2, 1030), "ميل المدار ٥° فقط في الواقع — مُبالغ فيه هنا للتوضيح", 26, 150 * ease((t - 7) / .6), rgb=(190, 200, 225), shadow=False)
    if 10.6 < t < 19.2:
        na = ease((t - 10.6) / .6) * (1 - ease((t - 18.6) / .6))
        for sgn in (1, -1):
            n = proj((sgn * R * math.cos(ph), 0, sgn * R * math.sin(ph)), e)
            text_c(T, (n[0] / S, n[1] / S - 36), "عُقدة", 30, 230 * na, rgb=(255, 214, 120))
    if t > 19.0:
        al = ease((t - 19.0) / .5) * (1 - ease((t - 24.3) / .5))
        x0, x1, y = 1540, 380, 905           # right-to-left: January on the right
        d = ImageDraw.Draw(T)
        d.line([(x0 + 30, y), (x1 - 30, y)], fill=(180, 195, 230, int(110 * al)), width=2)
        for j, (te, h) in enumerate(YEAR[:12]):
            if t >= te:
                px = x0 + (x1 - x0) * j / max(1, len(YEAR[:12]) - 1)
                age = t - te
                pop = 1 + .8 * (1 - ease(age / .35))
                r = (13 if h else 8) * pop
                col = (255, 196, 70) if h else (130, 145, 180)
                d.ellipse([px - r, y - r, px + r, y + r], fill=col + (int(255 * al),))
        text_c(T, (1540 + 80, y - 44), "السنة", 28, 170 * al, rgb=(190, 200, 225), shadow=False)
        d.ellipse([1020, y + 44, 1036, y + 60], fill=(255, 196, 70, int(255 * al)))
        text_c(T, (980, y + 52), "كسوف", 28, 220 * al, rgb=(255, 214, 120), shadow=False)
        d.ellipse([840, y + 48, 852, y + 60], fill=(130, 145, 180, int(255 * al)))
        text_c(T, (780, y + 52), "لا كسوف", 28, 200 * al, rgb=(190, 200, 225), shadow=False)
    out.alpha_composite(T)
    fade = ease(t / .35) * (1 - ease((t - (DUR - .25)) / .25) * 0)
    if fade < 1:
        out = Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 255)), out, fade)
    return out.convert("RGB")

def work(i): return frame(i).tobytes()

if __name__ == "__main__":
    if sys.argv[1] == "--still":
        frame(int(float(sys.argv[2]) * FPS)).save(sys.argv[3]); sys.exit()
    if sys.argv[1] == "--info":
        print("events", len(EVENTS), "year dots", len(YEAR), [(round(a, 2), h) for a, h in YEAR]); print("lam end", lam[-1], (lam[-1] - math.pi) / (2 * math.pi)); sys.exit()
    out = sys.argv[1]
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-an", "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p",
                           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    with Pool(4) as p:
        for k, b in enumerate(p.imap(work, range(N), chunksize=4)):
            ff.stdin.write(b)
            if k % 120 == 0: print(k, "/", N, flush=True)
    ff.stdin.close(); ff.wait()
