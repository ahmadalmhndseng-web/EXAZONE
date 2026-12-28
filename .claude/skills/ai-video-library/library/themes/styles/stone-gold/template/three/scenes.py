"""The 13 shots. Times are seconds in the first film; SPAN says where each shot starts and ends.
scenes.py <scene> still <out prefix> <t,t,..> [scale] [spp]   |   scenes.py <scene> anim [scale] [spp] [t0 t1]"""
from lib import *
import time
V = Vector
SPAN = dict(reserved=(3.92, 7.04), days=(9.12, 11.22), doubts=(15.02, 18.90), tags=(19.56, 22.74), bulb=(24.02, 28.36), wall=(29.56, 37.0), crack=(44.20, 45.88), doors=(45.88, 50.02), two=(52.56, 54.96), nine=(57.06, 58.46), stairs=(64.84, 69.22), relight=(75.90, 77.46), yours=(78.50, 80.95))
# every word on the objects. Change these, then render. Three doubts, 2 or 3 short words each
D3 = ('NOT READY', 'NOT GOOD ENOUGH', 'NOT QUALIFIED ENOUGH')
CARD, CARD_BACK, SIGN, PRICE, CURRENCY = 'RESERVED', 'YOURS', 'YOUR BUSINESS', '£9', '£'
LEFT, RIGHT = 'WHO\nYOU ARE\nNOW', "WHO\nYOU'RE\nMEANT\nTO BE"


def key(o, attr='energy'): return (o.data, [attr])
# ================= 1  the seat nobody takes
def seat_set(two=False):
    floor(); backdrop(5.2, 90); m = VELVET(); g = gold(.22); a = chair(m, g, (0, 0, 0)); back = area((3.2, 3.5, 3.4), (0, 0, .8), 2.2, 130, (1, .74, .46)); area((-3.6, 2.2, 2.4), (0, 0, .8), 1.6, 60, (.62, .74, 1)); s = spot((0, -.5, 7.), (0, 0, 0), 1700, .36, soft=.10); bm, v = beam((0, -.35, 7.2), .10, 1.42, 7.15, .30); dust(90, (-1.1, -1.3, .3), (1.1, 1., 4.2), t0=0, t1=90, speed=.012); return m, g, a, s, v


def reserved(t0, t1):
    m, g, ch, s, v = seat_set(); ch.rotation_euler = (0, 0, 0); cr = mat('card', (.82, .76, .66), .55, 0, .06, 40.); fr = box(.62, .012, .27, .004, cr, (0, -.30, .865)); fr.rotation_euler = (-.30, 0, 0); bk = box(.62, .012, .27, .004, cr, (0, -.215, .865)); bk.rotation_euler = (.30, 0, 0)
    tx = text(CARD, .1, .004, 'Anton', m=gold(.25), width=.47, space=1.08); tx.parent = fr; tx.location = (0, -.0085, .018); li = box(.30, .003, .004, 0, gold(.25)); li.parent = fr; li.location = (0, -.008, -.062)
    c = Cam(58, 2.2)
    def step(t):
        on = ss(t, 3.98, 4.30); fl = 1-.75*math.exp(-((t-4.20)/.035)**2); s.data.energy = 1700*on*fl; v.inputs[1].default_value = .30*on*fl
        u = io(t, 3.6, 7.3); k = io(t, 5.4, 7.2); c.at((-1.5+1.25*u+.05*k, -8.4+3.6*u+1.9*k, 1.75-.20*u-.05*k), (0, 0, 1.55-.10*u-.72*k), (0, -.3, .87))
    bake(t0, t1, step, [key(s), (v.id_data, ['nodes["power"].inputs[1].default_value']), (c.o, ['location', 'rotation_euler']), (c.c, ['dof.focus_distance'])])


def yours(t0, t1):
    """last picture: the card on the chair turns over"""
    m, g, ch, s, v = seat_set(); cr = mat('card', (.82, .76, .66), .55, 0, .06, 40.); p = bpy.data.objects.new('p', None); bpy.context.collection.objects.link(p); p.location = (0, -.27, .895); fr = box(.66, .016, .29, .004, cr); fr.parent = p; ft = lathe([(0, 0), (.09, 0), (.09, .012), (.012, .02), (.012, .05), (0, .05)], g, 32, (0, -.27, .715))
    for tx, r in ((CARD, 0), (CARD_BACK, math.pi)): q = text(tx, .1, .004, 'Anton', m=mat('brz', (.13, .055, .015), .35, .6), width=.50 if r == 0 else .42, space=1.08); q.parent = p; q.rotation_euler = (0, 0, r); q.location = (0, -.0105 if r == 0 else .0105, 0)
    c = Cam(58, 2.4); area((0, -4, 1.6), (0, -.2, .9), 1.2, 26, (1, .85, .65))
    def step(t): u = clamp((t-78.92)/.62); a = math.pi*(1-(1-u)**4) if u < 1 else math.pi; p.rotation_euler = (0, 0, a+.10*math.exp(-max(0, t-79.4)*5)*math.sin(max(0, t-79.4)*12)); w = ss(t, t0-.5, t1+.6); s.data.energy = 1700; c.at((.55-.6*w, -5.7+1.1*w, 1.32), (0, 0, 1.12), (0, -.3, .9))
    bake(t0, t1, step, [(p, ['rotation_euler']), key(s), (c.o, ['location', 'rotation_euler']), (c.c, ['dof.focus_distance'])])


def two(t0, t1):
    m, g, a, s, v = seat_set(); g2 = gold(.22); cr = mat('velvet2', (.60, .42, .20), .8, 0, .12, 60., .1, Sheen_Weight=.9, Sheen_Tint=(1, .85, .6, 1)); b = chair(cr, g2); s2 = spot((0, -.5, 7.), (0, 0, 0), 0, .60, soft=.12); c = Cam(50, 2.4)
    def step(t):
        u = eo(t, 52.62, 1.15, 4); a.location = (-.86*ss(t, 52.7, 53.6), 0, 0); a.rotation_euler = (0, 0, .26*ss(t, 53.0, 54.0)); b.location = (4.6-3.74*u, .02, 0); b.rotation_euler = (0, 0, 1.2*(1-u)-.26); s2.data.energy = 2400*ss(t, 53.0, 53.9); s.data.energy = 1700*(1-.8*ss(t, 53.0, 53.9)); w = (t-t0)/(t1-t0); c.at((.9-1.1*w, -9.8+1.0*w, 1.75), (0, 0, 1.05), (0, -.3, .9))
    bake(t0, t1, step, [key(s), key(s2), (a, ['location', 'rotation_euler']), (b, ['location', 'rotation_euler']), (c.o, ['location', 'rotation_euler']), (c.c, ['dof.focus_distance'])])


# ================= 2  every day ticked
def days(t0, t1):
    dk = mat('tile', (.035, .034, .036), .38, 0, .10, 14.); g = gold(.18); cr = mat('tick', (.10, .065, .02), .4); wall_ = box(30, .2, 30, 0, mat('w', (.012, .012, .013), .5, 0, .2, 4.), (0, .75, 0)); T = []; me = None
    def tick():
        b = bmesh.new(); f = b.faces.new([b.verts.new((x, -.035, z-.03)) for x, z in ((-.27, -.02), (-.19, .06), (-.08, -.05), (.24, .27), (.32, .19), (-.08, -.21))]); e = bmesh.ops.extrude_face_region(b, geom=[f]); bmesh.ops.translate(b, vec=(0, .07, 0), verts=[q for q in e['geom'] if isinstance(q, bmesh.types.BMVert)]); bmesh.ops.recalc_face_normals(b, faces=b.faces); bmesh.ops.bevel(b, geom=b.edges[:], offset=.012, segments=3, affect='EDGES'); me = bpy.data.meshes.new('tick'); b.to_mesh(me); b.free(); return [link('tick', me)]
    tk = tick()
    for o in tk: o.data.materials.append(g)
    nums = {}
    for r in range(8):
        for k in range(5):
            n = r*5+k+1; x, z = (k-2)*1.08, (3.5-r)*1.08; o = box(1., .16, 1., .07, dk, (x, 0, z)) if me is None else link('tile', me, None, (x, 0, z)); me = o.data
            if n <= 40: q = text(str((n-1) % 31+1), .30, .02, 'grx', m=mat('num', (.34, .33, .32), .5) if 'num' not in nums else nums['num'], res=5); nums['num'] = q.data.materials[0]; q.parent = o; q.location = (0, -.085, 0)
            for j in tk: w = link('tk', j.data); w.parent = o; w.matrix_parent_inverse = Matrix(); w.location = (0, .10, 0); w.rotation_euler = (math.pi, 0, 0)
            T.append((o, 9.24+(r*.13+k*.05)*1.12+.02*math.sin(n*5.1)))
    for o in tk: o.hide_render = True
    area((-4, -5, 5.5), (0, 0, .5), 2.4, 520, (1, .82, .58)); area((4.5, -3.5, -2), (0, 0, 0), 2, 130, (.6, .72, 1)); area((0, -7, 0), (0, 0, 0), 5, 60, (1, .8, .6)); c = Cam(46, 2.6)
    def step(t):
        for o, a in T: u = eo(t, a, .42, 3); o.rotation_euler = (math.pi*u, 0, 0); o.location.y = -.42*math.sin(math.pi*clamp((t-a)/.42))
        w = ss(t, t0-.4, t1+.3); c.at((-2.3+1.7*w, -7.2+.5*w, 2.2-2.6*w), (-.25+.25*w, 0, .9-1.2*w), (-.1, 0, .6-1.0*w), roll=.10-.07*w)
    bake(t0, t1, step, [(o, ['location', 'rotation_euler']) for o, _ in T]+[(c.o, ['location', 'rotation_euler']), (c.c, ['dof.focus_distance'])])


# ================= 3  the doubts land, one by one
def chips(at, n, t0, m, seed, spread=1.6, up=2.2, w=1.5):
    R = random.Random(seed); out = []
    for i in range(n):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=R.uniform(.012, .05)); o = bpy.context.object; o.data.materials.append(m)
        for v_ in o.data.vertices: v_.co *= R.uniform(.6, 1.3)
        s = R.choice((-1, 1)); p = V((at[0]+s*R.uniform(.2, w), at[1]+R.uniform(-.55, .1), at[2])); v = V((s*R.uniform(.2, spread), R.uniform(-1.6, -.1), R.uniform(.3, up))); out.append((o, p, v, t0, R.uniform(4, 14)))
    return out
def fly(out, t, gz):
    for o, p, v, t0, w in out:
        d = t-t0
        if d <= 0: o.scale = (0, 0, 0); o.location = p; continue
        z = p.z+v.z*d-4.9*d*d; f = min(d, (v.z+math.sqrt(max(0, v.z**2+19.6*(p.z-gz))))/9.8); o.scale = (1, 1, 1); o.location = (p.x+v.x*f, p.y+v.y*f, max(gz, z)); o.rotation_euler = (w*f, w*.7*f, 0)


def doubts(t0, t1):
    floor(); backdrop(5.5, 420); m = stone(); H_ = 1.12; S = []; L = (15.42, 16.80, 18.16); C = []
    for k, (tx, a) in enumerate(zip(D3, L)): o = slab(tx, 3.25, 1.05, H_, m); S.append((o, a, H_/2+k*(H_+.012), (.05, -.07, .04)[k], (-.04, .06, .02)[k])); C += chips((0, -.35, .03+k*H_), 26, a, m, k)
    s = spot((-2.2, -5.4, 7.0), (0, 0, 1.5), 2900, .70, (1, .86, .66), soft=.18); area((4.2, 2.6, 3.2), (0, 0, 1.8), 1.6, 420, (1, .68, .36)); area((-4.2, 1.6, 2.0), (0, 0, 1.4), 1.6, 150, (.55, .70, 1)); area((0, -7, 1.0), (0, 0, 1.5), 4, 45); dust(80, (-2, -2, .1), (2, 1, 4.5), 4, t0=0, t1=90, speed=.02); c = Cam(48, 2.6)
    def step(t):
        for o, a, z, rx, x in S:
            u = clamp((t-(a-.30))/.30); d = t-a; fall = 7.5*(1-u*u) if u < 1 else 0; b = .05*math.exp(-d*14)*abs(math.sin(d*30)) if d > 0 else 0; o.location = (x, 0, z+fall+b); o.rotation_euler = (0, (1-u)*.16*(1 if rx > 0 else -1)+(.018*math.exp(-d*12)*math.sin(d*40) if d > 0 else 0), rx)
        fly(C, t, .02); q = sum(math.exp(-(t-a)*9)*math.sin((t-a)*70) for _, a, *_ in S if t > a); lv = io(t, 15.9, 16.8)+io(t, 17.3, 18.1); w = (t-t0)/(t1-t0); c.at((-1.05+1.0*w, -7.9-.45*lv+.25*w, .95+.42*lv+.05*q), (0, 0, .72+.50*lv+.05*q), (0, -.5, .56+.56*lv), roll=.006*q)
    bake(t0, t1, step, [(o, ['location', 'rotation_euler']) for o, *_ in S]+[(o, ['location', 'rotation_euler', 'scale']) for o, *_ in C]+[(c.o, ['location', 'rotation_euler']), (c.c, ['dof.focus_distance'])])


# ================= 4  prices turned to face the wall
def tags(t0, t1):
    box(40, .2, 40, 0, mat('w', (.060, .030, .030), .75, 0, .25, 5., .15), (0, 1.25, 0)); cr = mat('paper', (.80, .74, .63), .62, 0, .16, 50., .04); g = gold(.2); st = mat('string', (.55, .42, .22), .7); T = []
    for k, (x, z, s, y, tt) in enumerate(((-.98, .10, 1.0, 0, 21.05), (.98, .72, .92, .25, 21.42), (.40, -1.42, 1.10, -.45, 21.80))):
        p = bpy.data.objects.new('p', None); bpy.context.collection.objects.link(p); b = bmesh.new(); w, h = .78, 1.26; pts = [(-w, -h), (w, -h), (w, h-.42), (w-.42, h), (-w+.42, h), (-w, h-.42)]; vs = [b.verts.new((a, 0, c)) for a, c in pts]; f = b.faces.new(vs); e = bmesh.ops.extrude_face_region(b, geom=[f]); bmesh.ops.translate(b, vec=(0, .05, 0), verts=[q for q in e['geom'] if isinstance(q, bmesh.types.BMVert)]); bmesh.ops.recalc_face_normals(b, faces=b.faces); bmesh.ops.bevel(b, geom=b.edges[:], offset=.018, segments=3, affect='EDGES'); me = bpy.data.meshes.new('tag'); b.to_mesh(me); b.free(); o = link('tag', me, cr); o.parent = p; o.location = (0, -.025, -h-.05)
        bpy.ops.mesh.primitive_torus_add(major_radius=.115, minor_radius=.024, rotation=(math.pi/2, 0, 0)); r = bpy.context.object; r.data.materials.append(g); r.parent = p; r.location = (0, 0, -.28); [setattr(q, 'use_smooth', True) for q in r.data.polygons]
        q = text(CURRENCY, 1., .03, 'InstrSerif-I', .006, g, width=.66, res=16); q.parent = p; q.location = (0, -.045, -1.36); li = box(.86, .006, .012, 0, g); li.parent = p; li.location = (0, -.03, -2.12); li2 = box(1.30, .004, .008, 0, g); li2.parent = p; li2.location = (0, -.03, -2.44)
        n = lathe([(.012, 0), (.012, 9)], st, 8); n.parent = p; n.location = (0, 0, -.18); p.scale = (s*.86,)*3; T.append((p, V((x, y, z+1.2)), tt, k))
    area((-3.6, -4.6, 4.6), (0, 0, 0), 1.3, 560, (1, .85, .64)); area((3.6, -2.0, -2.6), (0, 0, 0), 2.4, 90, (1, .6, .45)); area((0, -8, 1), (0, 0, 0), 5, 90); L = area((2.5, -4.5, 3.5), (0, 0, 0), .6, 160, (1, .9, .75)); c = Cam(52, 2.8)
    def step(t):
        for p, l, tt, k in T: n = 1-eo(t, t0-.05+k*.06, .6, 4); d = t-tt; tw = math.pi*(1-math.exp(-max(0, d)*5.5)*math.cos(max(0, d)*7.5)); p.location = (l.x, l.y, l.z+4*n); p.rotation_euler = (.03*math.sin(t*2.2+k), .045*math.sin(t*1.7+k*2)*(1+2*math.exp(-(t-t0)*2)), .16*math.sin(t*1.3+k*1.7)+tw)
        w = (t-t0)/(t1-t0); c.at((.7-1.1*w, -9.5+.9*w, .1), (0, 0, -.05), (0, -.3, 0))
    bake(t0, t1, step, [(p, ['location', 'rotation_euler']) for p, *_ in T]+[(c.o, ['location', 'rotation_euler']), (c.c, ['dof.focus_distance'])])


# ================= 5  a light kept small, then hidden, then covered "to be careful"
def bulb_set():
    backdrop(4.6, 26, (1, .52, .26), gz=0); floor(col=(.02, .018, .017), rough=.16); g = gold(.22); wd = mat('wood', (.055, .030, .018), .42, 0, .25, 7., .4); lathe([(0, 0), (1.12, 0), (1.18, .03), (1.18, .13), (1.13, .17), (0, .17)], wd, 96); lathe([(0, .17), (.30, .17), (.30, .22), (.21, .25), (.19, .42), (.21, .44), (.21, .50), (.17, .52), (.17, .60)], g, 64)
    prof = [(.17, .58), (.175, .70), (.21, .84), (.30, 1.0), (.385, 1.16), (.42, 1.32), (.40, 1.48), (.33, 1.61), (.20, 1.71), (.08, 1.745), (0, 1.75)]; pts = []
    for i in range(len(prof)-1):
        p0, p1, p2, p3 = prof[max(0, i-1)], prof[i], prof[i+1], prof[min(len(prof)-1, i+2)]
        for q in range(6): u = q/6; pts.append(tuple(.5*(2*b+(c_-a)*u+(2*a-5*b+4*c_-d)*u*u+(3*b-a-3*c_+d)*u**3) for a, b, c_, d in zip(p0, p1, p2, p3)))
    lathe(pts+[prof[-1]], glass(), 72); lathe([(.012, .56), (.045, .60), (.03, .92), (0, .94)], glass(), 24)
    cu = bpy.data.curves.new('fil', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = .0032; sp = cu.splines.new('POLY'); P_ = []
    for i in range(5200): u = i/5199; a = u*math.tau; z = 1.15+.21*math.cos(u*math.tau*4); r = .15; c_ = u*math.tau*260; P_.append((r*math.cos(a)+.0085*math.cos(c_), r*math.sin(a)+.0085*math.cos(c_), z+.0085*math.sin(c_)))
    sp.points.add(len(P_)-1); [setattr(sp.points[i], 'co', (*p, 1)) for i, p in enumerate(P_)]; fo = bpy.data.objects.new('fil', cu); bpy.context.collection.objects.link(fo); fm = emit((1, .52, .16), 60); cu.materials.append(fm); fo.visible_shadow = False
    for x in (-.05, .05): w = lathe([(.005, .9), (.005, 1.0)], g, 8, (x, 0, 0))
    lp = point((0, 0, 1.16), 90, (1, .56, .22), .10); dome = lathe([(1.0, .175), (1.02, .18), (1.02, .20), (.985, .21)]+[(.985, 1.35)]+[(.985*math.cos(q*math.pi/36), 1.35+.985*math.sin(q*math.pi/36)) for q in range(1, 18)]+[(.05, 2.335), (.05, 2.38), (.11, 2.44), (.13, 2.50), (.10, 2.57), (0, 2.60)], glass(.0, (.93, .96, .95)), 96); return fm.node_tree.nodes['Emission'].inputs[1], lp, dome
def bulb(t0, t1, re=False):
    f, lp, dome = bulb_set(); k1 = area((3.6, 1.8, 3.4), (0, 0, 1.2), 1.0, 70, (.60, .74, 1), 3.); k2 = area((-3.4, 1.2, 2.6), (0, 0, 1.2), .7, 40, (1, .74, .5), 3.); area((0, -7, 5), (0, 0, 1), 3, 14); c = Cam(52, 2.2); f.id_data.nodes['Emission'].name = 'em'
    def lit(t):
        if re: return .02+1.55*(ss(t, 76.06, 76.20)*(1-.7*math.exp(-((t-76.27)/.03)**2)))+.0*t
        a = 1-.72*ss(t, 24.42, 24.85); fl = 1-.5*math.exp(-((t-25.75)/.03)**2)-.4*math.exp(-((t-25.62)/.025)**2); return max(.0, a*fl*(1-ss(t, 25.95, 26.25)))
    def step(t):
        q = lit(t); f.default_value = 60*q+.05; lp.data.energy = 90*q; d = (io(t, 76.2, 77.35) if re else 1-io(t, 26.55, 27.55)); dome.location = (0, 0, 3.6*d); w = (t-t0)/(t1-t0); c.at((-1.0+1.5*w, -6.9+(.9*w if not re else -.5*w), 1.75-.1*w), (0, 0, 1.42), (0, -.1, 1.2))
    bake(t0, t1, step, [(f.id_data, ['nodes["em"].inputs[1].default_value']), key(lp), (dome, ['location']), (c.o, ['location', 'rotation_euler']), (c.c, ['dof.focus_distance'])])
def relight(t0, t1): bulb(t0, t1, True)


# ================= 6  a small business, then the wall that drops in front of it
def shop(loc, k=1.):
    p = bpy.data.objects.new('shop', None); bpy.context.collection.objects.link(p); O = []; dk = mat('front', (.030, .050, .045), .35, 0, .08, 20.); g = gold(.22); cr = mat('aw', (.80, .70, .55), .7, 0, .1, 40.); aw = mat('aw2', (.55, .29, .06), .7, 0, .1, 40.); wm = emit((1, .50, .17), .9); sh = mat('sh', (.10, .055, .03), .5)
    def a(o, l=None): o.parent = p; O.append(o); (l is not None) and setattr(o, 'location', l); return o
    a(box(5.2, .3, .55, .02, dk), (0, 0, .27)); a(box(5.2, .3, 1.35, .02, dk), (0, 0, 3.72)); [a(box(w, .3, 2.6, .02, dk), (x, 0, 1.8)) for x, w in ((-2.45, .3), (2.45, .3), (.62, .22))]; a(box(5.5, .42, .14, .03, g), (0, 0, 4.44)); a(box(5.0, .05, 3.0, 0, wm), (0, 1.9, 1.7)); a(box(5.0, 1.9, .05, 0, sh), (0, .95, .05))
    for z in (1.15, 1.85, 2.5):
        a(box(2.7, .4, .05, 0, sh), (-1.0, 1.2, z)); R = random.Random(int(z*10))
        for i in range(9): h = R.uniform(.18, .42); a(box(R.uniform(.12, .22), .2, h, .02, R.choice((cr, aw, dk, g))), (-2.2+i*.30, 1.2, z+h/2+.03))
    for x in (-1.72, -.62): a(lathe([(.02, 0), (.16, .06), (.02, .30), (.01, 1.2)], g, 32), (x, .55, 2.45)); a(box(.12, .12, .12, .05, emit((1, .7, .35), 14)), (x, .55, 2.43))
    a(box(1.5, .08, 2.45, .03, g), (1.52, .02, 1.75)); a(box(1.34, .10, 2.28, .02, emit((1, .46, .15), .7)), (1.52, .01, 1.75)); a(lathe([(.02, 0), (.02, .5)], g, 12), (.98, -.12, 1.5))
    for i in range(13): o = a(box(.42, 1.25, .05, .015, cr if i % 2 else aw), (-2.52+i*.42, -.60, 3.0)); o.rotation_euler = (.42, 0, 0)
    q = a(text(SIGN, .5, .06, 'Anton', .008, emit((1, .74, .36), 1.6), width=3.7, space=1.12), (0, -.20, 3.86)); [a(o, l) for o, l in ((area((0, -1.6, 5.2), (0, -.1, 3.8), 3.6, 60, (1, .82, .55), .3), (0, -1.6, 5.4)),)]
    p.location = loc; p.scale = (k,)*3; return p
def wall(t0, t1):
    floor(col=(.022, .021, .021), rough=.18); m = stone(); shop((0, 8.6, 0), 1.0); pl = point((0, 6.2, 1.8), 260, (1, .62, .28), .6); B = []; R = random.Random(3); w, h, d = 1.62, .56, .55; rows = 10; T0 = 30.28
    for r in range(rows):
        for k in range(-3, 4):
            x = k*(w+.03)+(.41 if r % 2 else -.41); o = slab(D3[(r*2+k*1+9) % 3], w, d, h, m, .84, .52, .03, .022); a = T0+r*.075+abs(k)*.018+R.uniform(0, .03); B.append((o, V((x, R.uniform(-.035, .035), h/2+r*(h+.018))), a, R.uniform(-.012, .012)))
    key_ = spot((-3.6, -6.5, 7.2), (0, 0, 2.6), 0, .80, (1, .86, .68), soft=.15); area((5, -5, 6), (0, 0, 3), 2.5, 35, (.55, .7, 1)); C = chips((0, -.35, .05), 40, T0+.30, m, 7, 2.2, 2.0, 2.6); dust(70, (-2.5, -3, .2), (2.5, 6, 6.5), 5, t0=0, t1=90, speed=.02); c = Cam(40, 3.2)
    tg = next(l for o, l, *_ in B if o.data == ENG[(D3[1], w, d, h, m.name)] and abs(l.x) < .9 and 2.6 < l.z < 3.8) if any(o.data == ENG[(D3[1], w, d, h, m.name)] and abs(l.x) < .9 and 2.6 < l.z < 3.8 for o, l, *_ in B) else V((0, 0, 3.0))
    def step(t):
        for o, l, a, rz in B: u = clamp((t-(a-.34))/.34); b = t-a; o.location = (l.x, l.y, l.z+9*(1-u*u)+(.03*math.exp(-b*16)*abs(math.sin(b*34)) if b > 0 else 0)); o.rotation_euler = (0, 0, rz+(1-u)*.2)
        fly(C, t, .02); q = sum(math.exp(-(t-a)*8)*math.sin((t-a)*62)*.5 for a in (T0+.1, T0+.4, T0+.7) if t > a); key_.data.energy = 3000*ss(t, 30.4, 31.2)
        up = io(t, 32.15, 33.55); dn = io(t, 34.35, 35.75); pu = io(t, 35.35, 36.75); A = V((-.55+.35*(t-t0)/3, -8.8+.35*(t-t0), 1.75+.06*q)); Al = V((0, 4, 2.15+.05*q)); U = V((0, -4.3, 9.0)); Ul = V((0, 8.6, 2.5)); Dn = V((.9, -6.6, tg.z+.3)); P_ = V((tg.x+.22, -4.05, tg.z+.05)); loc = A.lerp(U, up).lerp(Dn, dn).lerp(P_, pu); lk = Al.lerp(Ul, up).lerp(V((0, 0, tg.z)), dn).lerp(V((tg.x, 0, tg.z)), pu)
        fo = V((0, 8.4, 2)) if t < T0-.1 else V((0, 8.4, 2)).lerp(V((0, -.3, 2)), ss(t, T0-.1, T0+.4)).lerp(V((0, 8.4, 2)), ss(t, 32.4, 33.3)).lerp(V((tg.x, -.27, tg.z)), ss(t, 34.5, 35.4)); c.at(loc, lk, fo, roll=.004*q)
    bake(t0, t1, step, [(o, ['location', 'rotation_euler']) for o, *_ in B]+[(o, ['location', 'rotation_euler', 'scale']) for o, *_ in C]+[key(key_), (c.o, ['location', 'rotation_euler']), (c.c, ['dof.focus_distance'])])


# ================= 8  "silence that voice": the stone breaks, light behind it
def crack(t0, t1):
    floor(z=-1.9); backdrop(5.0, 260, gz=-1.9); m = stone(); gi = emit((1, .62, .24), 0.); o = slab(D3[1], 3.3, .95, 1.5, m, .88, .52); R = random.Random(12); parts = []; b0 = bmesh.new(); b0.from_mesh(o.data); whole = o; todo = [b0]
    for it in range(6):
        nx = []
        for b in todo:
            vs = [v.co.copy() for v in b.verts]
            if len(vs) < 4: b.free(); continue
            mn = [min(v[i] for v in vs) for i in range(3)]; mx_ = [max(v[i] for v in vs) for i in range(3)]; ce = V([(p+q)/2+(q-p)*R.uniform(-.13, .13) for p, q in zip(mn, mx_)]); ext = [q-p for p, q in zip(mn, mx_)]; ax = ext.index(max(ext)); no = V([R.uniform(-.45, .45) for _ in range(3)]); no[ax] = 1; no.normalize()
            for s in (1, -1):
                c_ = b.copy(); r = bmesh.ops.bisect_plane(c_, geom=c_.verts[:]+c_.edges[:]+c_.faces[:], plane_co=ce, plane_no=no*s, clear_outer=True); ed = [e for e in r['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
                try: bmesh.ops.triangle_fill(c_, use_beauty=True, use_dissolve=False, edges=ed, normal=no*s)
                except Exception as e: print('fill', e)
                nx.append(c_)
            b.free()
        todo = nx
    for b in todo:
        if len(b.verts) < 4: continue
        me = bpy.data.meshes.new('part'); b.to_mesh(me); b.free(); ce = sum((v.co for v in me.vertices), V())/len(me.vertices); me.transform(Matrix.Translation(-ce)); q = link('part', me); [q.data.materials.append(z) for z in whole.data.materials]; dr = V((ce.x*1.1, -1.2-R.uniform(0, 2.2), ce.z*1.5+R.uniform(.2, 1.6))); parts.append((q, ce, dr*R.uniform(.8, 1.6), V([R.uniform(-4, 4) for _ in range(3)])))
    lb = point((0, .15, 0), 0, (1, .66, .30), .35); area((-3.8, -4, 4.4), (0, 0, 0), 1.4, 420, (1, .86, .66)); area((4, 2, 2.5), (0, 0, 0), 1.4, 300, (1, .68, .36)); area((-4, 2, 1), (0, 0, 0), 1.4, 120, (.55, .7, 1)); C = chips((0, -.45, 0), 60, 44.60, m, 5, 3.4, 3.2, 1.5); T1, T2 = 44.50, 44.66; c = Cam(48, 2.6)
    def step(t):
        g1 = eo(t, T1, .10, 2); d = max(0, t-T2); d = d if d < .10 else .10+(d-.10)*.42
        for q, ce, v, w in parts: k = 1+.035*g1; q.location = (ce.x*k+v.x*d, ce.y+v.y*d, ce.z*k+v.z*d-2.6*d*d); q.rotation_euler = tuple(w*d*.9)
        whole.hide_render = t >= T1; [setattr(q, 'hide_render', t < T1) for q, *_ in parts]
        fly(C, t, -1.88); e = ss(t, T1, T2+.05); lb.data.energy = 2600*e*math.exp(-max(0, t-T2)*1.5)+60*e; q = math.exp(-(t-T2)*8)*math.sin((t-T2)*70) if t > T2 else 0; w = (t-t0)/(t1-t0); c.at((-.5+.6*w, -8.1-.5*w, .25+.05*q), (0, 0, .05*q), (0, -.45, 0), roll=.008*q)
    bake(t0, t1, step, [(whole, ['hide_render'])]+[(q, ['location', 'rotation_euler', 'hide_render']) for q, *_ in parts]+[(o, ['location', 'rotation_euler', 'scale']) for o, *_ in C]+[key(lb), (c.o, ['location', 'rotation_euler']), (c.c, ['dof.focus_distance'])])


# ================= 9  close the gap
def doors(t0, t1):
    floor(z=-3.4, rough=.12); m = stone('stoneL'); g = mat('goldw', GOLD, .27, 1., .16, 12.); L_ = slab(LEFT, 1.86, 1.2, 6.4, m, .78, .40, .09, .05, line=.92); R_ = slab(RIGHT, 1.86, 1.2, 6.4, g, .78, .50, .09, .05, line=.92); backdrop(3.4, 520, (1, .55, .24), gz=-3.4); area((0, 1.9, .4), (0, 3.4, .4), .8, 330, (1, .62, .28), 5.); pl = point((0, 1.6, .4), 380, (1, .68, .34), .5)
    area((-3.6, -5.5, 4.5), (0, 0, 0), 1.6, 620, (1, .87, .7)); G = area((3.6, -5., 3), (1.2, 0, 0), 2.0, 60, (1, .8, .55)); area((0, -8, 0), (0, 0, 0), 5, 30); c = Cam(44, 3.)
    def step(t):
        op = 1.02*eo(t, t0-.12, .50, 3); cl = io(t, 46.9, 49.62); x = .012+op*(1-cl)*.36+(.0 if t > 46 else 0); q = math.exp(-(t-49.6)*10)*math.sin((t-49.6)*60) if t > 49.6 else 0; L_.location = (-.93-x, .10*(1-cl), 0); R_.location = (.93+x, .10*(1-cl), 0); L_.rotation_euler = (0, 0, .13*(1-cl)); R_.rotation_euler = (0, 0, -.13*(1-cl)); G.data.energy = 60+330*ss(t, 48.2, 48.9); w = (t-t0)/(t1-t0); f = ss(t, 48.1, 49.0); c.at((-.45+.9*f, -10.3+.9*w, .15+.04*q), (-.12+.24*f, 0, .05+.03*q), (0, -.6, 0))
    bake(t0, t1, step, [(L_, ['location', 'rotation_euler']), (R_, ['location', 'rotation_euler']), key(G), (c.o, ['location', 'rotation_euler']), (c.c, ['dof.focus_distance'])])


# ================= 10  the price, solid gold
def nine(t0, t1):
    floor(z=-1.62, rough=.10); backdrop(5.0, 620, gz=-1.62); g = mat('g9', GOLD, .17, 1., .03, 22.); o = text(PRICE, 1., .40, 'Anton', .03, g, width=2.75, res=20); [setattr(p, 'use_smooth', False) for p in o.data.polygons]
    for loc, s, p, col, sy in (((-3.4, -4, 3.5), 1., 420, (1, .93, .82), 4), ((3.8, -3, 1), .5, 260, (1, .72, .45), 5), ((1, -7, 5), 3, 200, (1, .95, .88), .8), ((-4, 2, 1), .6, 220, (1, .8, .6), 5), ((4, 2.5, 2), .6, 220, (1, .75, .5), 5)): area(loc, (0, 0, 0), s, p, col, sy)
    sw = area((-6, -4.5, 1), (0, 0, 0), .5, 520, (1, .97, .9), 5); dust(60, (-2, -2, -1.4), (2, 2, 3), 12, t0=0, t1=90, speed=.02); c = Cam(50, 2.8)
    def step(t): n = eo(t, 57.02, .80, 4); d = max(0, t-57.32); o.location = (0, 0, .10+.05*math.exp(-d*6)*math.sin(d*18)); o.scale = (.55+.45*n,)*3; o.rotation_euler = (0, 0, -(1-n)*4.2+.42-.50*(t-57.3)); sw.location.x = -7+14*ss(t, 57.4, 58.6); w = (t-t0)/(t1-t0); c.at((-.3+.6*w, -8.2+.9*w, .55), (0, 0, .12), (0, -.2, 0))
    bake(t0, t1, step, [(o, ['location', 'scale', 'rotation_euler']), (sw, ['location']), (c.o, ['location', 'rotation_euler']), (c.c, ['dof.focus_distance'])])


# ================= 11  the same stones become the way up
def stairs(t0, t1):
    floor(rough=.16); backdrop(10.5, 330, x=1.2, z=1.); m = stone('stoneG', True); w, h, d = 1.18, .42, 1.25; B = []; R = random.Random(8); idx = 0; N = 6
    cols = [(k, r) for k in range(N) for r in range(k+1)]; X = lambda k: -1.62+k*.66; Y = lambda k: k*.95
    for k, r in cols:
        o = slab(D3[idx % 3], w*1.35, d, h, m, .84, .52, .03, .022); a = V((((idx % 3)-1)*1.64+(.3 if (idx//3) % 2 else -.3), .4+R.uniform(-.05, .05), h/2+(idx//3)*(h+.015))); b = V((X(k), Y(k), h/2+r*(h+.006))); t_ = 66.95+(k*.17+r*.03); B.append((o, a, b, t_, R.uniform(-1, 1))); idx += 1
    ve = VELVET(); top = N*(h+.006); ch = chair(ve, gold(.22), (X(N-1), Y(N-1)+1.35, top)); 
    for o in ch.children_recursive: pass
    pl_ = box(2.2, 2.0, top, .03, mat('pl', (.05, .045, .04), .5, 0, .3, 8.), (X(N-1), Y(N-1)+1.5, top/2)); s = spot((X(N-1)-.2, Y(N-1)+.6, 11.), (X(N-1), Y(N-1)+1.3, top), 0, .30, soft=.12); bm, v = beam((X(N-1), Y(N-1)+1.3, 9.8), .10, 1.15, 9.8-top, .3); area((-4.6, -4.5, 5.5), (0, 1, 1.4), 1.8, 620, (1, .84, .62)); area((5, 3, 4), (0, 2, 1), 1.6, 300, (1, .68, .36)); area((0, -8, 2.5), (0, 0, 1.4), 4, 70); area((-5, 5, 3), (0, 2, 1), 1.6, 130, (.55, .7, 1)); dust(80, (-2, -1, .3), (3, 7, 7), 6, t0=0, t1=90, speed=.02); c = Cam(44, 3.)
    def step(t):
        for o, a, b, q, rr_ in B: u = io(t, q-.30, q+.34); p = a.lerp(b, u); p.z += math.sin(u*math.pi)*(1.3+.4*rr_); p.y -= math.sin(u*math.pi)*.8; o.location = p; o.rotation_euler = (math.sin(u*math.pi)*.5*rr_, math.sin(u*math.pi)*.35, 0); gk = ss(t, q+.10, q+.50); o.color = (gk, gk, gk, 1)
        L = ss(t, 67.7, 68.4); s.data.energy = 5200*L; v.inputs[1].default_value = .30*L; e = io(t, 66.7, 69.3); w_ = (t-t0)/(t1-t0); c.at(V((-.9+.3*w_, -8.2, 1.7)).lerp(V((-1.7, -5.2, 4.1)), e), V((0, .5, 1.35)).lerp(V((.95, 3.4, 2.75)), e), V((0, 0, 1)).lerp(V((1., 3.6, 2.6)), e))
    bake(t0, t1, step, [(o, ['location', 'rotation_euler', 'color']) for o, *_ in B]+[key(s), (v.id_data, ['nodes["power"].inputs[1].default_value']), (c.o, ['location', 'rotation_euler']), (c.c, ['dof.focus_distance'])])


def cool(hi=int(os.environ.get('COOL', '0'))):
    """at 88 C the card falls from about 1200 to 210 MHz: short bursts with a pause render more frames per hour than running hot"""
    import subprocess
    end = time.time()+12                                                # never wait longer: another job on the card can hold it above the limit for good
    while hi and time.time() < end and int(subprocess.run(['nvidia-smi', '--query-gpu=temperature.gpu', '--format=csv,noheader'], capture_output=True, text=True).stdout) > hi: time.sleep(1)


if __name__ == '__main__':
    n, mode = sys.argv[1:3]; a, b = SPAN[n]; A = sys.argv[3:]
    if mode == 'still': pre, ts = os.path.abspath(A[0]), [float(q) for q in A[1].split(',')]; A = A[2:]
    sc = float(A[0]) if A else .5; spp = int(A[1]) if len(A) > 1 else 48; T = time.time(); s = reset(sc, spp, False, True); globals()[n](a, b); print('set', round(time.time()-T, 1), 's', flush=True)
    if mode == 'still':
        for t in ts: s.frame_set(round(t*FPS)); s.render.filepath = f'{pre}_{t:.2f}.png'; q = time.time(); bpy.ops.render.render(write_still=True); print(n, t, round(time.time()-q, 1), 's', flush=True)
    else:
        f0, f1 = (round(float(q)*FPS) for q in A[2:4]) if len(A) > 3 else (round(a*FPS), round(b*FPS)); od = f"{PRJ}/three/{os.environ.get('OUTD','out')}/{n}"; os.makedirs(od, exist_ok=True)
        for f in range(f0, f1+1):
            p = f'{od}/{f:05d}.png'
            if os.path.exists(p): continue
            cool()
            s.frame_set(f); s.render.filepath = p; bpy.ops.render.render(write_still=True)
        print(n, 'done', f1-f0+1, 'frames', round(time.time()-T), 's', flush=True)
