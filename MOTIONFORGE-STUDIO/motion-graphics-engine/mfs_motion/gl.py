"""A small 3D renderer that runs on the processor (OpenGL without a screen): textured planes, solid meshes, true motion and lens blur, glow, a bent lens."""
import math
import multiprocessing
import os

import numpy as np

from mfs_core.errors import StudioError

# the drawing library counts its own threads: one for each of the studio's worker processes, all of them for a single picture
os.environ.setdefault("LP_NUM_THREADS", "1" if multiprocessing.parent_process() else str(min(8, os.cpu_count() or 1)))
import moderngl  # noqa: E402

VS = """#version 330
in vec3 p; in vec3 n; in vec2 uv; uniform mat4 PV, M; out vec3 wp, wn; out vec2 t;
void main(){ vec4 w = M*vec4(p,1.); wp=w.xyz; wn=mat3(M)*n; t=uv; gl_Position=PV*w; }"""
FULL = """#version 330
out vec2 t; void main(){ t=vec2((gl_VertexID<<1)&2, gl_VertexID&2); gl_Position=vec4(t*2.-1.,0.,1.); }"""
QUAD = """#version 330
in vec3 wp, wn; in vec2 t; uniform sampler2D tex; uniform vec4 tint; uniform float gain, cut, lod, side; uniform vec4 win; out vec4 o;
void main(){ vec2 q=win.xy+t*win.zw; vec4 c = lod>0. ? textureLod(tex,q,lod) : texture(tex,q);
 if(cut>0.){ if(c.a<cut) discard; c.rgb/=max(c.a,.01); c.a=1.; }
 vec3 l=pow(c.a>0.?c.rgb/max(c.a,1e-3):vec3(0),vec3(2.2));
 if(side>0.) l=vec3(1.);
 o=vec4(l*tint.rgb*gain*c.a*tint.a, c.a*tint.a); }"""
METAL = """#version 330
in vec3 wp, wn; in vec2 t; uniform vec3 eye, color; uniform float gloss, rim; uniform vec3 rimc; out vec4 o;
float box(vec3 r, vec3 d, float w){ return smoothstep(1.-w,1.-w*.35,dot(r,normalize(d))); }
void main(){ vec3 n=normalize(wn), v=normalize(eye-wp); if(dot(n,v)<0.) n=-n; vec3 r=reflect(-v,n);
 float e=.10+.9*box(r,vec3(-.5,.9,.7),.28)+.75*box(r,vec3(.9,.15,.5),.2)+.5*box(r,vec3(-1.,-.1,.25),.12)+.25*max(0.,r.y);
 float d=.12+.5*max(0.,dot(n,normalize(vec3(-.3,.7,.8))));
 float f=pow(1.-max(dot(n,v),0.),3.);
 o=vec4(color*(d*(1.-gloss)+e*gloss)+rimc*f*rim,1.); }"""


def persp(fov, asp, a=.05, b=200.):
    f = 1 / math.tan(math.radians(fov) / 2)
    return np.array([[f / asp, 0, 0, 0], [0, f, 0, 0], [0, 0, (a + b) / (a - b), 2 * a * b / (a - b)], [0, 0, -1, 0]], float)


def norm(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v) + 1e-12)


def look(eye, at, up, roll=0.0):
    z = norm(np.subtract(eye, at))
    x = norm(np.cross(up, z))
    y = np.cross(z, x)
    c, s = math.cos(roll), math.sin(roll)
    x, y = c * x + s * y, c * y - s * x
    m = np.eye(4)
    m[0, :3], m[1, :3], m[2, :3] = x, y, z
    m[:3, 3] = -m[:3, :3] @ np.asarray(eye, float)
    return m


def T(x=0., y=0., z=0.):
    m = np.eye(4); m[:3, 3] = x, y, z; return m


def SC(x, y=None, z=1.):
    return np.diag([x, x if y is None else y, z, 1.])


def R(axis, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    m = np.eye(4); i, j = {"x": (1, 2), "y": (2, 0), "z": (0, 1)}[axis]
    m[i, i] = m[j, j] = c; m[i, j] = -s; m[j, i] = s
    return m


def rounded(w, h, r, n=14):
    """Outline of a rounded rectangle with its normals."""
    p, q = [], []
    for cx, cy, a in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(n + 1):
            t = math.radians(a + 90 * i / n)
            p.append((cx + r * math.cos(t), cy + r * math.sin(t))); q.append((math.cos(t), math.sin(t)))
    return np.array(p), np.array(q)


def slab(w, h, r, t, edge, n=14):
    """A solid rounded plate with soft edges: vertices (position, normal, uv)."""
    p, q = rounded(w, h, r, n)
    prof = [(edge * (1 - math.cos(a)), t - edge + edge * math.sin(a), math.cos(a), math.sin(a)) for a in np.radians([90, 67, 45, 22, 0])]
    prof += [(i, -z, c, -s) for i, z, c, s in prof[::-1]]
    ring = [(np.c_[p - q * i, np.full(len(p), z)], np.c_[q * c, np.full(len(p), s)]) for i, z, c, s in prof]
    v = []
    m = len(p)
    for (a, na), (b, nb) in zip(ring, ring[1:]):
        for i in range(m):
            j = (i + 1) % m
            for pp, nn, k in ((a, na, i), (b, nb, i), (b, nb, j), (a, na, i), (b, nb, j), (a, na, j)):
                v.append((*pp[k], *nn[k], 0, 0))
    for (a, _), s in ((ring[0], 1), (ring[-1], -1)):
        for i in range(m):
            for k in (None, i, (i + 1) % m):
                v.append((*(a[k] if k is not None else (0, 0, a[0][2])), 0, 0, s, 0, 0))
    return np.array(v, "f4")


def context():
    for how in ({"backend": "egl"}, {}):  # Linux without a screen; then whatever the system offers
        try:
            return moderngl.create_context(standalone=True, **how)
        except Exception as e:
            why = e
    raise StudioError(f"No OpenGL to draw in 3D with ({why}). On Debian or Ubuntu: apt install libegl1 libgl1")


class Engine:
    def __init__(self, w, h, over=1.3):
        self.ow, self.oh = w, h  # drawn larger than shown: the lens enlarges the middle
        w, h = self.w, self.h = int(w * over) // 2 * 2, int(h * over) // 2 * 2
        c = self.c = context()
        self.quadp, self.metalp = c.program(vertex_shader=VS, fragment_shader=QUAD), c.program(vertex_shader=VS, fragment_shader=METAL)
        q = np.array([(x, y, 0, 0, 0, 1, x + .5, .5 - y) for x, y in ((-.5, -.5), (.5, -.5), (.5, .5), (-.5, -.5), (.5, .5), (-.5, .5))], "f4")
        self.qvao = self._vao(q, self.quadp)
        tex = lambda s: c.texture(s, 4, dtype="f2")
        self.col, self.acc = tex((w, h)), tex((w, h))
        self.fbo = c.framebuffer([self.col], c.depth_renderbuffer((w, h)))
        self.afbo = c.framebuffer([self.acc])
        self.empty = {}
        self.white = c.texture((1, 1), 4, b"\xff" * 4)
        self.add = self.prog("in vec2 t; uniform sampler2D tex; uniform float k; out vec4 o; void main(){ o=texture(tex,t)*k; }")
        self.blurp = self.prog("""in vec2 t; uniform sampler2D tex; uniform vec2 d; uniform float th; out vec4 o; void main(){ vec3 s=vec3(0); float w=0.;
 for(int i=-6;i<=6;i++){ float g=exp(-float(i*i)/12.); vec3 c=texture(tex,t+d*float(i)).rgb; if(th>0.) c=max(c-th,0.); s+=min(c,vec3(6))*g; w+=g; } o=vec4(s/w,1.); }""")
        self.glow, same = [], math.sqrt(1404 * 2496 / (w * h))  # as wide in the picture at every size
        for k in (4, 8, 16, 32):
            size = max(2, round(w * same / k)), max(2, round(h * same / k))
            a, b = tex(size), tex(size)
            for x in (a, b):
                x.repeat_x = x.repeat_y = False
            self.glow.append((a, c.framebuffer([a]), b, c.framebuffer([b])))
        self.col.repeat_x = self.col.repeat_y = self.acc.repeat_x = self.acc.repeat_y = False
        self.post = self.prog("""in vec2 t; uniform sampler2D tex,g0,g1,g2,g3; uniform float bar,ca,vig,seed,asp,expo,far; uniform vec4 bloom; uniform vec3 lift; out vec4 o;
 vec2 bend(vec2 p,float k){ vec2 q=(p-.5)*vec2(asp,1.); float r=dot(q,q); return .5+q*(1.+k*r)/(1.+k*far)/vec2(asp,1.); }
 vec3 get(vec2 u){ return texture(tex,u).rgb*step(0.,u.y)*step(u.y,1.)+bloom.x*texture(g0,u).rgb+bloom.y*texture(g1,u).rgb+bloom.z*texture(g2,u).rgb+bloom.w*texture(g3,u).rgb; }
 float h(vec2 p){ return fract(sin(dot(p,vec2(12.9898,78.233))+seed)*43758.5453); }
 void main(){ vec3 c=vec3(get(bend(t,bar+ca)).r,get(bend(t,bar)).g,get(bend(t,bar-ca)).b)*expo;
 vec2 q=(t-.5)*vec2(asp,1.)/max(asp,1.); c*=1.-vig*smoothstep(.12,.62,length(q)); c+=lift;
 vec3 e=c; vec3 k=vec3(.72); c=mix(c, k+(1.-k)*(1.-exp(-(c-k)/(1.-k))), step(k,c));
 c=pow(max(c,0.),vec3(1./2.2)); c+=(h(gl_FragCoord.xy)-.5)/255.*2.2; o=vec4(c,1.); }""")
        self.out = c.texture((self.ow, self.oh), 4)
        self.ofbo = c.framebuffer([self.out])

    def prog(self, frag):
        p = self.c.program(vertex_shader=FULL, fragment_shader="#version 330\n" + frag)
        self.empty[p] = self.c.vertex_array(p, [])
        return p

    def full(self, p, **u):
        i = 0
        for k, v in u.items():
            if k not in p:
                continue
            if isinstance(v, moderngl.Texture):
                v.use(i); p[k].value = i; i += 1
            elif isinstance(v, np.ndarray) and v.shape == (4, 4):
                p[k].write(v.T.astype("f4").tobytes())
            else:
                p[k].value = v
        self.empty[p].render(moderngl.TRIANGLES, vertices=3)

    def _vao(self, v, prog):
        names = [(n, s) for n, s in (("p", 3), ("n", 3), ("uv", 2))]
        fmt = " ".join(f"{s}f" if n in prog else f"{s * 4}x" for n, s in names)
        return self.c.vertex_array(prog, [(self.c.buffer(v.tobytes()), fmt, *[n for n, _ in names if n in prog])])

    def mesh(self, v):
        return self._vao(v, self.metalp)

    def texture(self, a):
        """RGBA uint8, premultiplied."""
        a = np.ascontiguousarray(a)
        t = self.c.texture((a.shape[1], a.shape[0]), 4, a.tobytes())
        t.build_mipmaps(); t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR); t.anisotropy = 8.
        t.repeat_x = t.repeat_y = False
        return t

    def empty_picture(self):
        """A texture with nothing on it."""
        if not hasattr(self, "none"):
            self.none = self.texture(np.zeros((2, 2, 4), np.uint8))
        return self.none

    def light(self, power, n=512):
        """A round pool of light that fades to nothing."""
        y, x = np.mgrid[0:n, 0:n].astype("f4") / (n - 1) * 2 - 1
        r = np.clip(np.hypot(x, y), 0, 1)
        a = (np.exp(-r * r * power * 1.6) - math.exp(-power * 1.6)).clip(0) / (1 - math.exp(-power * 1.6)) * (1 - r) ** .5
        t = self.c.texture((n, n), 4, np.dstack([a] * 4).astype("f2").tobytes(), dtype="f2")
        t.repeat_x = t.repeat_y = False
        return t

    # --- one sub-frame
    def begin(self, view, proj, eye=(0, 0, 1), jitter=(0, 0)):
        self.fbo.use(); self.c.viewport = (0, 0, self.w, self.h); self.fbo.clear(0, 0, 0, 1, 1.)
        j = np.eye(4); j[0, 3], j[1, 3] = 2 * jitter[0] / self.w, 2 * jitter[1] / self.h
        # a shift in clip space moves the picture by part of a pixel
        self.PV, self.eye = j @ proj @ view, tuple(float(x) for x in eye)
        self.c.disable(moderngl.CULL_FACE)

    def quad(self, tex, M, w, h, tint=(1, 1, 1), a=1., gain=1., cut=0., add=False, depth=True, write=None, lod=0., win=(0, 0, 1, 1), side=False):
        c, p = self.c, self.quadp
        if a <= .002:
            return
        solid = cut > 0
        c.enable(moderngl.DEPTH_TEST) if depth else c.disable(moderngl.DEPTH_TEST)
        self.fbo.depth_mask = solid if write is None else write
        c.enable(moderngl.BLEND); c.blend_func = (moderngl.ONE, moderngl.ONE if add else moderngl.ONE_MINUS_SRC_ALPHA)
        (tex or self.white).use(0)
        p["PV"].write(self.PV.T.astype("f4").tobytes()); p["M"].write((M @ SC(w, h)).T.astype("f4").tobytes())
        for k, v in (("tint", (*tint, a)), ("gain", gain), ("cut", cut), ("lod", lod), ("win", win), ("side", 1. if side else 0.)):
            p[k].value = v
        self.qvao.render(moderngl.TRIANGLES)
        self.fbo.depth_mask = True

    def solid(self, vao, M, color, gloss=.7, rim=0., rimc=(1, .1, .1)):
        c, p = self.c, self.metalp
        c.enable(moderngl.DEPTH_TEST); c.disable(moderngl.BLEND)
        p["PV"].write(self.PV.T.astype("f4").tobytes()); p["M"].write(M.T.astype("f4").tobytes())
        for k, v in (("eye", self.eye), ("color", color), ("gloss", gloss), ("rim", rim), ("rimc", rimc)):
            if k in p:
                p[k].value = v
        vao.render(moderngl.TRIANGLES)

    def gather(self, first, k):
        self.afbo.use(); self.c.disable(moderngl.DEPTH_TEST)
        if first:
            self.afbo.clear(0, 0, 0, 0)
        self.c.enable(moderngl.BLEND); self.c.blend_func = moderngl.ONE, moderngl.ONE
        self.full(self.add, tex=self.col, k=k)
        self.c.disable(moderngl.BLEND)

    def finish(self, bar=0., ca=.01, vig=.3, bloom=(.25, .3, .35, .4), th=.0, expo=1., lift=(0, 0, 0), seed=0.):
        """The picture as the lens shows it. bar: how far it bends, the same enlargement of the middle in every shape of picture."""
        far = .2545 * ((self.w / self.h) ** 2 + 1)  # the corner's distance from the middle, squared
        bar, ca = bar * min(1, .335 / far), ca * min(1, .335 / far)
        src = self.acc
        for i, (a, fa, b, fb) in enumerate(self.glow):
            fb.use(); self.c.viewport = (0, 0, *b.size)
            self.full(self.blurp, tex=src, d=(.55 / src.size[0] * (2 if i == 0 else 1), 0.), th=th if i == 0 else 0.)
            fa.use(); self.full(self.blurp, tex=b, d=(0., 1. / b.size[1]), th=0.)
            src = a
        self.ofbo.use(); self.c.viewport = (0, 0, self.ow, self.oh)
        self.full(self.post, tex=self.acc, g0=self.glow[0][0], g1=self.glow[1][0], g2=self.glow[2][0], g3=self.glow[3][0], bar=bar, ca=ca, vig=vig,
                  seed=float(seed % 97), asp=self.w / self.h, far=far, expo=expo, bloom=tuple(bloom), lift=tuple(lift))
        return np.frombuffer(self.ofbo.read(components=3, alignment=1), np.uint8).reshape(self.oh, self.ow, 3)[::-1]

    def close(self):
        self.c.release()
