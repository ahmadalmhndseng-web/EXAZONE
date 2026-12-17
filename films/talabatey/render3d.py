"""Talabatey ad - 3D treatment. Same cut, words and score as render.py; every object is a
thick card in perspective. python3 render3d.py video.mp4 | --still T out.png"""
import sys, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from multiprocessing import Pool
import render as B
from render import (W, H, FPS, DUR, N, RED, INK, WHITE, clamp, ease, eout, ein, back, lerp,
                    TILE, LABEL, BADGE, OFF, BANNER, SCOOT, CHIP_K, CHIP_F, WORD, SEQ, order, GRID,
                    PW, PH, PMASK, APP_TILE, APP_TW, OFF_APP, headline, panel_img, soft_blobs, bg, font, rr_mask)

FOC = 1700.0
D2R = math.pi / 180

def rot(v, rx, ry, rz=0.0):
    x, y, z = v
    c, s = math.cos(ry * D2R), math.sin(ry * D2R); x, z = x * c + z * s, -x * s + z * c
    c, s = math.cos(rx * D2R), math.sin(rx * D2R); y, z = y * c - z * s, y * s + z * c
    c, s = math.cos(rz * D2R), math.sin(rz * D2R); x, y = x * c - y * s, x * s + y * c
    return x, y, z
def proj(P):
    X, Y, Z = P; Z = max(Z, -FOC * 0.8); s = FOC / (FOC + Z)
    return 540 + (X - 540) * s, 960 + (Y - 960) * s, s

PAD = 3
_pad = {}
def padded(img):
    k = id(img)
    if k not in _pad:
        im = img.convert("RGBA"); p = Image.new("RGBA", (im.size[0] + 2 * PAD, im.size[1] + 2 * PAD), (0, 0, 0, 0))
        p.paste(im, (PAD, PAD)); _pad[k] = (p, img)
    return _pad[k][0]

def warp(cv, img, pts, alpha=1.0):
    src = padded(img); w, h = src.size
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    x0, y0 = int(math.floor(min(xs))) - 1, int(math.floor(min(ys))) - 1
    x1, y1 = int(math.ceil(max(xs))) + 1, int(math.ceil(max(ys))) + 1
    if x1 < 0 or y1 < 0 or x0 > W or y0 > H or x1 - x0 < 2 or y1 - y0 < 2 or (x1 - x0) * (y1 - y0) > 6e6: return
    area = 0.5 * abs(sum(pts[i][0] * pts[(i + 1) % 4][1] - pts[(i + 1) % 4][0] * pts[i][1] for i in range(4)))
    if area < 4: return
    srcp = [(0, 0), (w, 0), (w, h), (0, h)]
    A, b = [], []
    for (x, y), (u, v) in zip(pts, srcp):
        x -= x0; y -= y0
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); b.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); b.append(v)
    try: c = np.linalg.solve(np.array(A, float), np.array(b, float))
    except np.linalg.LinAlgError: return
    out = src.transform((x1 - x0, y1 - y0), Image.PERSPECTIVE, tuple(c), Image.BICUBIC)
    if alpha < 1: out.putalpha(out.getchannel("A").point(lambda v: int(v * alpha)))
    cv.alpha_composite(out, (x0, y0))

_sil = {}
def silhouette(img, col):
    k = (id(img), col)
    if k not in _sil:
        a = img.convert("RGBA").getchannel("A"); s = Image.new("RGBA", img.size, col + (255,)); s.putalpha(a)
        _sil[k] = (s, img)
    return _sil[k][0]

SHAD = Image.new("L", (256, 96), 0); ImageDraw.Draw(SHAD).ellipse([28, 24, 228, 72], fill=255)
SHAD = SHAD.filter(ImageFilter.GaussianBlur(14))
def ground(cv, cx, cy, w, alpha):
    w = int(w); h = max(2, int(w * 96 / 256))
    if w < 4 or alpha <= 0: return
    m = SHAD.resize((w, h), Image.BILINEAR).point(lambda v: int(v * alpha))
    L = Image.new("RGBA", (w, h), (120, 20, 30, 0)); L.putalpha(m)
    cv.alpha_composite(L, (int(cx - w / 2), int(cy - h / 2)))

def card(cv, front, C, w, h, rx, ry, rz=0, depth=40, side=(170, 30, 45), back_img=None, alpha=1.0, shadow=0.0, sil_src=None):
    cx, cy, cz = C
    def P(u, v, z): x, y, zz = rot((u, v, z), rx, ry, rz); return proj((cx + x, cy + y, cz + zz))
    nz = rot((0, 0, -1), rx, ry, rz)[2]
    facing = nz < 0
    if shadow > 0:
        g = proj((cx, cy + h * 0.62 + 40, cz))
        ground(cv, g[0], g[1], w * g[2] * 1.05, shadow * alpha)
    sil_base = sil_src if sil_src is not None else front
    sil_dark = silhouette(sil_base, tuple(int(c * .72) for c in side)); sil = silhouette(sil_base, side)
    s_here = proj((cx, cy, cz))[2]
    n = int(clamp(depth * s_here / 5, 3, 12))
    zs = np.linspace(depth / 2, -depth / 2, n + 1)[:-1] if facing else np.linspace(-depth / 2, depth / 2, n + 1)[:-1]
    for j, z in enumerate(zs):
        im = sil_dark if j < n * 0.5 else sil
        pts = [P(-w / 2, -h / 2, z), P(w / 2, -h / 2, z), P(w / 2, h / 2, z), P(-w / 2, h / 2, z)]
        warp(cv, im, [p[:2] for p in pts], alpha)
    if facing:
        z = -depth / 2
        warp(cv, front, [P(-w / 2, -h / 2, z)[:2], P(w / 2, -h / 2, z)[:2], P(w / 2, h / 2, z)[:2], P(-w / 2, h / 2, z)[:2]], alpha)
    else:
        z = depth / 2; bi = back_img if back_img is not None else sil
        warp(cv, bi, [P(w / 2, -h / 2, z)[:2], P(-w / 2, -h / 2, z)[:2], P(-w / 2, h / 2, z)[:2], P(w / 2, h / 2, z)[:2]], alpha)

def flat(cv, img, C, w, rx, ry, rz=0, alpha=1.0):
    h = img.size[1] * w / img.size[0]; cx, cy, cz = C
    def P(u, v): x, y, z = rot((u, v, 0), rx, ry, rz); return proj((cx + x, cy + y, cz + z))[:2]
    warp(cv, img, [P(-w / 2, -h / 2), P(w / 2, -h / 2), P(w / 2, h / 2), P(-w / 2, h / 2)], alpha)

def world(local, center, rx, ry, rz=0):
    x, y, z = rot(local, rx, ry, rz); return (center[0] + x, center[1] + y, center[2] + z)

PSIDE = (222, 223, 230)
PBACK = Image.new("RGBA", (PW, PH), (238, 238, 242, 255)); PBACK.putalpha(PMASK)
CHIP_SIDE = (205, 206, 214)
GC = (540, 1115, 0)
def group_rot(t): return 14.0, lerp(-16, 12, ease((t - 2.5) / 3.2)), 0.0
def panel_pose(t):
    ry = lerp(-100, -14, eout((t - 5.62) / .5)) + lerp(0, 8, ease((t - 6.2) / 4.4))
    ry += lerp(0, -45, ein((t - 10.8) / .4))
    return (540, 1107, lerp(0, 900, ein((t - 10.8) / .4))), 8.0, ry
HERO_LOCAL = (GRID["مطاعم"][0] - GC[0], GRID["مطاعم"][1] - GC[1], 0)
def app_tile_pose(t):
    c, rx, ry = panel_pose(t)
    return world((APP_TILE[0] - 540, APP_TILE[1] - 1107, -18), c, rx, ry), rx, ry

def frame(i):
    t = i / FPS
    cv = bg(WHITE)
    if t < 16.55: soft_blobs(cv, t, 1.0 if t < 5.6 or t > 11.0 else 0.0)

    # S1 - one thick tile flipping through cravings
    if t < 2.5:
        p = 0.0
        if t >= 0.5:
            k = min(8, 1 + int((t - 0.5) / 0.25)); sw = 0.5 + (k - 1) * 0.25
            p = (k - 1) + eout((t - sw) / 0.15)
        k = int(math.ceil(p - 1e-9)) if p > 0 else 0
        fi = SEQ[k if k % 2 == 0 else k - 1]; bi = SEQ[k if k % 2 == 1 else max(0, k - 1)]
        u = eout(t / 0.32)
        z = lerp(2600, 0, u); rx = lerp(55, 12, u) + 3 * math.sin(t * 2.1)
        ry = lerp(-70, -16, u) + 9 * math.sin(t * 2.4) + 180 * p
        card(cv, TILE[fi], (540, 880, z), 470, 470, rx, ry, 0, 80, back_img=TILE[bi], shadow=.5 * u)
        lab = LABEL[SEQ[int(round(p))]]
        B.put(cv, lab, 540, 880 + 300, lab.size[0] * 1.9, alpha=clamp((t - .15) / .1))
        headline(cv, "شتشتهي اليوم؟", t, 0.12, 2.42)

    # S2 - grid in perspective, camera orbiting
    if 2.5 <= t < 6.15:
        grx, gry, _ = group_rot(t)
        items = []
        for j, k in enumerate(order):
            if k == "مطاعم": continue
            gx, gy = GRID[k]; loc = (gx - GC[0], gy - GC[1], 0)
            t0 = 2.52 + 0.035 * j; t_out = 5.45 + 0.015 * (12 - j)
            if t < t0: continue
            u = eout((t - t0) / 0.42); v = ein((t - t_out) / 0.32)
            if v >= 1: continue
            wc = world(loc, GC, grx, gry)
            dx, dy = loc[0], loc[1]; dl = math.hypot(dx, dy) or 1
            c = (wc[0] + dx / dl * 900 * v, wc[1] + dy / dl * 900 * v, wc[2] + 2600 * (1 - u) + 1800 * v)
            items.append((c[2], k, c, grx + 12 * (1 - u), gry - 80 * (1 - u) + 70 * v, t0))
        # hero
        hu = eout((t - 2.5) / 0.35)
        hero_g = world(HERO_LOCAL, GC, grx, gry)
        m = ease((t - 5.5) / 0.6)
        if t < 6.12:
            tp, trx, try_ = app_tile_pose(max(t, 5.5))
            hc = (lerp(lerp(540, hero_g[0], hu), tp[0], m), lerp(lerp(880, hero_g[1], hu), tp[1], m), lerp(hero_g[2] * hu, tp[2], m))
            hw = lerp(lerp(470, 250, hu), APP_TW, m)
            hrx = lerp(lerp(12, grx, hu), trx, m); hry = lerp(lerp(-16 + 9 * math.sin(2.5 * 2.4) + 1440, gry + 360, hu), try_ + 360, m)
            items.append((hc[2] - 1, "مطاعم", hc, hrx, hry, -1))
        for z, k, c, rx_, ry_, t0 in sorted(items, key=lambda q: -q[0]):
            w_ = hw if t0 == -1 else 250
            card(cv, TILE[k], c, w_, w_, rx_, ry_, 0, 46 * w_ / 250, shadow=.35 * (1 - m if t0 == -1 else 1))
            la = (clamp((t - t0 - .35) / .15) if t0 != -1 else 1) * (1 - clamp((t - 5.42) / .1))
            if la > 0:
                lc = world((0, w_ / 2 + 36, -20), c, rx_ if t0 != -1 else grx, gry)
                flat(cv, LABEL[k], lc, LABEL[k].size[0] * .92 * w_ / 250, rx_ if t0 != -1 else grx, gry, alpha=la)
            if t0 == -1 and t > 4.3:
                bc = world((w_ * .36, -w_ * .52, -24 * w_ / 250 - 2), c, rx_, ry_)
                bs = (1 + .5 * (1 - eout((t - 4.3) / .18)))
                flat(cv, BADGE, bc, BADGE.size[0] * w_ / 254 * bs, rx_, ry_)
        headline(cv, "كلشي بتطبيق واحد", t, 2.62, 5.45)

    # S3 - the app as a slab
    if 5.62 <= t < 11.3:
        tint = ease((t - 5.6) / .4) * (1 - ease((t - 10.85) / .3))
        if tint > 0: cv.alpha_composite(Image.new("RGBA", (W, H), (253, 236, 238, int(255 * tint))))
        c, rx, ry = panel_pose(t)
        al = 1 - ease((t - 10.9) / .3)
        if al > 0:
            card(cv, panel_img(t), c, PW, PH, rx, ry, 0, 36, side=PSIDE, back_img=PBACK, alpha=al, shadow=.45, sil_src=PBACK)
        headline(cv, "أطيب المطاعم قريبة منك", t, 6.05, 10.7, y=215, size=80)

    # S4 - deals
    if 10.75 <= t < 12.25:
        c, rx, ry = panel_pose(10.8)
        start = world((OFF_APP[0] - 540, OFF_APP[1] - 1107, -20), c, rx, ry)
        u = eout((t - 10.8) / .42); fly = ein((t - 12.0) / .2)
        cc = (lerp(start[0], 540, u), lerp(start[1], 960, u) - 1500 * fly, lerp(start[2], 0, u))
        w_ = lerp(OFF.size[0] * B.PK, 760, u)
        card(cv, OFF, cc, w_, w_ * OFF.size[1] / OFF.size[0], lerp(rx, 10, u) + 4 * math.sin(t * 3), lerp(ry, -12, u) - 360 * (1 - u) + 6 * math.sin(t * 2.5),
             0, lerp(10, 34, u), side=CHIP_SIDE, shadow=.4)
        headline(cv, "عروض وخصومات", t, 11.0, 11.98, y=600)
    if 12.0 <= t < 16.8:
        u = eout((t - 12.0) / .18); f = eout((t - 12.35) / .42)
        up = eout((t - 14.0) / .32); ex = ein((t - 16.5) / .25)
        bw_, bh_ = 1000, 1000 * BANNER.size[1] / BANNER.size[0]
        sz = ease((f - .35) / .3)
        w_ = lerp(320, bw_, sz) * lerp(1, .9, up); h_ = lerp(320, bh_, sz) * lerp(1, .9, up)
        cc = (540 - 1500 * ex, lerp(960, 640, up), lerp(2400, 0, u))
        ry = -14 + 180 * f + 7 * math.sin(t * 1.9) + 60 * ex; rx = lerp(40, 10, u) + 3 * math.sin(t * 1.5)
        banner = BANNER.convert("RGBA"); banner.putalpha(rr_mask(*banner.size, 46))
        if "_BAN" not in globals():
            globals()["_BAN"] = banner
        card(cv, TILE["توفير"], cc, w_, h_, rx, ry, 0, lerp(70, 44, sz), back_img=_BAN, shadow=.45, sil_src=TILE["توفير"] if sz < .5 else _BAN)
        for chip, tl0, y in ((CHIP_K, 14.3, 1170), (CHIP_F, 14.75, 1390)):
            if t >= tl0:
                v = eout((t - tl0) / .36); out = ein((t - 16.5 - (tl0 - 14.3) * .3) / .25)
                cw = chip.size[0] * 1.9
                card(cv, chip, (lerp(1500, 540, v) - 1500 * out, y, lerp(900, 0, v)), cw, cw * chip.size[1] / chip.size[0],
                     8, lerp(80, -10, v) + 5 * math.sin(t * 2.2 + y) + 70 * out, 0, 30, side=CHIP_SIDE, shadow=.35)
        headline(cv, "اختار عرضك", t, 14.25, 16.45, y=250)

    # S5/S6 - delivery and the mark
    if t >= 16.55:
        if t < 17.6:
            sx = lerp(1350, -320, (t - 16.6) / 0.9); edge = max(0, sx + 120)
            if edge < W: cv.alpha_composite(Image.new("RGBA", (int(W - edge) + 1, H), RED + (255,)), (int(edge), 0))
            d = ImageDraw.Draw(cv)
            for j, yy in enumerate((800, 900, 1020, 1110)):
                x0 = sx + 200 + 40 * j; d.line([(x0, yy), (x0 + 260 + 60 * (j % 2), yy)], fill=(255, 255, 255, 200), width=6)
            if t >= 16.6:
                card(cv, SCOOT, (sx, 960, 0), 380, 380, 10, -38, -6, 60, side=(190, 190, 198))
        else:
            cv = bg(RED)
            if 18.0 <= t < 20.55:
                p_in = back((t - 18.0) / .42, 1.2)
                xs = lerp(1400, 540, p_in) if t < 20.2 else lerp(540, -400, ein((t - 20.2) / .32))
                ry = lerp(-60, -18, clamp(p_in)) + 10 * math.sin(t * 2.3) + (-40 * ein((t - 20.2) / .32))
                card(cv, SCOOT, (xs, 1360, 0), 300, 300, 12, ry, 0, 50, side=(190, 190, 198), shadow=.3)
            headline(cv, "ويوصل لباب بيتك", t, 17.7, 20.15, y=930, col=WHITE, size=100)
            if t >= 20.3:
                u = back((t - 20.3) / .6, 1.3)
                ww = 860; wh = ww * WORD.size[1] / WORD.size[0]
                ry = lerp(88, 0, u); rx = lerp(20, 6, clamp(u))
                card(cv, WORD, (540, 880, 0), ww, wh, rx, ry, 0, 64, side=(150, 22, 36))
                if t >= 21.0:
                    pu = back((t - 21.0) / .32, 1.4)
                    if "_CTA" not in globals():
                        L = Image.new("RGBA", (820, 150), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
                        d.rounded_rectangle([0, 0, 819, 149], 75, fill=WHITE + (255,))
                        d.text((410, 80), "حمّل طلباتي واطلب هسّه", font=font("ExtraBold", 64), fill=RED + (255,), anchor="mm", direction="rtl", language="ar")
                        globals()["_CTA"] = L
                    if pu > 0.02:
                        card(cv, _CTA, (540, 1250, 0), 820 * pu, 150 * pu, lerp(-50, 6, clamp(pu)), 0, 0, 34, side=(176, 34, 48))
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
