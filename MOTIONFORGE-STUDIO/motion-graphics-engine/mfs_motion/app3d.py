"""A 3D film for an app (style 20, layer type "app3d"): five scenes, drawn as real space with motion blur and lens blur.

  phone   the phone spins in, its cards lift off the glass, the camera flies from one named thing to the next, circles the logo,
          rings of light grow out of it and the app's icon stands up in them
  glass   the icon as a tumbling plate of red glass between three words
  wall    a white wall through a wide lens: a title, a word in a box, the big claim in the brand's colour; the picture closes to a band
  neon    solid lit words in the dark, the last one golden, dripping, with steel rods falling round it
  logo    the mark comes out of a flash of blur, a line below it

Every scene is written in its own time (CUTS and the seconds in the code: one film of 15.5 s). clock() maps the layer's own times onto it: "cuts" are
the four seconds where scenes change, and every word of "words" gives its scene its moment: part "item0".. and "circle0".. on the phone, "glass0".."glass2",
"wall0".."wall2", "neon0".."neon2", "tag" and "touch" (the contact). A scene that has more time than it was written for moves at its own speed and then rests.
"""
import functools
import hashlib
import json
import math

import numpy as np
from scipy.interpolate import PchipInterpolator

from . import app3d_art as A
from . import brand_scenes as B

KINDS = ("film",)
COLOURS = ("main", "second")
PARTS = {"item": 3, "circle": 3, "glass": 3, "wall": 3, "neon": 3}
CUTS = (6.85, 8.60, 10.95, 13.0, 15.5)
W2 = 1.9 / A.SW  # screen pixels to units


def cl(x, a=0., b=1.): return a if x < a else b if x > b else x
def ss(x): x = cl(x); return x * x * (3 - 2 * x)
def io(x): x = cl(x); return 8 * x ** 4 if x < .5 else 1 - (-2 * x + 2) ** 4 / 2
def outc(x): return 1 - (1 - cl(x)) ** 3
def oute(x): x = cl(x); return 1 if x >= 1 else 1 - 2 ** (-10 * x)
def back(x, s=1.7): x = cl(x); return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2
def seg(t, a, b): return cl((t - a) / (b - a))
def mix(a, b, k): return a + (b - a) * k


lin = cl


def keys(t, ks):
    """[(time, values, curve into it)]"""
    if t <= ks[0][0]:
        return np.array(ks[0][1], float)
    for (a, va, _), (b, vb, f) in zip(ks, ks[1:]):
        if t < b:
            return mix(np.array(va, float), np.array(vb, float), f((t - a) / (b - a)))
    return np.array(ks[-1][1], float)


# --- times --------------------------------------------------------------------------------------------------

def said(L):
    return {q["part"]: q for q in L["words"] if q.get("part")}


def stops(L):
    """Where the camera goes on the phone: [(part, it arrives, it leaves)], and the second at which the way round the logo begins."""
    c0, w = L["cuts"][0], said(L)
    orbit = min(L.get("orbit", c0 - 1.41), c0 - .8)
    rows = sorted((q["t"], p) for p, q in w.items() if p[:-1] in ("item", "circle") and q.get("stop", True) and q["t"] < orbit - .2)
    rows = [(max(1.22, t - .12) if i == 0 else t, p) for i, (t, p) in enumerate(rows)]
    keep = []
    for t, p in rows:  # what is named only a moment before the next thing is passed by: the eye needs time on each
        while keep and t - keep[-1][0] < .55:
            keep.pop()
        keep.append((max(1.22, t) if keep else max(1.22, t - .12 if p != rows[0][1] else t), p))
    rows, out = keep, []
    for i, (t, p) in enumerate(rows):
        end = max(rows[i + 1][0], t + .2) if i + 1 < len(rows) else orbit
        out.append([p, t, end])
    for q, n in zip(out, [*out[1:], None]):
        q[2] = q[2] - min(.32, .45 * (q[2] - q[1])) if n else q[2]
    return [tuple(q) for q in out if q[2] > q[1]], orbit


def _spread(rows):
    """Seconds in order and never two at once. rows: [[own, out]], the first and the last stay."""
    for a, b in zip(rows, rows[1:]):
        b[1] = max(b[1], a[1] + .02)
    for a, b in zip(rows[-2::-1], rows[:0:-1]):
        a[1] = min(a[1], b[1] - .02)
    return rows


def clock(L):
    """The layer's seconds -> the film's own: a function."""
    if L.get("clock"):
        a, b = zip(*L["clock"])
        return PchipInterpolator(a, b)
    (c0, c1, c2, c3), w, (_, orbit) = L["cuts"], said(L), stops(L)
    at = lambda p, d: w[p]["t"] if p in w else d
    rows = [[5.44, orbit], [5.76, orbit + min(.32, .3 * (c0 - orbit))], [6.72, min(c0 - .06, orbit + 1.28)], [6.85, c0]]
    n = c1 - c0
    g = [at(f"glass{i}", None) for i in range(3)]
    rows += [[o, t] for o, t in zip((7.0, 7.42, 8.0), g) if t is not None]
    rows += [[8.28, c1 - min(.32, .2 * n)], [8.60, c1]]
    n, big = c2 - c1, at("wall2", None)
    up = c2 - min(.33 + .16 * max(0, n - 2.35), .3 * n)
    if (box := at("wall1", None)) is not None:
        rows += [[9.02, box - .16], [9.18, box]]
    if big is not None:
        rows += [[9.56, big - .16], [9.72, big], [9.92, big + .2]]
        rows += [[10.14, max(big + .28, up - .48)], [10.40, max(big + .50, up - .22)]]
    rows += [[10.62, up], [10.87, c2 - .08], [10.95, c2]]
    n, two, end = c3 - c2, at("neon1", None), at("neon2", None)
    rows += [[11.38, c2 + min(.43, .2 * n)]] if two is None or two > c2 + .7 else []
    if two is not None:
        rows += [[11.52, two], [11.74, two + .24]]
    if end is not None:
        rows += [[12.02, end - .10], [12.13, end], [12.42, end + .32], [12.62, end + .56]]
    rows += [[12.89, c3 - .12], [13.0, c3]]
    keep = [0, *(next(i for i, r in enumerate(rows) if r[0] == c) for c in CUTS[:4])]
    for a, b in zip(keep, keep[1:]):
        rows[a:b + 1] = _spread(rows[a:b + 1])
    own, out = zip(*rows)
    far = L["end"] - L["start"] + 1
    out, own = [orbit - 1, *out, c3 + far], [4.44, *own, 13.0 + far]
    return PchipInterpolator(out, own)


# --- the glass ----------------------------------------------------------------------------------------------
GLASS = """in vec2 t; uniform mat4 iPV, iM; uniform vec3 eye; uniform vec3 half_, hue; uniform float rad, asp, glow; uniform sampler2D mark, line; uniform vec2 markq; uniform vec4 lineq; uniform mat4 iL; out vec4 o;
float tw=1.;
float sd(vec3 p){ vec3 q=abs(p)-half_+rad; q.z=abs(p.z)-half_.z+.05; vec2 a=max(q.xy,0.); float d2=length(a)+min(max(q.x,q.y),0.)-rad; vec2 w=vec2(d2+.05, abs(p.z)-half_.z+.05); return length(max(w,0.))+min(max(w.x,w.y),0.)-.05; }
vec3 nor(vec3 p){ vec2 e=vec2(.0015,0.); return normalize(vec3(sd(p+e.xyy)-sd(p-e.xyy),sd(p+e.yxy)-sd(p-e.yxy),sd(p+e.yyx)-sd(p-e.yyx))); }
float bx(vec3 r, vec3 d, float w){ return smoothstep(1.-w,1.-w*.3,dot(r,normalize(d))); }
vec3 env(vec3 r){ vec3 c=mix(.10*hue,.75*hue,smoothstep(-.7,.9,r.y*.6-r.z*.4)); c+=1.9*mix(hue,vec3(1.),.26)*bx(r,vec3(.2,1.,.5),.10); c+=1.3*mix(hue,vec3(1.),.05)*bx(r,vec3(-1.,.25,.2),.08); c+=1.6*mix(hue,vec3(1.),.52)*bx(r,vec3(1.,-.3,.35),.05); c*=mix(1.,.12,smoothstep(.15,.45,abs(fract(r.x*1.6+r.y*.7)-.5))*step(r.z,.55)); return c; }
vec3 world(vec3 ro, vec3 rd){ vec4 a=iL*vec4(ro,1.), b=iL*vec4(rd,0.); vec3 c=env(rd); if(abs(b.z)>1e-4){ float k=-a.z/b.z; if(k>0.){ vec2 q=(a.xyz+b.xyz*k).xy; vec2 u=(q-lineq.xy)/lineq.zw+.5; u.y=1.-u.y; if(all(greaterThan(u,vec2(0)))&&all(lessThan(u,vec2(1)))) c+=tw*vec3(1.3,1.0,.95)*texture(line,u).a; } } return c; }
void main(){ vec4 a=iPV*vec4(t*2.-1.,-1.,1.), b=iPV*vec4(t*2.-1.,1.,1.); vec3 ro=a.xyz/a.w, rd=normalize(b.xyz/b.w-ro);
 vec3 p0=(iM*vec4(ro,1.)).xyz, d0=normalize((iM*vec4(rd,0.)).xyz); float R0=length(half_)+.02, bb=dot(p0,d0), cc=dot(p0,p0)-R0*R0, h=bb*bb-cc; if(h<0.) discard; h=sqrt(h);
 float s=-bb-h; bool hit=false; vec3 p; for(int i=0;i<48;i++){ p=p0+d0*s; float d=sd(p); if(d<.0008){hit=true;break;} s+=d; if(s>-bb+h) break; } if(!hit) discard;
 mat3 B=transpose(mat3(iM)); vec3 n=nor(p); float F=.04+.96*pow(1.-max(dot(n,-d0),0.),5.);
 tw=mix(1.,.07,smoothstep(.75,.97,abs(n.z))); vec3 rw=normalize(B*reflect(d0,n)); vec3 col=vec3(0); vec3 refl=env(rw);
 for(int c=0;c<3;c++){ float eta=1./(1.44+.025*float(c)); vec3 q=p-n*.004, d=refract(d0,n,eta); float len=0.; vec3 dd=d;
  for(int k=0;k<3;k++){ float st=.01; for(int i=0;i<28;i++){ float e=-sd(q+d*st); if(e<.0012) break; st+=max(e,.002); } q+=d*st; len+=st; vec3 m=-nor(q); vec3 e2=refract(d,m,1./eta); if(dot(e2,e2)>.01){ dd=e2; break; } d=reflect(d,m); q+=m*.006; dd=d; }
  vec3 wo=(inverse(iM)*vec4(q,1.)).xyz; vec3 w=world(wo,normalize(B*dd)); vec3 ab=exp(-len*(.15+2.*(1.-hue)*vec3(1.,1.,.83))); col[c]=(w*ab)[c]+(.62*hue)[c]*(1.-exp(-len*1.1)); }
 col=mix(col,refl,F);
 if(abs(n.z)>.8){ vec2 m=p.xy/markq; if(all(lessThan(abs(m),vec2(.5)))){ float w=texture(mark,vec2(m.x+.5,.5-m.y)).a; col=mix(col,(p.z>0.?vec3(1.):.5*mix(hue,vec3(1.),.1)),w*(p.z>0.?.96:.5)); } }
 col+=mix(hue,vec3(1.),.23)*pow(1.-abs(n.z),2.)*.10*step(.05,abs(n.z));
 o=vec4(col*glow,1.); }"""

DROPS = ((-.98, .17, 12.36, .06), (-.62, .34, 12.40, .075), (-.30, .20, 12.46, .06), (.04, .42, 12.38, .08), (.40, .24, 12.48, .06), (.72, .15, 12.44, .055), (1.0, .30, 12.42, .07))
LOOK = {"phone": dict(bar=.10, ca=.006, vig=.40, th=.35, bloom=(.10, .13, .15, .12)), "glass": dict(bar=.10, ca=.012, vig=.35, th=.30, bloom=(.12, .16, .18, .16)),
        "wall": dict(bar=1.7, ca=.05, vig=.72, bloom=(.02, .02, .02, .02)), "neon": dict(bar=.42, ca=.03, vig=.2, th=.30, bloom=(.12, .16, .18, .14)),
        "logo": dict(bar=0., ca=.004, vig=.1, bloom=(.14, .18, .18, .14))}
NAMES = tuple(LOOK)


class Film:
    """One layer at one size, with everything it needs on the renderer."""

    def __init__(self, L, w, h, image):
        from .gl import SC, Engine, R, T, slab
        self.R, self.T, self.SC = R, T, SC
        self.L, self.asp = L, w / h
        g = self.g = Engine(w, h)
        tx, font = g.texture, L["font"]
        self.hue, power = A.linear(L["colors"]["main"])
        self.pale = lambda k, a=1.: tuple(a * mix(self.hue, 1., k))  # the brand's colour with some white in it
        self.dye = tuple(self.hue)
        self.ink = tuple(self.hue * cl(power, .30, .80) * .80)  # the big claim on the wall
        gold, _ = A.linear(L["colors"]["second"])
        self.gold = tuple(1.75 * gold)
        self.word = {p: q["text"] for p, q in said(L).items()}
        self.rtl = -1 if not any("\u0590" <= c <= "\u08ff" for c in "".join(self.word.get(f"glass{i}", "") for i in range(3)) or "ع") else 1
        logo = image(L["logo"]) if L.get("logo") else None
        self.mark_a = A.mark(logo, L["brand"], font)
        self.mark, self.ratio = tx(self.mark_a), self.mark_a.shape[0] / self.mark_a.shape[1]
        self.icon = tx(A.tile(self.mark_a, L["colors"]["main"]))
        self.ui = {k: (tx(a), x, y, ww, hh) for k, (a, x, y, ww, hh) in A.screen(L, image, self.mark_a, 1.8 if h > 1000 else 1.).items()}
        self.rad, self.soft = g.light(3.2), g.light(1.5)
        self.shadow = tx(A.shade(322, 412, 12, 40, 1., .3))
        self.body, self.plate = g.mesh(slab(2.0, 4.12, .335, .115, .06)), g.mesh(slab(1.88, .92, .27, .05, .035))
        self.lens, self.btn = g.mesh(slab(.40, .40, .2, .06, .02)), g.mesh(slab(.05, .42, .025, .03, .012, 5))
        self.glassp = g.prog(GLASS)
        self.rod, self.drip = tx(A.rod()), tx(A.drip())
        self.t, self.lt = {}, {}  # lines: (texture, w, h, baseline, middle); words in letters
        for p, s in self.word.items():
            if p[:-1] in ("glass", "wall", "neon") or p in ("tag", "touch"):
                small = p in ("tag", "touch")
                a, *box = A.line(s, L["ui"] if small else font, 200 if small else 400)
                self.t[p] = (tx(a), *box)
                if p[:-1] == "neon":
                    self.t[p + "*"] = (tx(A.bevelled(a)), *box)
        for p in ("glass0", "wall0", "neon0", "neon2"):
            if p in self.word:
                ls, ww = A.letters(self.word[p], font)
                self.lt[p] = ([(tx(a), tx(A.bevelled(a)), *r) for a, *r in ls], ww)
        self.rows = [(tx(a), *box) for a, *box in (A.line(s, font, stroke=5) for s in L["outline"])]
        self.stops, self.orbit = stops(L)
        self.warp = clock(L)
        self.camera()
        self.hidden = frozenset()

    def show(self, part): return part in self.word and part not in self.hidden

    def fit(self, part, size, wide):
        """The size of a word that may be `wide` units at most."""
        w = self.lt[part][1] if part in self.lt else self.t[part][1] - .3
        return min(size, wide / max(w, .01))

    # ---------------------------------------------------------------- phone
    ORB = [  # round the logo, in the film's own time: azimuth, height angle, distance, lift of the target, roll
        (5.44, (-118, 62, 3.1, 0., 6), lin), (5.76, (-103, 52, 2.35, .05, 7), io), (5.90, (-96, 50, 2.3, .05, 6), lin),
        (6.36, (62, 27, 2.75, .22, 0), io), (6.85, (92, 23, 2.15, .27, -2), ss)]

    def camera(self):
        """The camera's way over the phone, from the stops: eye, target, up towards z, roll, focus blur."""
        K = [(0.00, (0, 0, 30, 0, 0, 0, 0, 0, 0), lin), (0.90, (0, 0, 12.6, 0, -.05, 0, 0, 0, 0), outc)]
        self.hot, self.low = {}, []
        for n, (p, a, b) in enumerate(self.stops):
            i = int(p[-1])
            if p[:-1] == "item":
                x, side = .28 - .28 * i, (1, .6, -1)[i]
                if n == 0:
                    e, f = (x + .42 * side, -4.9, 5.2, x, -.62, .1, .35, 5 * side, .015), (x + .19 * side, -4.3, 4.3, x + .08 * side, -.62, .15, .4, 7 * side, .015)
                else:
                    x = .52 - .54 * i
                    d = (.43, -.63, -.89)[i]
                    e, f = (x + d, -3.2 + .05 * i, 3.2 - .05 * i, x, -.42, .3, .5, (6, -7, 8)[i], .018), (x + d * (.72 if i == 2 else .55), -3.1, 2.95 - .05 * i, x, -.42, .3, .5, (4, -4, 5)[i], .018)
            else:
                x, side = (.63, .20, -.20)[i], (1, 1, -1)[i]
                far = (.30, .42, -.55)[i]
                e, f = (x + far, -.75, 2.75, x, .16, .0, .5, 9 * side, .03), (x + far * .45, -.70, 2.40, x + .04 * side, .13, .0, .5, 6 * side, .03)
                if self.low and self.stops[n - 1][0][:-1] == "circle":
                    self.low[-1][2:] = b + .02, b + .27
                else:
                    self.low.append([a - .30, a - .07, b + .02, b + .27])
            if a > K[-1][0] + .9 and n:
                K.append((a - .32, K[-1][1], lin))
            K += [(a, e, io), (max(b, a + .05), f, lin)]
            self.hot[p] = (a - .17 if n else .96, b + .03)
        if len(K) == 2:
            K.append((max(1.6, self.orbit), (0, -1.2, 8.5, 0, .1, 0, .1, 3, .0), ss))
        self.CAM = K

    def cam(self, t, own):
        logo = self.at("logo")[0]
        c = keys(t, self.CAM)
        eye, at, w, roll, blur = c[:3], c[3:6], c[6], c[7], c[8]
        if t > self.orbit:
            az, el, d, up, r2 = keys(own, self.ORB)
            a, e = math.radians(az), math.radians(el)
            a2 = np.array([logo[0], logo[1], .12 + up])
            e2, k = a2 + d * np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)]), io(seg(own, 5.44, 5.76))
            eye, at, roll, w, blur = mix(eye, e2, k), mix(at, a2, k), mix(roll, r2, k), mix(w, 1., k), .035
        return eye, at, unit((0, 1 - w, w)), math.radians(roll), blur

    def at(self, k):
        _, x, y, w, h = self.ui[k]
        return np.array([(x + w / 2 - A.SW / 2) * W2, (A.SH / 2 - y - h / 2) * W2, .12]), w * W2, h * W2

    def phone(self, t, jit, lens):
        """t: seconds of the layer. Only the way round the logo runs on the film's own clock."""
        from .gl import look, persp
        g, R, T, SC, hue = self.g, self.R, self.T, self.SC, self.dye
        own = float(self.warp(t)) if t > self.orbit else 0.
        eye, at, up, roll, blur = self.cam(t, own)
        z = unit(eye - at)
        x = unit(np.cross(up, z))
        y = np.cross(z, x)
        eye = eye + (x * lens[0] + y * lens[1]) * blur * np.linalg.norm(eye - at) * .28
        g.begin(look(eye, at, up, roll), persp(38, self.asp), eye, jit)
        spin = 1 - outc(seg(t, -.12, 1.02)) if t < 1.02 else 0.
        M = R("z", -38 * spin ** 1.2 + 10 * math.sin(spin * 5) * spin) @ R("x", 60 * spin ** 1.5) @ R("y", 900 * spin)
        d, k, far = unit(eye - at), ss(seg(t, 0, .7)), np.linalg.norm(eye - at)
        back_ = np.eye(4)  # light behind the phone
        back_[:3, 0], back_[:3, 1], back_[:3, 2], back_[:3, 3] = x, y, z, at - d * 6
        g.quad(self.soft, back_, (far + 6) * 1.35, (far + 6) * 1.35, self.pale(0, .62), .022 * k + .003, add=True, depth=False)
        g.quad(self.rad, back_, (far + 6) * .72, (far + 6) * .95, hue, .13 * k, add=True, depth=False)
        g.solid(self.body, M, (.80, .77, .76), .8, .45, self.pale(.10))
        for xx, yy, hh in ((-1.005, .95, .8), (-1.005, .38, 1.), (-1.005, -.12, 1.), (1.005, .45, 1.7)):
            g.solid(self.btn, M @ T(xx, yy, 0) @ SC(1, hh), (.7, .67, .66), .8)
        fr = (M @ np.array([0, 0, 1, 0]))[:3] @ d  # which side faces the camera
        if fr < .15:
            g.solid(self.plate, M @ T(0, 1.52, -.14), (.74, .71, .70), .75)
            for lx, ly in ((.62, 1.74), (.62, 1.30), (.17, 1.52)):
                g.solid(self.lens, M @ T(lx, ly, -.20), (.30, .28, .28), .9)
                g.quad(self.soft, M @ T(lx, ly, -.262) @ R("y", 180), .56, .56, (.0, .0, .0), 1., cut=.35)
                g.quad(self.rad, M @ T(lx + .05, ly + .06, -.265) @ R("y", 180), .2, .2, self.pale(.12, .5), .7, add=True)
            w, h = A.fitted(self.mark_a, 1.0, .8)
            g.quad(self.mark, M @ T(0, -.35, -.117) @ R("y", 180), w, h, self.pale(0, .55), 1., cut=.5)
        if fr > -.15:
            g.quad(self.ui["base"][0], M @ T(0, 0, .1165), 1.9, 1.9 * A.SH / A.SW, gain=1.15, cut=.5)
        if fr < -.1:
            return
        lift = back(seg(t, .92, 1.34), 1.1)
        drop = 1 - .88 * max((ss(seg(t, a, b)) * (1 - ss(seg(t, c, e))) for a, b, c, e in self.low), default=0)  # the cards lie down while the camera is at the circles
        near = ss(seg(own, 5.5, 5.9))
        # height over the glass, tilt x, tilt y, turn, growth
        P = {"panel": (.30, 10, -5, 4, 1.03), "btn1": (.22, 8, 9, -3, 1.03), "btn2": (.20, 7, -12, 5, 1.03), "tab": (.12, 0, 0, 0, 1.),
             "item0": (.52, 13, 16, 5, 1.10), "item1": (.60, 15, 0, -2, 1.10), "item2": (.52, 13, -16, -5, 1.10), "logo": (.26 * (1 - near), 6 * (1 - near), 0, 0, 1.06)}
        hot = {p: ss(seg(t, a, a + .16)) * (1 - ss(seg(t, b, b + .2))) for p, (a, b) in self.hot.items()}
        for n in ("btn2", "btn1", "panel", "circle0-t", "circle1-t", "circle2-t", "new-t", "new", "circle0", "circle1", "circle2", "tab", "item2", "item1", "item0", "logo"):
            if n not in self.ui:
                continue
            c, w, h = self.at(n)
            z0, ax, ay, az, gr = P.get(n, (.002, 0, 0, 0, 1.))
            H = hot.get(n, 0.)
            if n[:-1] == "circle":
                z0, gr, l = .03 + .22 * H, 1 + .30 * H, 1. if t > .9 else 0.
            elif n.endswith("-t"):
                H = hot.get(n[:-2], 0.)
                z0, gr, c, l = .024, 1 + .22 * H, c - np.array([0, .06 * H, 0]), 1.
            elif n[:-1] == "item":
                l, z0, gr = lift * drop, z0 + .26 * H, gr + .10 * H
                ax, ay = ax * (1 + .5 * H), ay * (1 - .55 * H)
            else:
                l = lift * (mix(.35, 1, drop) if n in ("btn1", "btn2") else 1.)
            wob = math.sin(t * 2.1 + len(n) * 1.7) * l
            N = M @ T(c[0], c[1], c[2] + z0 * l + .008) @ R("z", az * l + .8 * wob) @ R("y", ay * l + 1.6 * wob) @ R("x", ax * l + 1.2 * wob) @ SC(1 + (gr - 1) * l)
            if z0 > .1 and l > .05:
                g.quad(self.shadow, M @ T(c[0], c[1] - .05 * l, .1185), w * 1.42, h * 1.36, (0, 0, 0), .75 * min(1, l), write=False)
            g.quad(self.ui[n][0], N, w, h, gain=1.12 + .5 * H, cut=.5)
            if n + "-f" in self.ui:
                fc, fw, fh = self.at(n + "-f")
                off = fc - c
                pop = .03 + .16 * l + .16 * H
                g.quad(self.ui[n + "-f"][0], N @ T(off[0], off[1] + .05 * H, pop) @ R("x", 8 * H) @ R("z", 5 * math.sin(t * 3) * H), fw * (1 + .16 * H), fh * (1 + .16 * H), gain=1.1 + .25 * H, cut=.5)
        if own > 5.86:
            self.holo(own, M)

    def holo(self, t, M):
        """Rings of light grow out of the logo and the app's icon stands up in them."""
        g, R, T, SC = self.g, self.R, self.T, self.SC
        c, w, _ = self.at("logo")
        r = w / 2 * 1.08
        g.quad(self.rad, M @ T(c[0], c[1], .135), w * 2.3, w * 2.3, self.pale(.03), .55 * ss(seg(t, 5.86, 6.3)), add=True, write=False)
        for i in range(5):
            a = t - 5.92 - i * .055
            if a <= 0:
                continue
            m = 60
            z = .02 + i * .052 * back(cl(a / .5), 1.2)
            for j in range(int(m * outc(a / .55))):  # drawn from both sides of the back at once
                u = 90 + (180 * (j // 2 + .5) / (m / 2)) * (1 if j % 2 else -1) + i * 9
                b, st = math.radians(u), 2 * math.pi * r / m
                N = M @ T(c[0] + r * math.cos(b), c[1] + r * math.sin(b), .13 + z) @ R("z", u + 90) @ R("x", 90)
                g.quad(None, N, st * 1.08, .0085, self.pale(.36), .95, gain=2.4, add=True, write=False)
                if i:
                    g.quad(None, N @ T(0, -.026, 0), st * 1.02, .052, self.pale(.06), .34 * cl(a / .4), add=True, write=False)
        a = t - 6.02
        if a > 0:
            k, turn = back(a / .5, 1.3), mix(-250, 0, outc(a / .75)) + mix(0, 16, ss(seg(t, 6.5, 6.9)))
            N = M @ T(c[0], c[1], .12 + .27 * k + .02 * math.sin(t * 4)) @ R("z", 180 + turn) @ R("x", 90) @ SC(max(.05, k))
            s = w * .92
            for q in range(7):
                g.quad(self.icon, N @ T(0, 0, -.045 + q * .0075), s, s, (.85, .80, .80), 1., gain=.9, cut=.5, side=True)
            g.quad(self.icon, N @ T(0, 0, .003), s, s, gain=.96, cut=.5)
            g.quad(self.icon, N @ T(0, 0, -.048) @ R("y", 180), s, s, gain=1., cut=.5)

    # ---------------------------------------------------------------- glass
    def glass(self, t, jit, lens):
        import moderngl

        from .gl import look, persp
        g, R, T, SC, u, r = self.g, self.R, self.T, self.SC, t - CUTS[0], self.rtl
        eye = np.array([0, 0, 19.6 * cl(.62 / self.asp, .62)])  # nearer when the picture is low
        roll = keys(t, [(6.85, (-62,), lin), (7.45, (-14,), outc), (8.28, (4,), ss), (8.62, (84,), lambda x: x ** 2.4)])[0]
        g.begin(look(eye, (0, 0, 0), (0, 1, 0)), persp(38, self.asp), eye, jit)
        W, fl = R("z", roll), math.exp(-u * 9)
        g.quad(self.soft, T(.0, -1. - 2 * fl, -4), 21 + 14 * fl, 25 + 10 * fl, self.pale(0, .80), .10 + 1.1 * fl, add=True, depth=False)
        for i, yy in enumerate((5.6, 1.9, -1.8, -5.4)):  # huge outlined words, one row after the other
            tex, ww, hh, *_ = self.rows[i % len(self.rows)]
            a = ss(seg(t, 7.0 + i * .16, 7.35 + i * .16)) * (1 - ss(seg(t, 8.4, 8.6)))
            g.quad(tex, W @ T(mix(1.6, 0, outc(seg(t, 7.0 + i * .16, 7.9 + i * .1))) + .25 * math.sin(i * 2.2), yy, -3), ww * 3.4, hh * 3.4, self.pale(.10), .11 * a, add=True, depth=False)
        sz = keys(t, [(6.85, (.5,), lin), (7.5, (1.06,), outc), (8.3, (1.12,), lin), (8.6, (.72,), lambda x: x * x)])[0]
        pul = 1 + .25 * math.sin(t * 9)
        g.quad(self.rad, T(0, 0, -1.2), 9.5 * sz, 9.5 * sz, self.pale(.01), .26 * pul ** .5, add=True, depth=False)
        g.quad(self.rad, T(0, 0, -1.1), 5.4 * sz, 5.4 * sz, self.pale(.14), .80 * pul, add=True, depth=False)
        if self.show("glass0"):  # on the side where reading begins, letter by letter; the others on the far side
            rng = np.random.default_rng(5)
            ls, ww = self.lt["glass0"]
            s = self.fit("glass0", .80, 2.2)
            x0 = r * (1.60 + ww * s / 2 - .12)
            for i, (tex, _, lx, ly, lw, lh) in enumerate(ls):
                a = t - 7.0 - i * .06
                k = back(a / .42, 1.5) if a > 0 else 0
                off = rng.uniform(-1, 1, 2) * (1 - k) * np.array([1.4, 1.6])
                g.quad(tex, W @ T(mix(0, x0 + lx * s, cl(k, 0, 1.3)) + off[0], mix(0, (ly - .30) * s, cl(k, 0, 1.3)) + off[1], -.5) @ R("z", 80 * (1 - k)), lw * s, lh * s, (1, .93, .91),
                       outc(a / .16) if a > 0 else 0, gain=1.5, depth=False)
        for p, tt, yy, s in (("glass1", 7.42, .40, .60), ("glass2", 8.0, -.50, .80)):
            if self.show(p):
                tex, ww, hh, *_ = self.t[p]
                s = self.fit(p, s, 2.05)
                q = back((t - tt) / .34, 1.4) if t > tt else 0
                yy = yy if "glass2" in self.word else 0.
                g.quad(tex, W @ T(r * mix(-.2, -1.56 - ww * s / 2 + .1, q), yy, -.5) @ R("z", 24 * (1 - q)), ww * s, hh * s, (1, .93, .91), outc((t - tt) / .14) if t > tt else 0, gain=1.5, depth=False)
        # the tumbling plate
        q = keys(t, [(6.85, (250, -250, 60), lin), (7.62, (0, 0, 0), outc), (8.22, (-7, 13, 0), ss), (8.62, (-30, 128, 10), lambda x: x ** 2.2)])
        q = q + np.array([4 * math.sin(t * 2.6), 7 * math.sin(t * 2.1), 0]) * ss(seg(t, 7.3, 7.7))
        M = W @ R("y", q[1]) @ R("x", q[0]) @ R("z", q[2]) @ SC(sz, sz, sz)
        g.c.enable(moderngl.DEPTH_TEST)
        g.c.disable(moderngl.BLEND)
        g.fbo.depth_mask = True
        tex, ww, hh = self.t["glass0"][:3] if "glass0" in self.t else (g.empty_picture(), 1., 1.)
        g.full(self.glassp, iPV=np.linalg.inv(g.PV), iM=np.linalg.inv(M), eye=tuple(eye), half_=(1.25, 1.25, .30), rad=.34, asp=self.asp, glow=1.0 + 1.6 * fl, hue=self.dye,
               mark=self.mark, markq=A.fitted(self.mark_a, 2.025, 1.45), line=tex, lineq=(.4 * r, 0., ww * 1.2, hh * 1.2), iL=np.linalg.inv(W @ T(0, 0, -.9)))

    # ---------------------------------------------------------------- white wall
    PAGE = [  # middle x, middle y, zoom, roll
        (8.60, (.15, .10, 1.30, -52), lin), (8.98, (.0, -.10, 1.10, -7), outc), (9.22, (-.02, -.35, 1.0, 0), ss), (9.58, (-.02, -.42, 1.03, 2), lin),
        (9.86, (-.62, -1.42, 1.0, 1), io), (10.16, (-.75, -1.47, 1.04, -1), lin), (10.40, (-.80, -1.50, 1.20, 0), io), (10.68, (-.80, -1.50, 1.27, 0), lin), (10.95, (-.70, -3.1, 1.05, -4), io)]

    def wall(self, t, jit, lens):
        g, R, T, r = self.g, self.R, self.T, self.rtl
        cx, cy, zm, roll = keys(t, self.PAGE)
        zm *= 1 + .02 * min(1.5, self.slack)
        s = max(1.56, 1.45 * self.asp) / zm  # half the width of the picture on the wall
        V = R("z", -roll) @ T(-cx, -cy, 0)
        g.begin(V, np.diag([1 / s, self.asp / s, -.01, 1.]), (0, 0, 1), jit)
        I, lights = np.linalg.inv(V), 1 - ss(seg(t, 10.86, 10.98))
        full = lambda col, al=1.: g.quad(None, I, 2 * s * 1.3, 2 * s / self.asp * 1.3, col, al, depth=False)
        full((.055, .046, .047))
        g.quad(self.soft, I, 2 * s * 1.9, 2 * s / self.asp * 1.25, (.71, .69, .695), 1., depth=False)
        if self.show("wall0"):
            ls, _ = self.lt["wall0"]
            z = self.fit("wall0", .62, 1.95)
            for i, (tex, _, lx, ly, lw, lh) in enumerate(ls):
                a = t - 8.62 - i * .085 * min(1, 5 / len(ls))
                if a <= 0:
                    continue
                k = a / .16
                y = mix(-.22, .07, outc(k)) if k < 1 else mix(.07, 0, back((a - .16) / .22, 2.4))
                g.quad(tex, T(lx * z, (ly - .30) * z + .16 + y, 0), lw * z, lh * z, (.052, .040, .043), cl(a / .1), depth=False)
        k = oute((t - 9.02) / .24) if t > 9.02 and "wall1" in self.word else 0  # a line opens into a box, the word comes up inside it
        if k > 0:
            tex, ww, hh, *_ = self.t["wall1"]
            sc = self.fit("wall1", .56, 1.70)
            wide = (ww - .20) * sc + .08
            w, h = mix(.012, wide, io((t - 9.08) / .2) if t > 9.08 else 0), .47
            x1 = max(.56, wide / 2)
            g.quad(None, T(r * (x1 - w / 2), -.44, 0), w, h * mix(.2, 1, k), (.012, .008, .009), 1., depth=False)
            q = 1 - back((t - 9.18) / .3, 1.3) if t > 9.18 else 1.
            H, hh2, yc = hh * sc, h * .985, -.44 - .02 - q * .5
            top, bot = min(yc + H / 2, -.44 + hh2 / 2), max(yc - H / 2, -.44 - hh2 / 2)  # only the part inside the box is drawn
            if top > bot and w > .7 * wide and self.show("wall1"):
                v0, v1 = (yc + H / 2 - top) / H, (yc + H / 2 - bot) / H
                g.quad(tex, T(r * (x1 - wide / 2), (top + bot) / 2, 0), ww * sc, top - bot, (.80, .75, .745), 1., depth=False, win=(0, v0, 1, v1 - v0))
        if t > 9.60 and self.show("wall2"):
            tex, ww, hh, *_ = self.t["wall2"]
            sc = self.fit("wall2", .70, 1.60)
            g.quad(tex, T(mix(-3.4, -.80, oute((t - 9.60) / .5)), -1.50, 0), ww * sc, hh * sc, self.ink, 1., depth=False)
        c = io(seg(t, 10.14, 10.40)) * (1 - io(seg(t, 10.62, 10.84)))  # the wall closes to a band and opens again
        if c > 0:
            H = s / self.asp
            gap = mix(H * 1.3, .60, c)
            for d in (1, -1):
                g.quad(None, I @ T(0, d * (gap + H), 0), 2 * s * 1.4, 2 * H, (0, 0, 0), 1., depth=False)
        if lights < 1:
            full((0, 0, 0), 1 - lights)
        g.quad(self.rad, T(-.70, -3.1, 0), 4.2, 3.4, self.pale(0, .80), .45 * ss(seg(t, 10.70, 10.88)), depth=False)  # the next word already glows below
        self.lit("neon0", 10.73, T(-.70, -3.12, 0), self.fit("neon0", .98, 2.15), self.pale(0, .42), glow=0, flat=True)

    # ---------------------------------------------------------------- neon
    def lit(self, p, t0, M, s, colr, glow=.6, flat=False, step=.05, order=None, fade=1.):
        """A solid word whose letters jump up one after the other."""
        g, T, t = self.g, self.T, self.now
        if p not in self.lt:
            return
        ls, ww = self.lt[p]
        if glow > 0:
            g.quad(self.rad, M @ T(0, .05, -.3), (ww + 2.6) * s, 3.4 * s, colr, .11 * glow * fade, add=True, depth=False)
        if not self.show(p):
            return
        step *= min(1, 6 / len(ls))
        if not flat and t > t0 + (len(ls) - 1) * step + .46:  # at rest the word is one piece
            tex, w1, h1, b1, mx = self.t[p]
            self.block(M @ T(mx * s, (b1 - h1 / 2 - .3) * s, 0), tex, self.t[p + "*"][0], w1 * s, h1 * s, colr, fade)
            return
        for i, (tex, bev, lx, ly, lw, lh) in enumerate(ls):
            a = t - t0 - (order[i] if order else i) * step
            if a > 0:
                y = mix(-.30, .10, outc(a / .14)) if a < .14 else mix(.10, 0, back((a - .14) / .3, 2.6))
                self.block(M @ T(lx * s, (ly - .3 + y) * s, 0), tex, bev, lw * s, lh * s, colr, cl(a / .10) * fade, 0 if flat else 10)

    def block(self, N, tex, bev, w, h, colr, al, deep=10):
        for q in range(deep):
            self.g.quad(tex, N @ self.T(0, 0, -(deep - q) * .012), w, h, tuple(c * (.22 + .10 * q / deep) + .010 for c in colr), al, depth=False)
        self.g.quad(bev, N, w, h, tuple(min(4., c * 1.75 + .05) for c in colr), al, depth=False)

    def neon(self, t, jit, lens):
        from .gl import look, persp
        g, T = self.g, self.T
        cx, cy, d, yaw, pit = keys(t, [(10.95, (0, .05, 7.0, 16, -10), lin), (11.42, (0, .0, 8.0, 7, -4), outc), (11.72, (.05, -.42, 6.9, -6, 3), io), (12.10, (.03, -.46, 6.5, -9, 4), lin),
                                       (12.36, (-.02, -1.62, 7.2, 7, -3), io), (12.95, (0, -1.62, 6.8, 0, 0), ss)])
        if "neon2" not in self.word and t > 11.72:  # nothing comes below, so the camera stays
            cx, cy, d, yaw, pit = mix(np.array([.05, -.42, 6.9, -6, 3]), np.array([.02, -.44, 6.5, 0, 0]), ss(seg(t, 11.72, 12.95)))
        d *= cl(.75 / self.asp, .75)
        lag = min(2., self.slack)  # held longer than it was written: the camera never stands still
        d, yaw = d * (1 + .05 * ss(lag) - .02 * lag), yaw + 1.6 * math.sin(self.since * 1.3) * ss(2 * lag)
        a, b = math.radians(yaw), math.radians(pit)
        eye = np.array([cx + d * math.sin(a) * math.cos(b), cy + d * math.sin(b), d * math.cos(a) * math.cos(b)])
        g.begin(look(eye, (cx, cy, 0), (0, 1, 0), math.radians(-yaw * .25)), persp(38, self.asp), eye, jit)
        gone = 1 - ss(seg(t, 12.22, 12.42)) if "neon2" in self.word else 1.
        end = 1 - ss(seg(t, 12.90, 13.08))
        s0 = self.fit("neon0", .98, 2.15) if "neon0" in self.word else 1.
        self.lit("neon0", 10.73, T(0, .28, 0), s0, self.pale(0, .86), 1., fade=gone)
        if t > 11.46 and self.show("neon1"):
            tex, ww, hh, *_ = self.t["neon1"]
            x, s = mix(-2.6, 0, oute((t - 11.46) / .42)), self.fit("neon1", .92, 2.20)
            g.quad(self.rad, T(x, -.62, -.3), 4.4 * s, 3. * s, (.75, .70, .70), .045 * gone, add=True, depth=False)
            self.block(T(x, -.60, .08), tex, self.t["neon1*"][0], ww * s, hh * s, (.52, .47, .46), gone * cl((t - 11.46) / .08))
        if t > 12.10 and "neon2" in self.word:
            ls, ww = self.lt["neon2"]
            s, Y, n = self.fit("neon2", .66, 2.24), -1.72, len(ls)
            order = [q for q in (2, 0, 4, 1, 5, 3, 6) if q < n] if n < 8 else np.random.default_rng(2).permutation(n).tolist()
            self.rods(t, end, False)
            self.lit("neon2", 12.10, T(0, Y, 0), s, self.gold, 1.1, step=.042, order=order, fade=end)
            for x, l, t0, wd in DROPS if self.show("neon2") else ():
                k = outc((t - t0) / .5) if t > t0 else 0
                if k > 0:
                    g.quad(self.drip, T(x * .80 * min(1, ww * s / 2.224), Y - .29 * s - l * k / 2 + .02, .004), wd, l * k, tuple(c * 1.05 for c in self.gold), end, depth=False)
            self.rods(t, end, True)

    def rods(self, t, end, front):
        """Steel rods fall one after the other: the outer two in front of the word, the others behind it, so it stays readable."""
        for x, z, t0, f in ((-1.10, .55, 12.50, True), (-.66, -.40, 12.42, False), (.02, -.40, 12.46, False), (.70, -.40, 12.52, False), (1.10, .55, 12.44, True)):
            now = t
            if f and self.L.get("strike"):  # the outer two wait for a second of their own
                now, t0 = self.sec, self.L["strike"] - (.12 if x < 0 else .06)
            if f == front and now > t0:
                self.g.quad(self.rod, self.T(x, -1.62 + mix(7.5, 0, oute((now - t0) / .34)), z), .20 if f else .24, 6.4, (.66, .63, .63), end, depth=False)

    # ---------------------------------------------------------------- logo
    def logo(self, t, jit, lens):
        g, T, u = self.g, self.T, t - CUTS[3]
        s = (1. + .012 * u) * max(1., self.asp)
        g.begin(np.eye(4), np.diag([1 / s, self.asp / s, -.01, 1.]), (0, 0, 1), jit)
        w, h = A.fitted(self.mark_a, 1.24, .80)
        k, bl = outc(u / .36), (1 - ss(u / .42)) * .055
        y, pl = .10, ss(seg(u, .25, .8))
        g.quad(self.rad, T(0, y, 0), 3.4, 2.6, self.pale(.03, .95), .10 * pl, add=True, depth=False)
        g.quad(self.rad, T(0, y, 0), 2.4, 1.3, (.9, .74, .72), .09 * pl, add=True, depth=False)
        g.quad(self.mark, T(lens[0] * bl, y + lens[1] * bl * .6, 0), w * mix(.62, 1, k), h * mix(.16, 1, k), (1, .97, .96), cl(u / .08), gain=1.12, lod=2.6 * (1 - ss(u / .36)), depth=False)
        for p, a, z, low in (("tag", .34, .128, .0), ("touch", .56, .098, .19 if "tag" in self.word else 0.)):
            if self.show(p):
                tex, ww, hh, *_ = self.t[p]
                q, z = ss(seg(u, a, a + .38)), min(z, 1.72 / ww)
                g.quad(tex, T(lens[0] * .02 * (1 - q), y - .375 - max(0, h / 2 - .25) - low + lens[1] * .02 * (1 - q), 0), ww * z, hh * z, (.95, .90, .89), q, depth=False)

    # ---------------------------------------------------------------- one frame
    def picture(self, t, n=16, fps=30, shutter=.62, seed=0):
        """The film at second t of the layer. n: moments that are laid over each other; fast camera moves take more, rests take fewer."""
        cuts = [0., *self.L["cuts"], self.L["end"] - self.L["start"] + 1]
        k = next(j for j in range(5) if t < cuts[j + 1] - 1e-6 or j == 4)
        name, a, b, base = NAMES[k], cuts[k], cuts[k + 1], n
        fn = getattr(self, name)
        if name == "logo" and t > a + .9:
            n = max(6, base // 4)
        elif name == "phone" and t > .75:
            (e1, a1, *_), (e2, a2, *_) = (self.cam(u, float(self.warp(u)) if u > self.orbit else 0.) for u in (max(0, t - .01), t + .01))
            v = (np.linalg.norm(e2 - e1) + np.linalg.norm(a2 - a1) * 2) / np.linalg.norm(e1 - a1)
            n = int(cl(base * (.5 + 14 * v), base // 2, base * 1.5))
            if t > self.orbit and 5.62 < self.warp(t) < 6.12:  # words out of focus near the lens: too few points would show as copies
                n = base * 3
        low = lambda m, q: sum(((m // q ** e) % q) / q ** (e + 1) for e in range(12))
        for q in range(n):  # evenly spread points: one for time, two for the place inside the pixel, two on the lens
            u = cl(t + ((q + .5) / n - .5) * shutter / fps, a, b - 1e-5)
            own = float(self.warp(u)) if k else u
            if k:
                own = cl(own, CUTS[k - 1], CUTS[k] - 1e-5 if k < 4 else 1e9)
            self.sec, self.since, self.now = u, u - a, own
            self.slack = max(0., (u - a) - (own - CUTS[k - 1])) if k else 0.
            rr, th = math.sqrt(low(q + 1, 5)), 2 * math.pi * low(q + 1, 7)
            fn(own, (low(q + 1, 2) - .5, low(q + 1, 3) - .5), (rr * math.cos(th), rr * math.sin(th)))
            self.g.gather(q == 0, 1 / n)
        L = dict(LOOK[name])
        if name == "wall":
            c = ss(seg(float(self.warp(t)), 10.86, 10.98))
            L.update(bloom=tuple(mix(x, y, c) for x, y in zip(L["bloom"], LOOK["neon"]["bloom"])), bar=mix(1.7, .42, c), expo=1 + .9 * math.exp(-(t - a) * 22))
        return self.g.finish(seed=seed, **L)


def unit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v) + 1e-12)


# --- what the renderer and the checks ask of a scene -----------------------------------------------------------

_films = {}


def film(L, size, unit_, image):
    """The film of this layer at this size; one is kept, because building it takes seconds."""
    w, h = (int(round(v * unit_)) // 2 * 2 for v in size)
    key = hashlib.sha1(json.dumps([L, w, h], sort_keys=True, ensure_ascii=False).encode()).hexdigest(), id(getattr(image, "__self__", None))
    if key not in _films:
        while _films:
            _films.popitem()[1].g.close()
        _films[key] = Film(L, w, h, image)
    return _films[key]


def frame(L, t, size, unit=1.0, who=None, image=None, words=True, before=None, seed=0):
    F = film(L, size, unit, image)
    F.hidden = frozenset() if words is True else frozenset(q.get("part") for q in L["words"]) if words is False else frozenset(words)
    n = L.get("samples") or (24 if unit > .8 else 12 if unit > .4 else 8)
    px = F.picture(t, n, seed=seed)
    F.hidden = frozenset()
    h, w = (int(round(v * unit)) for v in size[::-1])
    return px if px.shape[:2] == (h, w) else np.pad(px, ((0, max(0, h - len(px))), (0, max(0, w - px.shape[1])), (0, 0)), "edge")


def last_picture(L, size, unit=1.0, who=None, image=None, words=True):
    return frame(L, max(0., L["end"] - L["start"] - 1 / 30), size, unit, None, image, words)


def person(L, px, unit, size): return None
def person_box(L, size): return None
def needs_before(L, t): return False
def needs_matte(L): return False
def stage(w, h): return B.stage(w, h)


def moving(q):
    """Names on the phone are parts of the app: the camera flies past them."""
    return q.get("part", "")[:-1] in ("item", "circle")


def at_rest(L, q):
    """The second at which a word stands still and can be read."""
    T_, w, (c0, c1, c2, c3) = L["end"] - L["start"], said(L), L["cuts"]
    p = q.get("part", "")
    end = {"glass": c1 - .34, "wall": c2 - .50, "neon": c3 - .16}.get(p[:-1], T_ - .3)
    if p in ("neon0", "neon1") and "neon2" in w:
        end = w["neon2"]["t"] - .12
    if p in ("wall0", "wall1") and "wall2" in w:
        end = w["wall2"]["t"] - .2
    return round(max(min(end, q["t"] + 1.0), min(q["t"] + .36, T_ - .1)), 2)


_nowhere = {}


def on_screen(L, q, size):
    """(box in frame pixels where a word stands while it is read, the same as if the camera did not travel between the words of a scene)."""
    p, box = q["part"], _measured(L, q, size, at_rest(L, q))
    beside = next((w for w in L["words"] if p[-1:] == "0" and w["part"] == p[:-1] + "1"), None)
    flat = _measured(L, q, size, at_rest(L, beside)) if beside else box  # the first two stand together once the second is there
    down = size[1] if p in ("wall2", "neon2") else 0  # and the third one lower
    return box, [v + down * (i % 2) for i, v in enumerate(flat)]


def _measured(L, q, size, t):
    """The box of a word at second t, from small pictures with and without it."""
    k = 270 / min(size)
    key = json.dumps([L, q["part"], size, t], sort_keys=True)
    if key not in _nowhere:
        F = film({**L, "logo": None}, size, k, lambda name: _blank())
        a = F.picture(t, 4).astype(int)
        F.hidden = frozenset([q["part"]])
        b = F.picture(t, 4).astype(int)
        F.hidden = frozenset()
        d = np.abs(a - b).max(2)
        ys, xs = np.where(d > max(24, .45 * np.percentile(d, 99.5)))
        _nowhere[key] = [float(v / k) for v in (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)] if len(ys) else [size[0] / 2 - 1, size[1] / 2 - 1, size[0] / 2 + 1, size[1] / 2 + 1]
    return _nowhere[key]


@functools.lru_cache(maxsize=1)
def _blank():
    return A.picture(np.zeros((8, 8, 4), np.uint8))


def word_at(L, q, t, size):
    S, b = B.stage(*size), on_screen(L, q, size)[0]
    return [(v - size[i % 2] / 2) / S["zoom"] + (S["lift"] if i % 2 else 0) for i, v in enumerate(b)]


def problems(L):
    """What is wrong with the layer's settings, in words."""
    if L["kind"] not in KINDS:
        return [f"unknown kind '{L['kind']}' (use {', '.join(KINDS)})"]
    out = [f"colors has no '{c}'" for c in COLOURS if c not in L["colors"]]
    if miss := [k for k in ("brand", "ui", "cuts", "items", "circles", "sections", "tiles", "outline", "hello", "note", "buttons") if k not in L]:
        return [*out, f"needs {', '.join(miss)}"]
    c, end = L["cuts"], L["end"] - L["start"]
    if len(c) != 4 or any(b - a < .5 for a, b in zip(c, c[1:])) or c[0] < 2.6 or end - c[3] < .8:
        out.append("cuts needs four seconds in order: the phone lasts at least 2.6 s, every other scene 0.5 s, the logo 0.8 s")
    if any(len(L[k]) != 2 for k in ("hello", "note", "buttons")) or not L["outline"]:
        out.append("hello, note and buttons are two texts each, outline is one to three words")
    seen = set()
    for i, q in enumerate(L["words"]):
        p = q.get("part", "")
        if miss := [a for a in ("text", "t", "part") if a not in q]:
            out.append(f"words.{i} has no {', '.join(miss)}")
        elif not str(q["text"]).strip():
            out.append(f"words.{i} is empty; use 'mfs set P {L['id']} words' with a shorter list to take a line out")
        elif p not in ("tag", "touch") and not (p[-1:].isdigit() and int(p[-1]) < PARTS.get(p[:-1], 0)):
            out.append(f"words.{i} has an unknown part '{p}' (use tag, touch, or {', '.join(f'{k}0..{n - 1}' for k, n in PARTS.items())})")
        elif p in seen:
            out.append(f"words.{i}: part '{p}' is there twice")
        seen.add(p)
    for k in ("item", "circle"):
        out += [f"part '{p}' has no entry in {k}s" for p in seen if p[:-1] == k and int(p[-1]) >= len(L[f"{k}s"])]
    return out


def assets(L):
    return [q["asset"] for q in [*L["items"], *L["circles"], *L["tiles"]] if q.get("asset")] + ([L["logo"]] if L.get("logo") else [])
