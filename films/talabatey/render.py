"""Talabatey app ad - 9:16 1080x1920 @60fps, 23.5 s. Built from the client's own screenshots + logo.
python3 render.py video.mp4      (silent picture; audio.py makes the score, mux.sh joins)
python3 render.py --still T out.png"""
import sys, math, subprocess
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from multiprocessing import Pool
import crops as C

W, H, FPS, DUR = 1080, 1920, 60, 23.5
N = int(round(DUR * FPS))
RED = (233, 57, 70); INK = (26, 26, 30); WHITE = (255, 255, 255)
FD = "fonts/"

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def eout(x): x = clamp(x); return 1 - (1 - x) ** 3
def ein(x): x = clamp(x); return x ** 3
def back(x, s=1.6):
    x = clamp(x) - 1; return 1 + x * x * ((s + 1) * x + s)
def lerp(a, b, u): return a + (b - a) * u

# ---------- assets ----------
SRC = {k: Image.open(f"src/{k}.png").convert("RGB") for k in ["home_a", "home_b", "home_c", "banner50", "mandi"]}
def crop(spec): s, b = spec; return SRC[s].crop(b)

def rr_mask(w, h, r, ss=3):
    m = Image.new("L", (w * ss, h * ss), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w * ss - 1, h * ss - 1], r * ss, fill=255)
    return m.resize((w, h), Image.LANCZOS)

def tile_rgba(spec):
    im = crop(spec).convert("RGBA"); w, h = im.size
    im.putalpha(rr_mask(w, h, int(w * 0.215))); return im
TILE = {k: tile_rgba(v) for k, v in C.TILES.items()}
def unwhite(im):
    """white UI background -> transparent, keeping the label's own ink colour"""
    x = np.asarray(im.convert("RGB")).astype(np.float32)
    al = np.clip((255 - x.min(axis=2)) / 200, 0, 1)
    c = (x - 255 * (1 - al[..., None])) / np.maximum(al[..., None], 1e-3)
    return Image.fromarray(np.dstack([np.clip(c, 0, 255), al * 255]).astype(np.uint8), "RGBA")
LABEL = {k: unwhite(SRC[s].crop((b[0] - 20, b[3] + 4, b[2] + 20, b[3] + C.LABEL_H))) for k, (s, b) in C.TILES.items()}
BADGE = crop(C.BADGE247).convert("RGBA")
bm = Image.new("L", BADGE.size, 0); ImageDraw.Draw(bm).rounded_rectangle([3, 3, BADGE.size[0] - 4, BADGE.size[1] - 4], 32, fill=255)
BADGE.putalpha(bm)
OFF = crop(C.OFF30).convert("RGBA"); OFF.putalpha(rr_mask(*OFF.size, 18))
BANNER = crop(C.BANNER)
SCOOT = tile_rgba(C.SCOOTER)
CHIP_K = SRC["home_a"].crop((775, 711, 1090, 805)).convert("RGBA"); CHIP_K.putalpha(rr_mask(*CHIP_K.size, 22))
CHIP_F = SRC["home_a"].crop((380, 711, 758, 805)).convert("RGBA"); CHIP_F.putalpha(rr_mask(*CHIP_F.size, 22))
# app panel pieces
HEADER = crop(C.HEADER); NAV = crop(C.NAV)
FEED = Image.new("RGB", (1284, 180 + 900 * 3), WHITE)
FEED.paste(crop(C.TOPCARD), (0, 0))
for j, c in enumerate(C.CARDS): FEED.paste(crop(c), (0, 180 + 900 * j))
VIEW = 2107 - 680 - 185
PK = 0.69; PX, PY = (W - 1284 * PK) / 2, 380
PW, PH = int(1284 * PK), int(2107 * PK)
PMASK = rr_mask(PW, PH, 46)
# logo wordmark (white on brand red) -> white RGBA
lg = np.asarray(Image.open("src/logo.png").convert("RGB")).astype(np.float32)
a = np.clip((lg.min(axis=2) - 110) / 120, 0, 1)
ys, xs = np.where(a > 0.05); a = a[ys.min() - 4:ys.max() + 5, xs.min() - 4:xs.max() + 5]
WORD = Image.fromarray(np.dstack([np.full(a.shape + (3,), 255, np.uint8), (a * 255).astype(np.uint8)]), "RGBA")

def font(w, sz): return ImageFont.truetype(FD + f"Tajawal-{w}.ttf", sz, layout_engine=ImageFont.Layout.RAQM)

@lru_cache(maxsize=256)
def shadow(w, h, r, blur, alpha):
    pad = blur * 3
    m = Image.new("L", (w + 2 * pad, h + 2 * pad), 0)
    ImageDraw.Draw(m).rounded_rectangle([pad, pad, pad + w, pad + h], r, fill=alpha)
    return m.filter(ImageFilter.GaussianBlur(blur)), pad

def put(cv, im, cx, cy, w, alpha=1.0, sh=0, rad=0.215):
    w = max(2, int(round(w))); h = max(2, int(round(im.size[1] * w / im.size[0])))
    sp = im.resize((w, h), Image.BICUBIC if w > im.size[0] else Image.LANCZOS)
    if sp.mode != "RGBA": sp = sp.convert("RGBA")
    if alpha < 1: sp.putalpha(sp.getchannel("A").point(lambda v: int(v * alpha)))
    x, y = int(round(cx - w / 2)), int(round(cy - h / 2))
    if sh:
        m, pad = shadow(w, h, int(w * rad), max(4, int(w * .06)), int(sh * alpha))
        layer = Image.new("RGBA", m.size, RED[:3] + (0,)); layer.putalpha(m)
        cv.alpha_composite(layer, (x - pad, y - pad + int(w * .05)))
    cv.alpha_composite(sp, (x, y))
    return h

def ghost(cv, im, path, t, w_of, n=4, span=0.03, sh=0):
    """motion trail: draw earlier positions faintly, then the real one"""
    p0 = path(t); p1 = path(t - span)
    dist = math.hypot(p0[0] - p1[0], p0[1] - p1[1])
    k = int(clamp(dist / 60, 0, n))
    for j in range(k, 0, -1):
        p = path(t - span * j / k)
        put(cv, im, p[0], p[1], w_of(t - span * j / k), alpha=0.18 + 0.1 * (k - j) / k)
    put(cv, im, p0[0], p0[1], w_of(t), sh=sh)

def headline(cv, s, t, a, b, y=250, col=INK, size=92, w="ExtraBold"):
    if not (a - .02 <= t <= b + .02): return
    u = eout((t - a) / 0.16); v = 1 - ease((t - (b - 0.13)) / 0.13)
    al = u * v
    if al <= 0: return
    L = Image.new("RGBA", (W, 260), (0, 0, 0, 0))
    ImageDraw.Draw(L).text((W / 2, 130), s, font=font(w, size), fill=col + (int(255 * al),), anchor="mm", direction="rtl", language="ar")
    if u < 1: L = L.filter(ImageFilter.GaussianBlur((1 - u) * 6))
    cv.alpha_composite(L, (0, int(y - 130 + 26 * (1 - u))))

# ---------- layout ----------
SEQ = ["فطور", "لحوم", "أسماك", "حلويات", "مرطبات", "زهور", "معجنات", "ماركت", "مطاعم"]
GRID_ORDER = ["مطاعم", "توفير", "ماركت", "حلويات", "لحوم", "أسماك", "تجهيزات", "دايت", "زهور", "مرطبات", "معجنات", "فطور"]
GT = 250
def gpos(i):
    r, c = divmod(i, 3); return 540 + (1 - c) * 310, 560 + r * 370   # RTL: first item on the right
# put مطاعم on the middle column of row 1 by swapping
GRID = {}
order = GRID_ORDER[:]; order[0], order[4] = order[4], order[0]
for i, k in enumerate(order): GRID[k] = gpos(i)
HERO = GRID["مطاعم"]
APP_TILE = (PX + 1136 * PK, PY + (475 - 150) * PK); APP_TW = 254 * PK

def scroll(t):
    s = 0.0
    for a, b, d in ((6.75, 7.45, 620), (8.15, 8.85, 640), (9.5, 10.25, 360)):
        s += d * eout((t - a) / (b - a))
    return s
S_END = scroll(99)
OFF_IN_FEED = 180 + 900 * 2 + (1476 - 1445)
OFF_APP = (PX + 1090 * PK, PY + (680 + OFF_IN_FEED - S_END + 37) * PK)

def panel_img(t):
    P = Image.new("RGB", (1284, 2107), WHITE)
    P.paste(HEADER, (0, 0))
    s = int(scroll(t)); P.paste(FEED.crop((0, s, 1284, s + VIEW)), (0, 680))
    P.paste(NAV, (0, 680 + VIEW))
    P = P.resize((PW, PH), Image.LANCZOS).convert("RGBA"); P.putalpha(PMASK)
    return P

def bg(col): return Image.new("RGBA", (W, H), col + (255,))

def soft_blobs(cv, t, strength=1.0):
    L = Image.new("RGBA", (W // 4, H // 4), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    for (x, y, r, ph) in ((60, 90, 120, 0), (210, 380, 140, 2), (120, 260, 90, 4)):
        xx = x + 18 * math.sin(t * .6 + ph); yy = y + 14 * math.cos(t * .5 + ph)
        d.ellipse([xx - r, yy - r, xx + r, yy + r], fill=RED + (int(22 * strength),))
    L = L.filter(ImageFilter.GaussianBlur(40)).resize((W, H), Image.BILINEAR)
    cv.alpha_composite(L)

# ---------- frame ----------
def frame(i):
    t = i / FPS
    if t < 16.55: cv = bg(WHITE); soft_blobs(cv, t, 1.0 if t < 5.6 or t > 11.0 else 0.0)
    else: cv = bg(WHITE)

    # S1: one tile, many cravings
    if t < 2.5:
        k = 0 if t < 0.5 else min(8, 1 + int((t - 0.5) / 0.25))
        sw = 0 if k == 0 else 0.5 + (k - 1) * 0.25
        pop = 1 + 0.09 * (1 - eout((t - sw) / 0.13)) if k else 1
        size = 520 * (1 + 1.4 * (1 - eout(t / 0.24))) * pop
        put(cv, TILE[SEQ[k]], HERO[0], HERO[1], size, alpha=clamp(t / 0.08), sh=70)
        lab = LABEL[SEQ[k]]; put(cv, lab, HERO[0], HERO[1] + size / 2 + 60, lab.size[0] * 1.9 * pop, alpha=clamp((t - .15) / .1))
        headline(cv, "شتشتهي اليوم؟", t, 0.12, 2.42)

    # S2: the grid of everything
    if 2.5 <= t < 6.2:
        hero_w = lerp(520, GT, eout((t - 2.5) / 0.3))
        for j, k in enumerate(order):
            if k == "مطاعم": continue
            gx, gy = GRID[k]; dx, dy = gx - HERO[0], gy - HERO[1]; dl = math.hypot(dx, dy) or 1
            t0 = 2.52 + 0.03 * j
            t_out = 5.5 + 0.012 * (12 - j)
            def path(tt, gx=gx, gy=gy, dx=dx, dy=dy, dl=dl, t0=t0, t_out=t_out):
                u = eout((tt - t0) / 0.36); v = ein((tt - t_out) / 0.3)
                far = 1500
                return (gx + dx / dl * far * (1 - u) + dx / dl * far * v, gy + dy / dl * far * (1 - u) + dy / dl * far * v)
            if t < t0: continue
            p = path(t)
            if -300 < p[0] < W + 300 and -300 < p[1] < H + 300:
                ghost(cv, TILE[k], path, t, lambda tt: GT, sh=40)
                la = clamp((t - t0 - .3) / .15) * (1 - clamp((t - t_out) / .1))
                if la > 0: put(cv, LABEL[k], p[0], p[1] + GT / 2 + 34, LABEL[k].size[0] * 0.92, alpha=la)
        # hero travels into the app
        u = ease((t - 5.5) / 0.45)
        hx, hy = lerp(HERO[0], APP_TILE[0], u), lerp(HERO[1], APP_TILE[1], u); hw = lerp(hero_w, APP_TW, u)
        reveal = eout((t - 5.78) / 0.4)
        if reveal < 1:
            put(cv, TILE["مطاعم"], hx, hy, hw, sh=40 * (1 - u))
            if t > 4.3:
                bw = BADGE.size[0] * hw / 254 * (1 + .5 * (1 - eout((t - 4.3) / .18)))
                put(cv, BADGE, hx + 142 / 254 * hw * .5 + hw * .2, hy - hw * .52, bw)
            la = 1 - clamp((t - 5.45) / .1)
            if la > 0: put(cv, LABEL["مطاعم"], hx, hy + GT / 2 + 34, LABEL["مطاعم"].size[0] * .92, alpha=la)
        headline(cv, "كلشي بتطبيق واحد", t, 2.62, 5.45)

    # S3: inside the app
    if 5.75 <= t < 11.3:
        tint = ease((t - 5.6) / .4) * (1 - ease((t - 10.85) / .3))
        if tint > 0:
            cv.alpha_composite(Image.new("RGBA", (W, H), (253, 236, 238, int(255 * tint))))
        P = panel_img(t)
        sc = 1 - 0.08 * ease((t - 10.8) / .35); al = 1 - ease((t - 10.85) / .3)
        if al > 0:
            reveal = eout((t - 5.78) / 0.4)
            pw = int(PW * sc); ph = int(PH * sc)
            Q = P.resize((pw, ph), Image.LANCZOS) if sc != 1 else P
            qx, qy = int(W / 2 - pw / 2), int(PY + PH / 2 - ph / 2)
            m, pad = shadow(pw, ph, 46, 26, int(70 * al))
            sl = Image.new("RGBA", m.size, (120, 20, 30, 0)); sl.putalpha(m); cv.alpha_composite(sl, (qx - pad, qy - pad + 18))
            if reveal < 1:     # circular matte grows from the tile that matched
                cm = Image.new("L", (pw, ph), 0); r = 1900 * reveal
                cx, cy = APP_TILE[0] - qx, APP_TILE[1] - qy
                ImageDraw.Draw(cm).ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
                Q = Q.copy(); Q.putalpha(Image.fromarray(np.minimum(np.asarray(Q.getchannel("A")), np.asarray(cm))))
            if al < 1: Q = Q.copy(); Q.putalpha(Q.getchannel("A").point(lambda v: int(v * al)))
            cv.alpha_composite(Q, (qx, qy))
        headline(cv, "أطيب المطاعم قريبة منك", t, 6.05, 10.7, y=215, size=80)

    # S4: deals
    if 10.75 <= t < 12.25:
        u = eout((t - 10.8) / .38)
        bx, by = lerp(OFF_APP[0], 540, u), lerp(OFF_APP[1], 960, u)
        bw = lerp(OFF.size[0] * PK, 760, u) * (1 + .04 * math.sin(max(0, t - 11.2) * 9) * (1 - clamp((t - 11.2) / .8)))
        fly = ein((t - 12.0) / .2)
        put(cv, OFF, bx, by - 1400 * fly, bw, sh=60)
        headline(cv, "عروض وخصومات", t, 11.0, 11.98, y=600)
    if 12.0 <= t < 16.8:
        # 50% tile slams, then opens into the banner
        u = eout((t - 12.0) / .16)
        m = ease((t - 12.35) / .28)
        bw_, bh_ = 1000, int(1000 * BANNER.size[1] / BANNER.size[0])
        push = 1 + 0.035 * clamp((t - 12.6) / 1.4)
        up = eout((t - 14.0) / .32)
        ex = ein((t - 16.5) / .25)
        cx, cy = 540 - 1500 * ex, lerp(960, 640, up)
        s_up = lerp(1, .9, up)
        tw = lerp(320 * (1 + 2 * (1 - u)), bw_ * push * s_up, m); th = lerp(320 * (1 + 2 * (1 - u)), bh_ * push * s_up, m)
        r = lerp(69 * (1 + 2 * (1 - u)), 40, m)
        tw, th = int(tw), int(th)
        box = Image.new("RGBA", (tw, th))
        ban = BANNER.resize((tw, int(tw * BANNER.size[1] / BANNER.size[0])), Image.LANCZOS)
        if ban.size[1] < th: ban = BANNER.resize((int(th * BANNER.size[0] / BANNER.size[1]), th), Image.LANCZOS)
        bb = ban.crop(((ban.size[0] - tw) // 2, (ban.size[1] - th) // 2, (ban.size[0] - tw) // 2 + tw, (ban.size[1] - th) // 2 + th)).convert("RGBA")
        tl = TILE["توفير"].resize((tw, th), Image.LANCZOS)
        box = Image.blend(tl, bb, clamp(m * 1.4)) if m > 0 else tl
        box.putalpha(rr_mask(tw, th, int(r), ss=2))
        msk, pad = shadow(tw, th, int(r), 24, 80)
        sl = Image.new("RGBA", msk.size, (150, 20, 30, 0)); sl.putalpha(msk); cv.alpha_composite(sl, (int(cx - tw / 2 - pad), int(cy - th / 2 - pad + 20)))
        cv.alpha_composite(box, (int(cx - tw / 2), int(cy - th / 2)))
        # chips
        for chip, tl0, y in ((CHIP_K, 14.3, 1170), (CHIP_F, 14.75, 1390)):
            if t >= tl0:
                def path(tt, tl0=tl0, y=y):
                    return (lerp(1500, 540, eout((tt - tl0) / .3)) - 1500 * ein((tt - 16.5 - (tl0 - 14.3) * .3) / .25), y)
                ghost(cv, chip, path, t, lambda tt, c=chip: c.size[0] * 1.9, sh=40)
        headline(cv, "اختار عرضك", t, 14.25, 16.45, y=250)

    # S5: delivery - the scooter pulls the brand red across
    if t >= 16.55:
        sx = lerp(1350, -320, (t - 16.6) / 0.9) if t < 17.6 else None
        if t < 17.6:
            edge = max(0, sx + 120)
            cv.alpha_composite(Image.new("RGBA", (int(W - edge) + 1, H), RED + (255,)), (int(edge), 0)) if edge < W else None
            if 16.6 <= t:
                d = ImageDraw.Draw(cv)
                for j, yy in enumerate((800, 900, 1020, 1110)):
                    x0 = sx + 200 + 40 * j
                    d.line([(x0, yy), (x0 + 260 + 60 * (j % 2), yy)], fill=(255, 255, 255, 200), width=6)
                ghost(cv, SCOOT, lambda tt: (lerp(1350, -320, (tt - 16.6) / 0.9), 960), t, lambda tt: 380, sh=0)
        else:
            cv = bg(RED)
            # scooter parks under the line, later leads the logo in
            if t < 20.55:
                p_in = back((t - 18.0) / .42, 1.2)
                xs = lerp(1400, 540, p_in) if t < 20.2 else lerp(540, -360, ein((t - 20.2) / .32))
                if t >= 18.0:
                    ghost(cv, SCOOT, lambda tt: ((lerp(1400, 540, back((tt - 18.0) / .42, 1.2)) if tt < 20.2 else lerp(540, -360, ein((tt - 20.2) / .32))), 1330), t, lambda tt: 300)
            headline(cv, "ويوصل لباب بيتك", t, 17.7, 20.15, y=930, col=WHITE, size=100)
            if t >= 20.2:
                xs = lerp(540, -360, ein((t - 20.2) / .32))
                ww = 860; wh = int(WORD.size[1] * ww / WORD.size[0])
                s = 1 + 0.05 * (1 - eout((t - 20.4) / .5))
                wim = WORD.resize((int(ww * s), int(wh * s)), Image.LANCZOS)
                wx, wy = int(540 - wim.size[0] / 2), int(880 - wim.size[1] / 2)
                cut = int(clamp(xs + 150 - wx, 0, wim.size[0]))   # reveal follows the scooter (right to left)
                if cut < wim.size[0]:
                    part = wim.crop((cut, 0, wim.size[0], wim.size[1])); cv.alpha_composite(part, (wx + cut, wy))
                # CTA pill
                pu = back((t - 21.0) / .3, 1.4)
                if t >= 21.0:
                    pw, ph = int(820 * pu), int(150 * pu)
                    if pw > 10:
                        L = Image.new("RGBA", (820, 150), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
                        d.rounded_rectangle([0, 0, 819, 149], 75, fill=WHITE + (255,))
                        d.text((410, 80), "حمّل طلباتي واطلب هسّه", font=font("ExtraBold", 64), fill=RED + (255,), anchor="mm", direction="rtl", language="ar")
                        L = L.resize((pw, ph), Image.LANCZOS)
                        cv.alpha_composite(L, (540 - pw // 2, 1240 - ph // 2))
    out = cv.convert("RGB")
    if t < 0.06: out = Image.blend(Image.new("RGB", (W, H), WHITE), out, t / 0.06)
    return out

def work(i): return frame(i).tobytes()

if __name__ == "__main__":
    if sys.argv[1] == "--still": frame(int(float(sys.argv[2]) * FPS)).save(sys.argv[3]); sys.exit()
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-an", "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p",
                           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", sys.argv[1]], stdin=subprocess.PIPE)
    with Pool(4) as p:
        for k, b in enumerate(p.imap(work, range(N), chunksize=4)):
            ff.stdin.write(b)
            if k % 240 == 0: print(k, "/", N, flush=True)
    ff.stdin.close(); ff.wait()
