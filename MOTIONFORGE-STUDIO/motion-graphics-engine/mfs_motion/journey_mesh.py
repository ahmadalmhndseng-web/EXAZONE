"""Solid shapes for style 23: every shape is (points, normals, triangles), and a Heap puts them together for the graphics library."""
import math

import numpy as np

# what a thing is made of; the pattern of each is drawn in journey_gl
PLAIN, GOLD, WOOD, BRICK, PLASTER, LEAF, GLOW, WATER, CLOTH, STONE, WAX, SNOW, SAND, CLOUD, GLOSS, THREAD, LATTICE, WINDOWS, PAGE, ICE = range(20)


def lin(h):
    """#rrggbb as light."""
    return np.array([(int(h[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)]) if isinstance(h, str) else np.asarray(h, float)


def _faces(quads):
    return np.array([t for a, b, c, d in quads for t in ((a, b, c), (a, c, d))], int)


def _grid(m, n, wrap=False):
    """Triangles of m rows of n points."""
    i, j = np.meshgrid(np.arange(m - 1), np.arange(n if wrap else n - 1), indexing="ij")
    a, b, c, d = i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j
    return np.concatenate([np.stack([a, b, c], -1).reshape(-1, 3), np.stack([a, c, d], -1).reshape(-1, 3)])


def box(w=1., h=1., d=1., r=0.):
    """A box that stands on 0; r cuts its edges."""
    P, N, I = [], [], []
    a = np.array([w / 2, h / 2, d / 2])
    for k in range(3):
        for s in (1, -1):
            u, v = (k + 1) % 3, (k + 2) % 3
            n = np.zeros(3); n[k] = s
            q = []
            for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                p = np.zeros(3); p[k] = s * a[k]; p[u] = su * (a[u] - r); p[v] = sv * (a[v] - r)
                q.append(p)
            i = len(P)
            P += q; N += [n] * 4
            I += [(i, i + 1, i + 2), (i, i + 2, i + 3)] if s > 0 else [(i, i + 2, i + 1), (i, i + 3, i + 2)]
    if r:
        for k in range(3):  # the twelve cut edges
            u, v = (k + 1) % 3, (k + 2) % 3
            for su in (1, -1):
                for sv in (1, -1):
                    n = np.zeros(3); n[u], n[v] = su * .7071, sv * .7071
                    q = []
                    for sk, e in ((-1, 0), (1, 0), (1, 1), (-1, 1)):
                        p = np.zeros(3); p[k] = sk * (a[k] - r); p[u] = su * (a[u] - r * e); p[v] = sv * (a[v] - r * (1 - e))
                        q.append(p)
                    i = len(P)
                    P += q; N += [n] * 4; I += [(i, i + 1, i + 2), (i, i + 2, i + 3)]
    P = np.array(P); P[:, 1] += h / 2
    return P, np.array(N), np.array(I)


def lathe(profile, seg=18, part=1.):
    """A profile [(radius, height)] turned round. A repeated point makes a sharp edge."""
    pr = np.array(profile, float)
    d = np.gradient(pr, axis=0)
    for i in range(1, len(pr)):
        if np.allclose(pr[i], pr[i - 1]):
            d[i - 1] = pr[i - 1] - pr[max(0, i - 2)]
            d[i] = pr[min(len(pr) - 1, i + 1)] - pr[i]
    n = np.stack([d[:, 1], -d[:, 0]], 1)
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    a = np.linspace(0, 2 * math.pi * part, seg + 1)
    c, s = np.cos(a), np.sin(a)
    P = np.stack([pr[:, :1] * c, np.repeat(pr[:, 1:], seg + 1, 1), pr[:, :1] * s], -1).reshape(-1, 3)
    N = np.stack([n[:, :1] * c, np.repeat(n[:, 1:], seg + 1, 1), n[:, :1] * s], -1).reshape(-1, 3)
    return P, N, _grid(len(pr), seg + 1)


def ball(r=1., seg=16, rows=10, squash=1.):
    a = np.linspace(-math.pi / 2, math.pi / 2, rows)
    P, N, I = lathe(np.stack([np.cos(a), np.sin(a)], 1), seg)
    N = P / [1, squash, 1]
    return P * [r, r * squash, r], N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-9), I


def rod(r=.1, h=1., seg=12, top=None):
    t = r if top is None else top
    return lathe([(0, 0), (r, 0), (r, 0), (t, h), (t, h), (0, h)], seg)


def curve(points, n=24, closed=False):
    """A smooth line through points: n steps between two of them."""
    p = np.asarray(points, float)
    q = np.concatenate([p[-1:], p, p[:2]]) if closed else np.concatenate([2 * p[:1] - p[1:2], p, 2 * p[-1:] - p[-2:-1]])
    u = np.linspace(0, 1, n, endpoint=False)[:, None]
    out = [.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (-a + 3 * b - 3 * c + d) * u ** 3) for a, b, c, d in zip(q, q[1:], q[2:], q[3:])]
    return np.concatenate(out + ([] if closed else [p[-1:]]))


def tube(points, r=.05, seg=7, closed=False):
    p = np.asarray(points, float)
    d = np.gradient(p, axis=0) if not closed else np.roll(p, -1, 0) - np.roll(p, 1, 0)
    d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
    u = np.zeros_like(p)
    x = np.cross(d[0], [0, 1, 0]) if abs(d[0][1]) < .9 else np.cross(d[0], [1, 0, 0])
    for i in range(len(p)):  # the frame is carried along, so the tube never twists
        x = x - d[i] * (x @ d[i])
        x /= np.linalg.norm(x) + 1e-9
        u[i] = x
    v = np.cross(d, u)
    a = np.linspace(0, 2 * math.pi, seg, endpoint=False)
    N = u[:, None] * np.cos(a)[None, :, None] + v[:, None] * np.sin(a)[None, :, None]
    R = np.broadcast_to(np.asarray(r, float).reshape(-1, 1, 1), (len(p), 1, 1))
    P = p[:, None] + N * R
    I = _grid(len(p), seg, True)
    if closed:
        n = len(p)
        j = np.arange(seg)
        a_, b_, c_, d_ = (n - 1) * seg + j, (n - 1) * seg + (j + 1) % seg, (j + 1) % seg, j
        I = np.concatenate([I, np.stack([a_, b_, c_], 1), np.stack([a_, c_, d_], 1)])
    return P.reshape(-1, 3), N.reshape(-1, 3), I


def arch_line(a, spring, n=14, kind="pointed"):
    """The edge of an opening 2a wide: from its right foot over the top to its left foot."""
    if kind == "round":
        t = np.linspace(0, math.pi / 2, n)
        q = np.stack([a * np.cos(t), spring + a * np.sin(t)], 1)
    else:
        k = .45
        t = np.linspace(0, math.acos(k / (1 + k)), n)
        q = np.stack([a * ((1 + k) * np.cos(t) - k), spring + a * (1 + k) * np.sin(t)], 1)
    q = np.concatenate([[[a, 0]], q])
    return np.concatenate([q, (q * [-1, 1])[::-1][1:]])


def archway(a, spring, W, H, d=.6, kind="pointed", n=14):
    """A wall W x H and d deep with an opening, standing on 0, seen from the front (+z) and through the opening."""
    q = arch_line(a, spring, n, kind)
    c = np.array([0, spring])
    o = []
    for x, y in q:
        if y <= spring + 1e-6:
            o.append((math.copysign(W / 2, x), y))
            continue
        v = np.array([x, y]) - c
        k = min(W / 2 / max(abs(v[0]), 1e-9), (H - spring) / max(v[1], 1e-9))
        o.append(tuple(c + v * k))
    o = np.array(o)
    for s in (1, -1):  # the point nearest a corner goes into it
        i = np.argmin(np.hypot(o[:, 0] - s * W / 2, o[:, 1] - H))
        o[i] = s * W / 2, H
    m, P, N, I = len(q), [], [], []
    for z, s in ((d / 2, 1), (-d / 2, -1)):
        b = len(P) and sum(map(len, P))
        P += [np.c_[q, np.full(m, z)], np.c_[o, np.full(m, z)]]
        N += [np.tile([0, 0, s], (2 * m, 1))]
        I += [(b + i, b + m + i, b + m + i + 1) for i in range(m - 1)] + [(b + i, b + m + i + 1, b + i + 1) for i in range(m - 1)]
    b = 4 * m
    e = np.gradient(q, axis=0)
    nn = np.stack([-e[:, 1], e[:, 0]], 1)
    nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-9
    P += [np.c_[q, np.full(m, d / 2)], np.c_[q, np.full(m, -d / 2)]]
    N += [np.tile(np.c_[nn, np.zeros(m)], (2, 1))]
    I += [(b + i, b + i + 1, b + m + i + 1) for i in range(m - 1)] + [(b + i, b + m + i + 1, b + m + i) for i in range(m - 1)]
    x = box(W, H, d)  # its outer sides and top
    keep = np.abs(x[1][:, 2]) < .5
    keep &= x[1][:, 1] > -.5
    ids = np.cumsum(keep) - 1
    tri = x[2][keep[x[2]].all(1)]
    b = 6 * m
    return np.concatenate(P + [x[0][keep]]), np.concatenate(N + [x[1][keep]]), np.concatenate([np.array(I), ids[tri] + b])


def ground(x0, x1, z0, z1, nx=2, nz=2, high=None):
    """Land from x0 to x1 and z0 to z1; high(x, z) gives its height."""
    x, z = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(z0, z1, nz))
    y = np.zeros_like(x) if high is None else high(x, z)
    P = np.stack([x, y, z], -1).reshape(-1, 3)
    if high is None:
        N = np.tile([0., 1., 0.], (len(P), 1))
    else:
        e = .05
        N = np.stack([-(high(x + e, z) - high(x - e, z)) / (2 * e), np.ones_like(x), -(high(x, z + e) - high(x, z - e)) / (2 * e)], -1).reshape(-1, 3)
        N /= np.linalg.norm(N, axis=1, keepdims=True)
    return P, N, _grid(nz, nx)


def leaves(centres, normals, size, rng, long=1.7):
    """One small folded leaf at every point, standing off its normal."""
    c, n = np.asarray(centres, float), np.asarray(normals, float)
    m = len(c)
    d = n + rng.normal(0, .7, (m, 3))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    s = np.cross(d, rng.normal(0, 1, (m, 3)))
    s /= np.linalg.norm(s, axis=1, keepdims=True) + 1e-9
    f = np.cross(d, s)
    z = (size * rng.uniform(.6, 1.3, m))[:, None]
    P = np.stack([c, c + d * z * long * .5 + s * z * .42 + f * z * .12, c + d * z * long, c + d * z * long * .5 - s * z * .42 + f * z * .12], 1)
    N = np.repeat((f * .55 + n * .8)[:, None], 4, 1)
    N /= np.linalg.norm(N, axis=2, keepdims=True)
    i = np.arange(m)[:, None] * 4
    return P.reshape(-1, 3), N.reshape(-1, 3), np.concatenate([i + [0, 1, 2], i + [0, 2, 3]])


def many(mesh, at, scale=1., turn=None):
    """Copies of a shape: at (m, 3), scale one number or (m,) or (m, 3), turn about the upright (m,)."""
    P, N, I = mesh
    at = np.asarray(at, float).reshape(-1, 3)
    m = len(at)
    s = np.broadcast_to(np.asarray(scale, float).reshape((-1, 1) if np.ndim(scale) < 2 else np.shape(scale)), (m, 3))
    a = np.zeros(m) if turn is None else np.broadcast_to(np.asarray(turn, float), (m,))
    c, k = np.cos(a)[:, None], np.sin(a)[:, None]
    q = P[None] * s[:, None]
    q = np.stack([q[..., 0] * c + q[..., 2] * k, q[..., 1], -q[..., 0] * k + q[..., 2] * c], -1) + at[:, None]
    n = N[None] / s[:, None]
    n = np.stack([n[..., 0] * c + n[..., 2] * k, n[..., 1], -n[..., 0] * k + n[..., 2] * c], -1)
    n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-9
    return q.reshape(-1, 3), n.reshape(-1, 3), (I[None] + np.arange(m)[:, None, None] * len(P)).reshape(-1, 3)


def join(*meshes):
    P, N, I, b = [], [], [], 0
    for p, n, i in meshes:
        P.append(p); N.append(n); I.append(i + b); b += len(p)
    return np.concatenate(P), np.concatenate(N), np.concatenate(I)


def turned(mesh, x=0., y=0., z=0.):
    """A shape turned by degrees about x, then y, then z."""
    P, N, I = mesh
    a, b, c = (math.radians(v) for v in (x, y, z))
    X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    M = (Z @ Y @ X).T
    return P @ M, N @ M, I


def moved(mesh, x=0., y=0., z=0., s=1.):
    P, N, I = mesh
    s = np.broadcast_to(np.asarray(s, float), 3)
    n = N / s
    return P * s + [x, y, z], n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9), I


HEART = [(16 * math.sin(t) ** 3 / 16, (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) / 16, 0.) for t in np.linspace(0, 2 * math.pi, 49)[:-1]]


class Heap:
    """Shapes on their way to the graphics library. Each has a foot from which it grows when the thread passes, and may sway.

    add(shape, colour, stuff, at): grow 1 springs up, 0 is there from the start, .5 comes without a spring; sway is how far it moves."""

    def __init__(self):
        self.v, self.i, self.n = [], [], 0
        self.lamps = []  # (x, y, z, r, g, b): light of its own

    def add(self, mesh, colour, stuff=PLAIN, at=(0, 0, 0), grow=1., sway=0., phase=0., foot=None, s=1.):
        P, N, I = moved(mesh, *at, s=s) if s != 1. or any(at) else mesh
        k = len(P)
        c = colour if isinstance(colour, np.ndarray) and colour.ndim == 2 else np.tile(lin(colour), (k, 1))
        if foot is None:
            foot = at if any(at) else (P[:, 0].mean(), P[:, 1].min(), P[:, 2].mean())
        foot = np.broadcast_to(np.asarray(foot, float), (k, 3))
        self.v.append(np.concatenate([P, N, c, np.full((k, 1), stuff), foot, np.broadcast_to(np.asarray([[grow, sway, phase]], float), (k, 3))], 1).astype("f4"))
        self.i.append((I + self.n).astype("i4"))
        self.n += k

    def lamp(self, at, colour, power=1.):
        self.lamps.append((*at, *(lin(colour) * power)))

    def shrink(self, k, y):
        """Everything k times its size about 0, then lifted by y."""
        for v in self.v:
            v[:, :3] *= k; v[:, 10:13] *= k; v[:, 14] *= k
            v[:, 1] += y; v[:, 11] += y
        self.lamps = [(q[0] * k, q[1] * k + y, q[2] * k, *q[3:]) for q in self.lamps]

    def arrays(self):
        return np.concatenate(self.v), np.concatenate(self.i)
