"""A film drawn from nothing for a poem, a song or a story that is told (style 21, layer type "poem"): places drawn as light, words that light up as they are said.

The layer (kind "film") is a list of "scenes", each with the second it begins and, where something happens in it, the second of that ("cue").
A scene is a fragment shader in shared-assets/scenes and a function here that says what moves in it. Lengths in the shaders are parts of an
upright picture's width, 0 at its foot; wider pictures see more to the sides and less above and below. A scene of one's own is written in the
layer itself ("scene": "own", "code": GLSL): see OWN.
"""
import functools
import hashlib
import json
import math

import cv2
import numpy as np
import skia

from mfs_core.paths import SCENES

from . import app3d_art as A
from . import brand_scenes as B

KINDS = ("film",)
COLOURS = ("ink", "main", "neon", "second")
CUTS = ("mix", "flash", "cut")
PLACES = {"top": .29, "middle": .47, "low": .75}  # middle of the words, from the top
GLYPH, GAP, PITCH = 400, .25, 1.02
MOST = 8  # words that can stand together

OWN = """A scene of one's own is GLSL 3.30 with `void main()` that writes `o`. It has: vec2 pix() (the place, 0 in the middle, x -.5 to .5 and y -.89 to .89 in an upright
picture), float t (seconds since the scene began), T (seconds since the film began), vec4 V (how far the scene is 0..1, how far its cue is 0..1, the last hit of the
music 1..0, seconds it lasts), sampler2D X, Y (its "pictures"), and the helpers of shared-assets/scenes/_street.glsl: n, fbm, h1, rot, B3, cap, brick, wood, lattice, dusk, night.
Colours are light: 1 is a lit wall, 3 and more glows."""

FULL = "#version 330 core\nvoid main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(p*2.-1.,0.,1.);}"
HEAD = "#version 330 core\nuniform vec3 view_;\n#define FC ((gl_FragCoord.xy*view_.x+view_.yz)/1080.)\n"
WORDS = """out vec4 o;uniform sampler2D A,X;uniform vec2 size;uniform float T,asp,neon,mid,high,shade;uniform vec3 ink,hot,cold;uniform vec4 box[8];uniform vec4 say[8];uniform int many;
float h1(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float pick(vec3 m,int i){int k=i%3;return k==0?m.r:k==1?m.g:m.b;}
/* say: how far a word is, how visible, 1 = read from the right, how dark it gets behind it */
void main(){vec2 u=gl_FragCoord.xy/size;vec3 c=texture(A,u).rgb;float any=0.;for(int i=0;i<many;i++)any=max(any,say[i].w);
 c*=1.-shade*any*exp(-pow((u.y-mid)/high,2.))*exp(-pow((u.x-.5)*1.7*max(asp/.5625,1.),2.));
 for(int i=0;i<many;i++){float p=say[i].x,a=say[i].y;if(p<=0.||a<=0.)continue;vec4 b=box[i];
  if(neon<.5){if(u.x<b.x||u.x>b.z||u.y<b.y||u.y>b.w)continue;float m=pick(texture(X,u).rgb,i),x=(u.x-b.x)/(b.z-b.x);if(say[i].z<.5)x=1.-x;float e=mix(1.10,-.40,p);
   c=mix(c,ink,m*smoothstep(e,e+.38,x)*a);c+=hot*1.25*m*exp(-pow((x-e-.19)/.16,2.))*step(p,.999)*a;}
  else{float g=pow(1.-p,2.)+.10*step(.93,h1(vec2(floor(T*14.),3.)));float row=floor(u.y*70.);vec2 v=u+vec2((h1(vec2(row,floor(T*30.)))-.5)*.22*g,0.);vec2 md=(b.xy+b.zw)*.5,z=(v-md)/(1.+.35*pow(1.-p,3.))+md;
   if(z.x<b.x-.04||z.x>b.z+.04||z.y<b.y||z.y>b.w)continue;float s=.006+.03*g;float r=pick(texture(X,z+vec2(s,0.)).rgb,i),q=pick(texture(X,z).rgb,i),l=pick(texture(X,z-vec2(s,0.)).rgb,i);
   c=mix(c,vec3(0.),max(max(r,q),l)*.75*a);c+=(hot*r+cold*l)*a;c=mix(c,vec3(2.6),q*a);}}
 o=vec4(c,1.);}"""
POST = """out vec4 o;uniform sampler2D A,G1,G2;uniform vec2 size;uniform float T,fade,flash,ca;
float h1(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
vec3 aces(vec3 x){return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}
void main(){vec2 u=gl_FragCoord.xy/size;vec2 s=(u-.5)*ca;vec3 c=vec3(texture(A,u+s).r,texture(A,u).g,texture(A,u-s).b);c+=texture(G1,u).rgb*.18+texture(G2,u).rgb*.22;
 vec2 v=(u-.5)*vec2(1.,1.15);c*=1.-.60*smoothstep(.28,.82,length(v));c+=flash*vec3(1.,.96,.92);c=aces(c*.98);c=pow(c,vec3(1./2.2));c=mix(c,c*c*(3.-2.*c),.35);
 c+=(h1(gl_FragCoord.xy+fract(T*13.7)*311.)-.5)*.030;o=vec4(c*fade,1.);}"""
MIX = """out vec4 o;uniform sampler2D A,B;uniform vec2 size;uniform float k;
void main(){vec2 u=gl_FragCoord.xy/size;vec2 c=vec2(.5,.55);float dj=fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5);vec3 a=vec3(0),b=vec3(0);float z=.10*sin(k*3.14159);
 for(int i=0;i<16;i++){float j=(float(i)+dj)/16.;a+=texture(A,c+(u-c)*(1.-z*j*k*1.4)).rgb;b+=texture(B,c+(u-c)*(1.-z*j*(1.-k))).rgb;}a/=16.;b/=16.;
 float l=dot(min(a,vec3(3.)),vec3(.3,.5,.2));float m=smoothstep(0.,1.,clamp(k*1.7-.7*(1.-clamp(l*.6,0.,1.)),0.,1.));m=mix(m,k,k);o=vec4(mix(a,b,m)*(1.+.4*sin(k*3.14159)),1.);}"""
OVER = "out vec4 o;uniform sampler2D A,B;uniform vec2 size;void main(){vec2 u=gl_FragCoord.xy/size;vec4 a=texture(A,u);o=vec4(mix(texture(B,u).rgb,a.rgb,a.a),1.);}"
BLUR = """out vec4 o;uniform sampler2D A;uniform vec2 d,size;uniform float th;
void main(){vec2 u=gl_FragCoord.xy/size;vec3 s=vec3(0);float w=0.;for(int i=-9;i<=9;i++){float k=exp(-float(i*i)/32.);vec3 c=min(texture(A,u+d*float(i)).rgb,vec3(12.));if(th>0.)c*=smoothstep(th,th*2.2,max(c.r,max(c.g,c.b)));s+=c*k;w+=k;}o=vec4(s/w,1.);}"""


def cl(x, a=0., b=1.): return a if x < a else b if x > b else x
def lin(t, a, b): return cl((t - a) / (b - a))
def ez(x): return x * x * (3 - 2 * x)
def go(t, a, b): return ez(lin(t, a, b))
def out(x): return 1 - (1 - cl(x)) ** 3
def mix(a, b, k): return a + (b - a) * k
def bell(t, at, w): return math.exp(-((t - at) / w) ** 2)


# --- what moves in each scene ------------------------------------------------------------------------------------
# s: seconds since the scene began, n: seconds it lasts, c: second of its cue (since it began), T: seconds of the film, q: its settings, h: hits of the music (since it began)

def alley(s, n, c, T, q, h):
    """An alley of old Baghdad at dusk: the camera comes down from the sky and walks in; at the cue the lanterns light."""
    k = go(s, .3, .87 * n)
    return {"t": T, "V": (mix(-1.2, 1.6, go(s, 0, 1.05 * n)) + .22 * s, mix(2.7, 1.62, k), mix(-.62, .03, k), mix(.16, 1, go(s, c, c + .75))), "K": (-90, .06 * math.sin(T * .3), .95, .10 * math.sin(T * .35)), "G": (1, 0, 0, 0)}


def alley_now(s, n, c, T, q, h):
    """The same alley as it is today: from the cue on, concrete, screens and neon run down it."""
    z, last = 3.2 + 2.6 * out((s - c + .03) / 1.4) + 1.15 * s, max((v for v in h if v <= s), default=-9)
    return {"t": T, "V": (z, 1.55, -.10, 1), "K": (z + mix(-1.5, 46, lin(s, c, c + 1.27) ** 2.2) if s >= c else -90, .05 * math.sin(T), .90, .05 * math.sin(T * .8)), "G": (1 + .35 * math.exp(-(s - last) * 6), 1, 0, 0)}


def shadows(s, n, c, T, q, h):
    """The shadows of an old man and a boy on a wall; at the cue the small one becomes the large one."""
    k = go(s, c - .1, c + .9)
    return {"t": T, "V": (mix(1.02, .47, k), mix(.56, 1.13, k), 1, go(s, 0, 1.05 * n))}


def doors(s, n, c, T, q, h):
    """Two doors side by side: one opens, a plate of food goes over to the other at the cue, and a thread of light stays between them."""
    f = max(.6, n / 6.35)
    k, a, b = go(s, c, c + 2.05 * f), go(s, c - .7 * f, c), go(s, c + 2.05 * f, c + 2.8 * f)
    x = mix(-.8, .8, k)
    return {"t": T, "V": (.8, out((s - .45 * f) / (1.2 * f)), out((s - c - 1.3 * f) / (1.1 * f)), mix(-4.75, -4.15, go(s, 0, 1.03 * n))),
            "K": (x, 1.02 + .62 * math.sin(k * math.pi), mix(.75, -.55, a) + b, 1 if c - .75 * f < s < c + 3 * f else 0), "G": (99, 1, -9 if s < c else 9 if k >= 1 else x, -.14)}


def home(s, n, c, T, q, h):
    """One door in cold concrete: at the cue it opens, warm light comes out and the old bricks come back round it. A good ending."""
    f = max(.6, (n - c) / 2.45)
    return {"t": T, "V": (0, go(s, c, c + 1.35 * f), 0, mix(-3.9, -3.15, go(s, 0, 1.03 * n))), "K": (0, .115, -.17, 1), "G": (mix(-.6, 6.5, lin(s, c + .15 * f, c + 1.85 * f) ** 1.5), mix(.25, 1.25, go(s, c - .15, c + 1.35 * f)), -9, -.05)}


def chair(s, n, c, T, q, h):
    """An empty chair, a walking stick, a glass of tea, prayer beads. With "money": true notes rain from the cue on, and with "cover": true one fills the picture at the end."""
    m = bool(q.get("money"))
    return {"t": T, "V": (mix(-.42, .30, go(s, -.6, 1.04 * n)), mix(3.05, 2.35, go(s, 0, .97 * n)), mix(1.05, .72, go(s, c, c + 2.4)) if m else 1.05, s - c if m else -99),
            "K": (lin(s, n - .5, n) if q.get("cover") else 0, go(s, c + .35, c + 2.4) if m else 0, 0, 0), "G": (mix(0, .16, go(s, .48 * n, .85 * n)), 0, 0, 0)}


SPOTS = ((-.36, .58), (.37, .42), (-.40, .12), (.39, -.08), (-.30, .74), (.33, .70), (-.41, -.22), (.40, .20), (-.38, .36), (.28, .58), (.41, -.30), (-.42, .0), (.36, .05), (-.34, .52))


def cloth(s, n, c, T, q, h):
    """Cloth in the wind in front of a dark hall. With "cameras" (true unless said otherwise) they flash round it on the hits of the music. Nobody is shown."""
    lens = q.get("cameras", True)
    when = [v for v in h if v >= c - .05] or [c + .37 * i for i in range(int(max(0, n - c) / .37) + 1)]
    f = []
    for i, (x, y) in enumerate(SPOTS):
        a = min((s - v for j, v in enumerate(when) if j % 14 == i and v <= s), default=None)
        f.append((x, y, (0 if a is None else 1.25 * math.exp(-a * 7)) + .001, lin(s, .15 + i * .1, .55 + i * .1)) if lens else (x, y, 0, 0))
    return {"t": T, "V": (1, 1, 0, 0), "C": f}


def workshop(s, n, c, T, q, h):
    """A carpenter at the bench in front of a bright window. With "tags" (true unless said otherwise) price tags with an arrow and no price hang there."""
    return {"t": T, "V": (go(s, 0, n), 1, 0, 0)}


def river(s, n, c, T, q, h):
    """The Tigris at sunset, palms and a boat that crosses."""
    return {"zoom": .9 + s * .10, "V": (mix(.40, .16, s / max(n, 4.4)), .56, .40, 1), "W": (0, 0, 0, 0)}


def river_gold(s, n, c, T, q, h):
    """The river close by, gliding over water that glitters."""
    return {"zoom": .4 + s * .14, "V": (0, 0, 1, 0), "W": (0, 0, 0, 0)}


def tablet(s, n, c, T, q, h):
    """A clay tablet under a lamp that circles: a heart is drawn into it, from the cue on writing is pressed in."""
    f = max(.6, n / 5.9)
    return {"V": (1.06 * go(s, .25 * f, max(.6, c)), out((s - c + .3 * f) / (2.4 * f)), .5 * bell(s, c + .3, .35) + .7 * bell(s, n - 1, .35), 0), "W": (0, 0, 0, 0)}


def deep(s, n, c, T, q, h):
    """Dark water; at the cue it parts along a line of light into sky and sea."""
    return {"op": out((s - c) / 1.2), "V": (go(s, c - .45, c + .05), 0, 0, 0), "W": (0, 0, 0, 0)}


def star(s, n, c, T, q, h):
    """An eight-pointed golden star turns over lapis lazuli."""
    k = out(s / 1.35)
    return {"V": (mix(.55, 1, k) + .012 * s, (1 - k) * -1.1 + s * .035, 1.6 - s * 2.3 / max(n, 3), go(s, .05, 1.15)), "W": (0, 0, 0, 0)}


def ziggurat(s, n, c, T, q, h):
    """The ziggurat of Ur in the last light, the camera rises."""
    return {"V": (go(s, -.15, n + .7), 0, 0, 0)}


def gate(s, n, c, T, q, h):
    """The Ishtar gate at night: the camera goes through it, and what comes next is already seen behind."""
    x = lin(s, 0, n)
    return {"V": (x * .35 + .65 * x ** 3, 0, 0, 0)}


def _candles():
    r, out_ = np.random.default_rng(4711), []
    for i in range(30):
        d = ((i + .5) / 30) ** 1.25
        out_.append(((r.random() - .5) * 1.02, .815 - .70 * d + (r.random() - .5) * .02, .0045 + .040 * d, .3 + 2.6 * (1 - d) * r.random() + 1.1 * d, r.random() * 6.28))
    return out_


CANDLES = _candles()


def city(s, n, c, T, q, h):
    """Baghdad by the river at night: domes, minarets, lit windows. With "candles" (true unless said otherwise) they are set on the water from the cue on."""
    lit = q.get("candles", True)
    return {"V": (go(s, 0, n), 0, 0, 0), "W": (0, 0, 0, 0), "C": [(x + .012 * math.sin(s * .5 + p), y + .003 * math.sin(s * 1.3 + p), z, go(s - c, at - .2, at + .6) if lit else 0) for x, y, z, at, p in CANDLES]}


def own(s, n, c, T, q, h):
    last = max((v for v in h if v <= s), default=-9)
    return {"t": s, "V": (cl(s / max(n, .1)), go(s, c, c + 1), math.exp(-(s - last) * 6), n)}


# name: (what moves, helpers, pictures {sampler: file}, where words are best, how they look, cue when none is given (part of the scene), Arabic name)
SCENES_ = {
    "alley": (alley, "_street", {}, "top", "ink", .58, "دربونة بغدادية"), "alley_now": (alley_now, "_street", {}, "top", "neon", 0., "الدربونة هسه"),
    "shadows": (shadows, "_street", {"X": "people"}, "top", "ink", .6, "ظل الشايب والولد"), "doors": (doors, "_street", {}, "top", "ink", .42, "بابين وصحن"),
    "chair": (chair, "_street", {"Y": "note"}, "top", "ink", .6, "كرسي الشايب"), "cloth": (cloth, "_street", {}, "low", "neon", .1, "قماش وفلاشات"),
    "workshop": (workshop, "_street", {}, "low", "ink", .0, "ورشة نجار"), "home": (home, "_street", {}, "top", "ink", .14, "باب البيت"),
    "river": (river, "_water", {"Y": "groves", "L": "boat"}, "top", "ink", .0, "دجلة والغروب"), "river_gold": (river_gold, "_water", {"Y": "groves"}, "top", "ink", .0, "ماي يتلألأ"),
    "tablet": (tablet, "_water", {"X": "tablet"}, "low", "ink", .5, "لوح طين"), "deep": (deep, "_water", {}, "top", "ink", .4, "بحر وسما"),
    "star": (star, "_water", {}, "low", "ink", .0, "نجمة ذهبية"), "ziggurat": (ziggurat, "_water", {}, "low", "ink", .0, "زقورة أور"),
    "gate": (gate, "_water", {}, "low", "ink", .0, "بوابة عشتار"), "city": (city, "_water", {"Y": "baghdad", "L": "lights"}, "top", "ink", .15, "بغداد بالليل"),
    "own": (own, "_street", {}, "top", "ink", .5, "مشهد خاص"),
}


SAME = {"alley_now": "alley", "home": "doors"}  # drawn by the code of another scene


@functools.lru_cache(maxsize=32)
def _code(name):
    return (SCENES / f"{name}.glsl").read_text(encoding="utf-8")


@functools.lru_cache(maxsize=16)
def _drawn(name):
    """A drawn picture: every colour channel is a shape of its own."""
    px = cv2.cvtColor(cv2.imread(str(SCENES / f"{name}.png")), cv2.COLOR_BGR2RGB)
    px[0], px[-1], px[:, 0], px[:, -1] = 0, 0, 0, 0  # nothing runs on beyond the edge of the drawing
    return np.dstack([px, np.full(px.shape[:2], 255, np.uint8)])


# --- the carpenter, drawn anew for every picture -----------------------------------------------------------------

def _solo(size, k, draw):
    s = skia.Surface.MakeRaster(skia.ImageInfo.Make(int(size[0] * k), int(size[1] * k), skia.kAlpha_8_ColorType, skia.kPremul_AlphaType))
    c = s.getCanvas()
    c.clear(0)
    c.scale(k, k)
    draw(c)
    return np.array(s.makeImageSnapshot().toarray(colorType=skia.kAlpha_8_ColorType)).reshape(int(size[1] * k), int(size[0] * k))


def carpenter(t, k=1., tags=True):
    """Red: the man and his plane. Green: bench, old door, planks. Blue: shavings and price tags."""
    pen, line = skia.Paint(AntiAlias=True), lambda w: skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=w, StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)
    cyc = t / 1.45 * 2 * math.pi
    p, by = .5 - .5 * math.cos(cyc), 1196
    px, push = 520 + 215 * p, math.sin(cyc) > 0
    box = lambda c, x, y, w, h: c.drawRect(skia.Rect.MakeXYWH(x, y, w, h), pen)

    def poly(c, ps, paint=pen):
        c.drawPath(skia.Path().addPoly([skia.Point(*q) for q in ps], True), paint)

    def limb(c, a, b, w0, w1):
        v = math.atan2(b[1] - a[1], b[0] - a[0])
        s, o = math.sin(v), math.cos(v)
        poly(c, [(a[0] - s * w0, a[1] + o * w0), (b[0] - s * w1, b[1] + o * w1), (b[0] + s * w1, b[1] - o * w1), (a[0] + s * w0, a[1] - o * w0)])
        c.drawCircle(*a, w0, pen)
        c.drawCircle(*b, w1, pen)

    def oval(c, x, y, rx, ry, turn=0., half=False):
        c.save()
        c.translate(x, y)
        c.rotate(math.degrees(turn))
        r = skia.Rect.MakeLTRB(-rx, -ry, rx, ry)
        c.drawArc(r, 180, 180, False, pen) if half else c.drawOval(r, pen)
        c.restore()

    def timber(c):
        for r in ((150, by + 34, 800, 46), (200, by + 80, 62, 560), (840, by + 80, 62, 560), (230, by + 330, 640, 34), (250, by, 640, 34)):
            box(c, *r)
        for i, (x, y, w) in enumerate(((4, 210, 74), (74, 330, 70), (138, 470, 54), (918, 250, 76), (1000, 150, 76))):
            c.save()
            c.translate(x + w / 2, 1760)
            c.rotate(math.degrees((1 if i < 3 else -1) * .0132 * (i + 1) * (.35 if i in (0, 4) else 1)))
            box(c, -w / 2, y - 1760, w, 1700)
            c.restore()

    def man(c):
        hip, sh = (352 + 14 * p, 1010), (404 + 62 * p, 690 + 14 * p)
        hd = (sh[0] + 34, sh[1] - 112)
        for a, b, w0, w1 in ((hip, (318, 1330), 58, 44), ((318, 1330), (300, 1700), 44, 32), ((hip[0] + 24, hip[1]), (430, 1330), 56, 42), ((430, 1330), (432, 1700), 42, 30)):
            limb(c, a, b, w0, w1)
        oval(c, 322, 1706, 62, 22)
        oval(c, 456, 1706, 62, 22)
        poly(c, [(hip[0] - 66, hip[1] + 40), (hip[0] - 72, hip[1] - 130), (sh[0] - 88, sh[1] + 30), (sh[0] - 52, sh[1] - 34), (sh[0] + 34, sh[1] - 40), (sh[0] + 62, sh[1] + 40), (hip[0] + 78, hip[1] - 90), (hip[0] + 82, hip[1] + 40)])
        limb(c, (sh[0] + 4, sh[1] - 20), (hd[0] - 6, hd[1] + 30), 30, 27)
        oval(c, *hd, 50, 62, .22)
        poly(c, [(hd[0] + 40, hd[1] - 6), (hd[0] + 66, hd[1] + 16), (hd[0] + 44, hd[1] + 26)])
        oval(c, hd[0] + 22, hd[1] + 48, 34, 30, .3)
        oval(c, hd[0] - 6, hd[1] - 36, 56, 34, .16, True)
        poly(c, [(hd[0] - 60, hd[1] - 42), (hd[0] + 50, hd[1] - 24), (hd[0] + 46, hd[1] - 12), (hd[0] - 58, hd[1] - 22)])
        for s, h in (((sh[0] - 14, sh[1] + 10), (px - 58, by - 66)), ((sh[0] + 22, sh[1] + 8), (px + 74, by - 74))):
            d = math.dist(s, h)
            ln, a = max(262, d / 2 + 6), math.atan2(h[1] - s[1], h[0] - s[0])
            e = math.acos(min(1, d / 2 / ln))
            el = (s[0] + math.cos(a + e) * ln, s[1] + math.sin(a + e) * ln)
            limb(c, s, el, 38, 28)
            limb(c, el, h, 28, 17)
            c.drawCircle(*h, 24, pen)
        box(c, px - 118, by - 46, 236, 46)
        poly(c, [(px - 90, by - 44), (px - 82, by - 96), (px - 48, by - 92), (px - 44, by - 44)])
        c.drawCircle(px + 76, by - 62, 22, pen)
        poly(c, [(px - 6, by - 44), (px - 34, by - 104), (px - 20, by - 108), (px + 16, by - 44)])

    def curls(c):
        R = lambda i, j: (math.sin(i * 127.1 + j * 311.7) * 43758.5) % 1

        def curl(x, y, s, a, n):
            q = np.linspace(0, 1, 41)
            r = s * (1 - q * .72)
            c.drawPath(skia.Path().addPoly([skia.Point(float(u), float(v)) for u, v in zip(x + np.cos(a + q * n) * r, y + np.sin(a + q * n) * r * .8)], False), line(5))
        if push:
            curl(px + 24, by - 92 - 26 * math.sin(cyc), 20 + 34 * p, 1.6 - p * 3, 9)
        for i in range(26):
            a = t - (i // 3 * 1.45 + .55 + .1 * (i % 3) - 2.9)
            if a < 0:
                continue
            x0, vx, gy = 600 + 150 * R(i, 1), 70 + 190 * R(i, 2), 1690 + 40 * R(i, 5) if i % 2 else by - 14
            land = (250 + math.sqrt(62500 + 2080 * (gy - by + 90))) / 1040
            b = min(a, land)
            curl(x0 + vx * b, by - 90 - 250 * a + 520 * a * a if b < land else gy, 15 + 12 * R(i, 3), R(i, 4) * 6 if a > land else a * 7 + i, 8)
        if not tags:
            return
        away = skia.Paint(AntiAlias=True, BlendMode=skia.BlendMode.kClear)
        for x, y, s, r in ((112, 560, 1, .10), (962, 640, 1.08, -.08), (186, 830, .78, -.05)):
            c.save()
            c.translate(x, y)
            c.rotate(math.degrees(r + .06 * math.sin(t * 1.7 + x)))
            c.scale(s, s)
            c.drawLine(0, -70, 0, -8, line(4))
            poly(c, [(-62, 26), (-26, -10), (26, -10), (62, 26), (62, 150), (-62, 150)])
            c.drawCircle(0, 12, 9, away)
            poly(c, [(0, 40), (38, 82), (14, 82), (14, 122), (-14, 122), (-14, 82), (-38, 82)], away)  # it goes up; no price is invented
            c.restore()

    g = [_solo((1080, 1920), k, f) for f in (man, timber, curls)]
    for x in g:
        x[0], x[-1], x[:, 0], x[:, -1] = 0, 0, 0, 0
    return np.dstack([*g, np.full_like(g[0], 255)])


# --- words -------------------------------------------------------------------------------------------------------

@functools.lru_cache(maxsize=128)
def _glyphs(text, font):
    px, w, h, base, _ = A.line(text, font, GLYPH, 40)
    a = np.asarray(px)[..., 3]
    ys, xs = np.where(a > 40)
    ink = (0, 0, 1, 1) if not len(xs) else (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    return a, base * GLYPH, ink


def rtl(s): return any("\u0590" <= c <= "\u08ff" for c in s)


def groups(L):
    """Words that stand together: {group: [index, ..]}."""
    out_ = {}
    for i, q in enumerate(L["words"]):
        out_.setdefault(q.get("group", i), []).append(i)
    return out_


@functools.lru_cache(maxsize=256)
def _set(key, w, h):
    """Where the words of a group stand: [(left, top of the picture of the word, scale, ink box)] in pixels of the final picture."""
    words, place, size = json.loads(key)
    u, rows = min(w, h * .5625 * 1.35) / 1080, {}
    for i, (text, row, k, f) in enumerate(words):
        rows.setdefault(row, []).append((i, text, k, f))
    room, lines = min(.84 * w, 1.5 * h), []
    for r in sorted(rows):
        s = size * u * rows[r][0][2]
        for _ in range(2):
            k = s / GLYPH
            wide = [(_glyphs(t, f)[2][2] - _glyphs(t, f)[2][0]) * k for _, t, _, f in rows[r]]
            full = sum(wide) + GAP * s * (len(wide) - 1)
            if full <= room:
                break
            s *= room / full * .998
        lines.append((rows[r], s, wide, full))
    tall, out_, y = sum(s * PITCH for _, s, _, _ in lines), {}, 0
    y = (PLACES[place] if isinstance(place, str) else place) * h - tall / 2
    y = max(.05 * h, min(y, .862 * h - tall))
    for row, s, wide, full in lines:
        right = rtl(" ".join(t for _, t, _, _ in row))
        x = w / 2 + full / 2 if right else w / 2 - full / 2
        for (i, t, _, f), ww in zip(row, wide):
            a, base, ink = _glyphs(t, f)
            k = s / GLYPH
            left = (x - ww if right else x) - ink[0] * k
            top = y + s * .80 - base * k
            out_[i] = (left, top, k, (left + ink[0] * k, top + ink[1] * k, left + ink[2] * k, top + ink[3] * k), f)
            x += (-1 if right else 1) * (ww + GAP * s)
        y += s * PITCH
    return out_


def setting(L, ids, size):
    """{index of a word: where it stands}, for the words of one group."""
    q = [L["words"][i] for i in ids]
    key = json.dumps([[[v["text"], v.get("row", 0), v.get("scale", 1), L["small"] if v.get("thin") else L.get("bold", L["font"]) if q[0].get("look") == "neon" else L["font"]] for v in q], q[0].get("place", "top"), q[0].get("size", 200)], ensure_ascii=False)
    return {ids[j]: v for j, v in _set(key, *size).items()}


# --- the film ----------------------------------------------------------------------------------------------------

def timing(L, i):
    """(second scene i begins, seconds until the next one, second of its cue since it began)."""
    q, all_ = L["scenes"][i], L["scenes"]
    a = float(q["start"])
    n = (float(all_[i + 1]["start"]) if i + 1 < len(all_) else L["end"] - L["start"]) - a
    c = q.get("cue")
    return a, n, (float(c) - a if c is not None else SCENES_[q["scene"]][5] * n)


def scene_at(L, t):
    return max((i for i, q in enumerate(L["scenes"]) if t >= q["start"] or i == 0), default=0)


class Film:
    """One layer at one size, with everything it needs on the renderer."""

    def __init__(self, L, w, h, image, size):
        import moderngl
        from .gl import context
        self.gl, self.c = moderngl, context()
        self.L, self.w, self.h, self.image, self.size = L, w, h, image, tuple(size)
        self.progs, self.pics, self.sets = {}, {}, {}
        self.to = {k: self.target(w, h) for k in "abmx"}
        asp = w / h
        wide = 1. if asp <= .5625 else min(1.9, max(1., 1.12 * asp))  # how much of a scene is seen: its whole width in tall pictures, more to the sides in wide ones
        self.view = (wide * 1080 / w, 540 - wide * 540, 1080 * (.8889 + (.05 if asp > .6 else 0)) - wide / asp * 540)
        self.g1 = [self.target(270, max(2, round(270 / asp))) for _ in range(2)]
        self.g2 = [self.target(108, max(2, round(108 / asp))) for _ in range(2)]
        self.fine, self.hidden = max(.25, min(1, w / 1080 / wide)), frozenset()
        self.o = self.c.texture((w, h), 4)
        self.of = self.c.framebuffer([self.o])
        self.none = self.texture(np.zeros((2, 2, 4), np.uint8))

    def target(self, w, h):
        t = self.c.texture((w, h), 4, dtype="f2")
        t.repeat_x = t.repeat_y = False
        return t, self.c.framebuffer([t])

    def texture(self, px, old=None):
        px = np.ascontiguousarray(px[::-1])
        if old:
            old.write(px.tobytes())
        t = old or self.c.texture((px.shape[1], px.shape[0]), 4, px.tobytes())
        t.build_mipmaps()
        t.filter = self.gl.LINEAR_MIPMAP_LINEAR, self.gl.LINEAR
        t.repeat_x = t.repeat_y = False
        return t

    def draw(self, code, to, tex, **u):
        if code not in self.progs:
            p = self.c.program(vertex_shader=FULL, fragment_shader=HEAD + code)
            self.progs[code] = p, self.c.vertex_array(p, [])
        p, vao = self.progs[code]
        to.use()
        self.c.viewport = (0, 0, *to.size)
        for i, (k, t) in enumerate(tex.items()):
            t.use(i)
            if k in p:
                p[k].value = i
        for k, v in {"view_": self.view, "size": tuple(map(float, to.size)), **u}.items():
            if k in p:
                p[k].value = v
        vao.render(self.gl.TRIANGLES, vertices=3)

    def picture_of(self, name):
        if name not in self.pics:
            self.pics[name] = self.texture(_drawn(name))
        return self.pics[name]

    def scene(self, i, T, to):
        q = self.L["scenes"][i]
        move, common, pics, *_ = SCENES_[q["scene"]]
        a, n, c = timing(self.L, i)
        tex = {"X": self.none, "Y": self.none, "L": self.none, **{k: self.picture_of(v) for k, v in pics.items()}}
        if q["scene"] == "workshop":
            self.pics["shop"] = tex["X"] = self.texture(carpenter(T - a, self.fine, q.get("tags", True)), self.pics.get("shop"))
        for k, name in zip("XY", q.get("pictures", [])):
            if ("own", name) not in self.pics:
                self.pics["own", name] = self.texture(self.image(name).toarray(colorType=skia.kRGBA_8888_ColorType))
            tex[k] = self.pics["own", name]
        u = {"t": T - a + .35, "T": T, "V": (0, 0, 0, 0), "K": (0, 0, 0, 0), "G": (0, 0, 0, 0), **move(T - a, n, c, T, q, [v - a for v in self.L.get("hits", [])])}
        code = _code(common) + (q["code"] if q["scene"] == "own" else _code(SAME.get(q["scene"], q["scene"])))
        if q["scene"] == "gate":
            self.draw(code, self.to["x"][1], tex, **u)
            under = i + 1 if i + 1 < len(self.L["scenes"]) and self.L["scenes"][i + 1]["scene"] != "gate" else None
            if "behind" not in self.to:
                self.to["behind"] = self.target(self.w, self.h)
            keep = self.to["behind"]
            if under is None:
                self.draw("out vec4 o;void main(){o=vec4(.02,.03,.08,1.);}", keep[1], {})
            else:
                self.scene(under, T, keep[1])
            self.draw(OVER, to, {"A": self.to["x"][0], "B": keep[0]})
        else:
            self.draw(code, to, tex, **u)

    def words(self, T, now):
        L, W, H, k = self.L, *self.size, self.w / self.size[0]
        for g, ids in groups(L).items():
            up = [i for i in ids if L["words"][i]["t"] <= T < L["words"][i].get("end", L["end"] - L["start"])]
            if not up:
                continue
            at = setting(L, ids, self.size)
            if g not in self.sets:
                px = np.zeros((self.h, self.w, 4), np.uint8)
                for j, i in enumerate(ids):
                    left, top, z, _, f = at[i]
                    a = _glyphs(L["words"][i]["text"], f)[0]
                    m = np.float32([[z * k, 0, left * k], [0, z * k, top * k]])
                    if z * k < .5:  # shrunk in one go it would break up
                        d = 2 ** int(-math.log2(z * k))
                        a, m = cv2.resize(a, (a.shape[1] // d, a.shape[0] // d), interpolation=cv2.INTER_AREA), m * [[d, 1, 1], [1, d, 1]]
                    got = cv2.warpAffine(a, m.astype(np.float32), (self.w, self.h), flags=cv2.INTER_LINEAR)
                    px[..., j % 3] = np.maximum(px[..., j % 3], got)
                self.sets[g] = self.texture(px)
            first, box, say = L["words"][ids[0]], [], []
            neon = first.get("look", "ink") == "neon"
            for i in ids:
                q, b = L["words"][i], at[i][3]
                end, fade = q.get("end", 1e9), .15 if neon else .4
                box.append(((b[0] - 6) / W, 1 - (b[3] + 6) / H, (b[2] + 6) / W, 1 - (b[1] - 6) / H))
                far, seen = lin(T, q["t"], q["t"] + .3) if neon else go(T, q["t"], q["t"] + q.get("in", .75)), 1 - go(T, end - fade, end)
                say.append((0. if i in self.hidden else far, seen, 1. if rtl(q["text"]) else 0., min(1., far * 1.5) * seen))
            top, foot = min(b[1] for b in box), max(b[3] for b in box)
            pad = [(0., 0., 0., 0.)] * (MOST - len(ids))
            lit = lambda c, s: tuple(float(s * v) for v in A.rgb(L["colors"][c]) ** 2.2)
            spare = "b" if now is self.to["a"] else "a"
            self.draw(WORDS, self.to[spare][1], {"A": now[0], "X": self.sets[g]}, T=T, asp=self.w / self.h, neon=float(neon), mid=(top + foot) / 2, high=max(.06, (foot - top) * .62), shade=first.get("shade", .8),
                      ink=lit("ink", 2.6), hot=lit("neon", 2.2) if neon else lit("main", 3.4), cold=lit("second", 2.2), box=box + pad, say=say + pad, many=len(ids))
            now = self.to[spare]
        return now

    def picture(self, T, seed=0):
        L = self.L
        i = scene_at(L, T)
        q = L["scenes"][i]
        a, _, _ = timing(L, i)
        length = q.get("mix", .65)
        cut = q.get("cut", "mix") if i else "cut"
        if i and L["scenes"][i - 1]["scene"] == "gate":
            cut = "cut"
        now = self.to["a"]
        self.scene(i, T, now[1])
        if cut == "mix" and T < a + length:
            self.scene(i - 1, T, self.to["b"][1])
            self.draw(MIX, self.to["m"][1], {"A": self.to["b"][0], "B": self.to["a"][0]}, k=lin(T, a, a + length))
            now = self.to["m"]
        now = self.words(T, now)
        (p, pf), (r, rf), (s, sf), (v, vf) = *self.g1, *self.g2
        self.draw(BLUR, pf, {"A": now[0]}, d=(1 / 270, 0.), th=.75)
        self.draw(BLUR, rf, {"A": p}, d=(0., 1 / p.size[1]), th=0.)
        self.draw(BLUR, sf, {"A": r}, d=(1 / 108, 0.), th=0.)
        self.draw(BLUR, vf, {"A": s}, d=(0., 1 / s.size[1]), th=0.)
        last = max((x["start"] for j, x in enumerate(L["scenes"]) if j and x.get("cut") == "flash" and x["start"] <= T), default=None)
        hit = math.exp(-(T - last) * 9) if last is not None else 0.
        end = L["end"] - L["start"]
        self.draw(POST, self.of, {"A": now[0], "G1": r, "G2": v}, T=T, flash=1.1 * hit, ca=.012 * hit + (.0022 if q["scene"] == "alley_now" else 0.), fade=ez(lin(T, -.4, .25)) * (1 - go(T, end - L.get("fade", .55), end - .02)))
        return np.frombuffer(self.of.read(components=3, alignment=1), np.uint8).reshape(self.h, self.w, 3)[::-1]

    def close(self):
        self.c.release()


# --- what the renderer and the checks ask of a scene -----------------------------------------------------------

_films = {}


def film(L, size, unit, image):
    w, h = (int(round(v * unit)) // 2 * 2 for v in size)
    key = hashlib.sha1(json.dumps([L, w, h], sort_keys=True, ensure_ascii=False).encode()).hexdigest(), id(getattr(image, "__self__", None))
    if key not in _films:
        while _films:
            _films.popitem()[1].close()
        _films[key] = Film(L, w, h, image, size)
    return _films[key]


def frame(L, t, size, unit=1.0, who=None, image=None, words=True, before=None, seed=0):
    F = film(L, size, unit, image)
    F.hidden = frozenset() if words is True else frozenset(range(len(L["words"]))) if words is False else frozenset(words)
    with F.c:  # style 22 draws its things in a context of its own
        px = F.picture(t, seed)
    h, w = (int(round(v * unit)) for v in size[::-1])
    return px if px.shape[:2] == (h, w) else np.pad(px, ((0, max(0, h - len(px))), (0, max(0, w - px.shape[1])), (0, 0)), "edge")


def last_picture(L, size, unit=1.0, who=None, image=None, words=True):
    return frame(L, max(0., L["end"] - L["start"] - 1 / 30), size, unit, None, image, words)


def person(L, px, unit, size): return None
def person_box(L, size): return None
def needs_before(L, t): return False
def needs_matte(L): return False
def stage(w, h): return B.stage(w, h)
def moving(q): return False


def at_rest(L, q):
    """The second at which a word is lit and can be read."""
    return round(max(min(q["t"] + 1.0, q.get("end", 1e9) - .45, L["end"] - L["start"] - .7), min(q["t"] + .4, L["end"] - L["start"] - .1)), 2)


def on_screen(L, q, size):
    i = next(i for i, w in enumerate(L["words"]) if w is q or w == q)
    ids = next(v for v in groups(L).values() if i in v)
    box = list(setting(L, ids, tuple(size))[i][3])
    return box, box


def word_at(L, q, t, size):
    S, b = B.stage(*size), on_screen(L, q, size)[0]
    return [(v - size[i % 2] / 2) / S["zoom"] + (S["lift"] if i % 2 else 0) for i, v in enumerate(b)]


def problems(L):
    """What is wrong with the layer's settings, in words."""
    if L["kind"] not in KINDS:
        return [f"unknown kind '{L['kind']}' (use {', '.join(KINDS)})"]
    out_ = [f"colors has no '{c}'" for c in COLOURS if c not in L["colors"]]
    if not L.get("scenes"):
        return [*out_, "needs scenes, a list of {\"scene\", \"start\"}"]
    before, end = -1., L["end"] - L["start"]
    for i, q in enumerate(L["scenes"]):
        if q.get("scene") not in SCENES_:
            out_.append(f"scenes.{i}: unknown scene '{q.get('scene')}' (use {', '.join(SCENES_)})")
            continue
        if not isinstance(q.get("start"), (int, float)) or q["start"] < before + .5 or q["start"] >= end - .3 or (i == 0 and q["start"] != 0):
            out_.append(f"scenes.{i} ({q['scene']}): start {q.get('start')} is not in order; the first scene starts at 0, each lasts at least half a second")
        else:
            before = q["start"]
        if q.get("cut", "mix") not in CUTS:
            out_.append(f"scenes.{i}: unknown cut '{q['cut']}' (use {', '.join(CUTS)})")
        if q["scene"] == "own" and "void main" not in str(q.get("code", "")):
            out_.append(f"scenes.{i}: a scene of your own needs its GLSL in \"code\"")
    for i, q in enumerate(L["words"]):
        if miss := [a for a in ("text", "t") if a not in q]:
            out_.append(f"words.{i} has no {', '.join(miss)}")
        elif not str(q["text"]).strip():
            out_.append(f"words.{i} is empty; use 'mfs set P {L['id']} words' with a shorter list to take a line out")
        elif q.get("place", "top") not in PLACES and not isinstance(q.get("place"), (int, float)):
            out_.append(f"words.{i}: unknown place '{q['place']}' (use {', '.join(PLACES)}, or a part of the height such as 0.4)")
        elif q.get("look", "ink") not in ("ink", "neon"):
            out_.append(f"words.{i}: unknown look '{q['look']}' (use ink or neon)")
    out_ += [f"more than {MOST} words stand together in group {g}" for g, ids in groups(L).items() if len(ids) > MOST]
    return out_


def assets(L):
    return [n for q in L["scenes"] for n in q.get("pictures", [])]
