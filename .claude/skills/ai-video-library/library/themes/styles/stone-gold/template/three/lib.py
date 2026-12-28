"""Real 3D scenes for the edit: Blender (Cycles) as a Python module. Times are seconds on the film's own clock."""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix, Euler
HERE = os.path.dirname(os.path.abspath(__file__)); PRJ = os.path.dirname(HERE); FPS = 30
clamp = lambda x, a=0., b=1.: max(a, min(b, x))
def ss(t, a, b): u = clamp((t-a)/(b-a)); return u*u*(3-2*u)                     # smooth
def eo(t, a, d, p=3): return 1-(1-clamp((t-a)/d))**p                            # fast start, soft landing
def ei(t, a, d, p=2): return clamp((t-a)/d)**p
def io(t, a, b): u = clamp((t-a)/(b-a)); return u**3*(u*(u*6-15)+10)
mixv = lambda a, b, u: tuple(x+(y-x)*u for x, y in zip(a, b))
GOLD = (1., .66, .24); CREAM = (.86, .78, .66); BLUSH = (.62, .26, .25)


def reset(scale=.5, spp=48, alpha=False, blur=True):
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; r = s.render; r.engine = 'CYCLES'; c = s.cycles
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for d in p.devices: d.use = d.type == 'OPTIX'
    c.device = 'GPU'; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = .03; c.use_denoising = True; c.denoiser = 'OPTIX'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    c.max_bounces = 8; c.diffuse_bounces = 3; c.glossy_bounces = 4; c.transmission_bounces = 8; c.transparent_max_bounces = 12; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 4; c.blur_glossy = .5
    r.resolution_x, r.resolution_y = 1080, 1920; r.resolution_percentage = int(scale*100); r.fps = FPS; r.use_persistent_data = os.environ.get('KEEP', '1') == '1'; r.use_motion_blur = blur; r.motion_blur_shutter = .5; r.film_transparent = alpha
    r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA' if alpha else 'RGB'; r.image_settings.compression = 15
    s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.010, .010, .012, 1); return s


# ---------- materials
def mat(name, col, rough=.5, metal=0., bump=0., scale=8., var=0., **kw):
    m = bpy.data.materials.new(name); m.use_nodes = True; n = m.node_tree.nodes; l = m.node_tree.links; b = n['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    for k, v in kw.items(): b.inputs[k.replace('_', ' ')].default_value = v
    if bump or var:
        tc = n.new('ShaderNodeTexCoord'); oi = n.new('ShaderNodeObjectInfo'); ad = n.new('ShaderNodeVectorMath'); ad.operation = 'ADD'; l.new(tc.outputs['Object'], ad.inputs[0]); mu = n.new('ShaderNodeVectorMath'); mu.operation = 'SCALE'; mu.inputs['Scale'].default_value = 40; l.new(oi.outputs['Random'], mu.inputs[0]); l.new(mu.outputs[0], ad.inputs[1])
        no = n.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = scale; no.inputs['Detail'].default_value = 9; no.inputs['Roughness'].default_value = .66; l.new(ad.outputs[0], no.inputs['Vector'])
    if bump: bu = n.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = bump; bu.inputs['Distance'].default_value = .03; l.new(no.outputs['Fac'], bu.inputs['Height']); l.new(bu.outputs[0], b.inputs['Normal'])
    if var:
        n2 = n.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = scale*.22; n2.inputs['Detail'].default_value = 6; l.new(ad.outputs[0], n2.inputs['Vector']); cr = n.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = .32; cr.color_ramp.elements[1].position = .70; cr.color_ramp.elements[0].color = (*[c*(1-var) for c in col], 1); cr.color_ramp.elements[1].color = (*[min(1, c*(1+var)) for c in col], 1); l.new(n2.outputs['Fac'], cr.inputs[0]); l.new(cr.outputs[0], b.inputs['Base Color'])
    return m


def stone(name='stone', gold=False):
    """dark carved stone; with gold=True the object's colour alpha (obj.color[0]) turns it to polished gold"""
    m = mat(name, (.27, .255, .245), .78, 0, .5, 9., .34)
    if gold:
        n = m.node_tree.nodes; l = m.node_tree.links; b = n['Principled BSDF']; o = next(x for x in n if x.type == 'OUTPUT_MATERIAL'); g = n.new('ShaderNodeBsdfPrincipled'); g.inputs['Base Color'].default_value = (*GOLD, 1); g.inputs['Metallic'].default_value = 1; g.inputs['Roughness'].default_value = .24; oi = n.new('ShaderNodeObjectInfo'); sp = n.new('ShaderNodeSeparateColor'); l.new(oi.outputs['Color'], sp.inputs[0]); mx = n.new('ShaderNodeMixShader'); l.new(sp.outputs[0], mx.inputs[0]); l.new(b.outputs[0], mx.inputs[1]); l.new(g.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], o.inputs[0])
    return m


def gold(r=.2, b=.05): return mat('gold', GOLD, r, 1., b, 30.)
def emit(col, k, name='em'):
    m = bpy.data.materials.new(name); m.use_nodes = True; n = m.node_tree.nodes; n.clear(); e = n.new('ShaderNodeEmission'); e.inputs[0].default_value = (*col, 1); e.inputs[1].default_value = k; o = n.new('ShaderNodeOutputMaterial'); m.node_tree.links.new(e.outputs[0], o.inputs[0]); return m
def glass(rough=.0, col=(1, 1, 1)):
    """thin clear glass: lets light straight through, so lamps inside it still light the set"""
    m = bpy.data.materials.new('glass'); m.use_nodes = True; n = m.node_tree.nodes; l = m.node_tree.links; n.clear(); o = n.new('ShaderNodeOutputMaterial'); t = n.new('ShaderNodeBsdfTransparent'); t.inputs[0].default_value = (*col, 1); g = n.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value = rough+.015; f = n.new('ShaderNodeLayerWeight'); f.inputs[0].default_value = .22; x = n.new('ShaderNodeMixShader'); l.new(f.outputs['Fresnel'], x.inputs[0]); l.new(t.outputs[0], x.inputs[1]); l.new(g.outputs[0], x.inputs[2]); l.new(x.outputs[0], o.inputs[0]); return m
def floor(z=0., col=(.018, .017, .017), rough=.22):
    m = mat('floor', col, rough, 0, .10, 3.); bpy.ops.mesh.primitive_plane_add(size=120, location=(0, 0, z)); o = bpy.context.object; o.data.materials.append(m)
    n = m.node_tree.nodes; l = m.node_tree.links; no = n.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 26; no.inputs['Detail'].default_value = 8; mr = n.new('ShaderNodeMapRange'); mr.inputs[1].default_value = .3; mr.inputs[2].default_value = .75; mr.inputs[3].default_value = rough*.6; mr.inputs[4].default_value = rough*1.8; l.new(no.outputs['Fac'], mr.inputs[0]); l.new(mr.outputs[0], n['Principled BSDF'].inputs['Roughness']); return o


# ---------- geometry
def link(name, me, m=None, loc=(0, 0, 0)):
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); o.location = loc
    if m: o.data.materials.append(m) if not o.data.materials else None
    return o
def box(w, d, h, bev=.03, m=None, loc=(0, 0, 0), seg=3, name='box'):
    b = bmesh.new(); bmesh.ops.create_cube(b, size=1); bmesh.ops.scale(b, vec=(w, d, h), verts=b.verts)
    if bev: bmesh.ops.bevel(b, geom=b.edges[:], offset=bev, segments=seg, profile=.6, affect='EDGES')
    me = bpy.data.meshes.new(name); b.to_mesh(me); b.free(); [setattr(p, 'use_smooth', bev > .05) for p in me.polygons]; return link(name, me, m, loc)
def lathe(pts, m=None, seg=64, loc=(0, 0, 0), name='lathe'):
    v = [(r*math.cos(k*math.tau/seg), r*math.sin(k*math.tau/seg), z) for r, z in pts for k in range(seg)]; f = [(i*seg+k, i*seg+(k+1) % seg, (i+1)*seg+(k+1) % seg, (i+1)*seg+k) for i in range(len(pts)-1) for k in range(seg)]
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.update(); [setattr(p, 'use_smooth', True) for p in me.polygons]; return link(name, me, m, loc)
FT = {}
def font(f):
    if f not in FT: FT[f] = bpy.data.fonts.load(f'{PRJ}/fonts/{f}.ttf')
    return FT[f]
def text(txt, size=1., depth=.05, f='Anton', bev=.0, m=None, loc=(0, 0, 0), width=None, space=1.0, line=.95, mesh=True, res=8):
    """upright text facing -Y, centred"""
    c = bpy.data.curves.new('t', 'FONT'); c.body = txt; c.font = font(f); c.size = size; c.extrude = depth/2; c.bevel_depth = bev; c.bevel_resolution = 3; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.space_character = space; c.space_line = line; c.resolution_u = res
    o = bpy.data.objects.new('t', c); bpy.context.collection.objects.link(o); bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); xs = [v.co.x for v in me.vertices]; ys = [v.co.y for v in me.vertices]; k = width/(max(xs)-min(xs)) if width else 1; cx, cy = (max(xs)+min(xs))/2, (max(ys)+min(ys))/2
    me.transform(Matrix.Rotation(math.pi/2, 4, 'X')@Matrix.Diagonal((k, k, 1, 1))@Matrix.Translation((-cx, -cy, 0))); me.update(); o = link('text', me, None, loc); me.materials.clear(); m and me.materials.append(m); return o
ENG = {}
def ink(m):
    '''what the carved letters are made of: near-black in stone, dark bronze in gold'''
    k = 'inkG' if m and m.name.startswith('goldw') else 'ink'; return bpy.data.materials.get(k) or mat(k, (.055, .026, .008) if k == 'inkG' else (.006, .006, .007), .6)
def backdrop(y=6.5, power=500, col=(1, .60, .30), x=0, z=0., tint=(.075, .062, .056), gz=0.):
    '''plaster wall behind the set with a warm glow rising from the floor, so the dark has depth'''
    m = mat('plaster', tint, .85, 0, .30, 1.6, .25); o = box(60, .2, 30, 0, m, (0, y, 14+gz)); l = area((x, y-1.5, gz+.25), (x, y+.9, gz+3.6+z), 4.5, power, col, .5, spread=2.4); return o, l
def slab(txt, w=3.2, d=.95, h=1.1, m=None, fit=.86, tall=.60, cut=.055, bev=.035, f='Anton', line=.9):
    """a block of stone with the words carved into its front; same words share one mesh"""
    k = (txt, w, d, h, m.name if m else '')
    if k not in ENG:
        o = box(w, d, h, bev, None); t = text(txt, 1., .5, f, line=line, res=6, m=ink(m)); o.data.materials.append(m); dx = t.dimensions; bpy.context.view_layer.update(); xs = [v.co.x for v in t.data.vertices]; zs = [v.co.z for v in t.data.vertices]; s = min(w*fit/(max(xs)-min(xs)), h*tall/(max(zs)-min(zs))); t.data.transform(Matrix.Diagonal((s, 1, s, 1))); t.location = (0, -d/2-.25+cut, 0)
        b = o.modifiers.new('b', 'BOOLEAN'); b.object = t; b.operation = 'DIFFERENCE'; b.solver = 'EXACT'; b.material_mode = 'TRANSFER'; bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); [setattr(p, 'use_smooth', False) for p in me.polygons]; bpy.data.objects.remove(t); bpy.data.objects.remove(o); ENG[k] = me
    return link('slab', ENG[k])


# ---------- light, camera, motion
def area(loc, target, size, power, col=(1, .86, .66), sy=None, cam=False, spread=math.pi):
    l = bpy.data.lights.new('a', 'AREA'); l.energy = power; l.color = col; l.size = size; l.spread = spread
    if sy: l.shape = 'RECTANGLE'; l.size_y = sy
    o = bpy.data.objects.new('a', l); bpy.context.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(target)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = cam; return o
def spot(loc, target, power, angle=.5, col=(1, .84, .60), blend=.35, soft=.12):
    l = bpy.data.lights.new('s', 'SPOT'); l.energy = power; l.color = col; l.spot_size = angle; l.spot_blend = blend; l.shadow_soft_size = soft; o = bpy.data.objects.new('s', l); bpy.context.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(target)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
def point(loc, power, col=(1, .7, .35), soft=.05): l = bpy.data.lights.new('p', 'POINT'); l.energy = power; l.color = col; l.shadow_soft_size = soft; o = bpy.data.objects.new('p', l); bpy.context.collection.objects.link(o); o.location = loc; return o
def beam(top, r0, r1, height, k=.35, col=(1, .82, .56)):
    """visible light shaft: soft cone, brightest at the lamp"""
    m = bpy.data.materials.new('beam'); m.use_nodes = True; n = m.node_tree.nodes; l = m.node_tree.links; n.clear(); o = n.new('ShaderNodeOutputMaterial'); e = n.new('ShaderNodeEmission'); e.inputs[0].default_value = (*col, 1); t = n.new('ShaderNodeBsdfTransparent'); a = n.new('ShaderNodeAddShader'); lw = n.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .5; inv = n.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1; l.new(lw.outputs['Facing'], inv.inputs[1]); pw = n.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 2.6; l.new(inv.outputs[0], pw.inputs[0])
    g = n.new('ShaderNodeTexCoord'); sx = n.new('ShaderNodeSeparateXYZ'); l.new(g.outputs['Generated'], sx.inputs[0]); q = n.new('ShaderNodeMath'); q.operation = 'POWER'; q.inputs[1].default_value = 1.5; l.new(sx.outputs[2], q.inputs[0]); mu = n.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; l.new(pw.outputs[0], mu.inputs[0]); l.new(q.outputs[0], mu.inputs[1]); v = n.new('ShaderNodeMath'); v.operation = 'MULTIPLY'; v.inputs[1].default_value = k; v.name = 'power'; l.new(mu.outputs[0], v.inputs[0]); l.new(v.outputs[0], e.inputs[1]); l.new(e.outputs[0], a.inputs[0]); l.new(t.outputs[0], a.inputs[1]); l.new(a.outputs[0], o.inputs[0])
    c = lathe([(r1, 0), (r0, height)], m, 96, (top[0], top[1], top[2]-height), 'beam'); c.visible_shadow = False; c.visible_diffuse = False; return c, v
def dust(n, lo, hi, seed=1, r=.0045, k=2.2, speed=.18, t0=0, t1=8):
    """specks of dust drifting in the light"""
    R = random.Random(seed); m = emit((1, .85, .6), k, 'dust'); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=r); b = bpy.context.object; b.data.materials.append(m); out = []
    for i in range(n):
        o = bpy.data.objects.new('d', b.data); bpy.context.collection.objects.link(o); p = [R.uniform(a, c) for a, c in zip(lo, hi)]; s = R.uniform(.4, 1.5); o.scale = (s, s, s); v = [R.uniform(-1, 1)*speed, R.uniform(-1, 1)*speed, R.uniform(-1.2, .3)*speed]; o.visible_shadow = False
        for q, t in ((0, t0), (1, t1)): o.location = [a+c*(t-t0) for a, c in zip(p, v)]; o.keyframe_insert('location', frame=t*FPS)
        out.append(o)
    b.hide_render = True; return out
class Cam:
    def __init__(s, lens=50, f=2.8): c = bpy.data.cameras.new('c'); s.o = bpy.data.objects.new('c', c); bpy.context.collection.objects.link(s.o); bpy.context.scene.camera = s.o; c.sensor_fit = 'VERTICAL'; c.sensor_height = 36; c.lens = lens; c.dof.use_dof = f > 0; c.dof.aperture_fstop = max(f, .1); s.c = c
    def at(s, loc, look, focus=None, roll=0., lens=None):
        d = Vector(look)-Vector(loc); e = d.to_track_quat('-Z', 'Y').to_euler(); e.rotate_axis('Z', roll); prev = s.o.rotation_euler.copy(); s.o.location = loc; s.o.rotation_euler = e.to_matrix().to_euler('XYZ', prev); s.c.dof.focus_distance = (Vector(focus)-Vector(loc)).length if focus else d.length
        if lens: s.c.lens = lens
def keyall(items, f):
    for o, paths in items:
        if 'location' in paths: o.location.x += 2e-5*(f % 2)                    # never perfectly still: Cycles' cached scene glitches on the frame where motion stops
        for p in paths: o.keyframe_insert(p, frame=f)
def bake(t0, t1, step, items):
    """call step(t) on every frame and keep the result as keys, so motion blur is real"""
    s = bpy.context.scene; a, b = round(t0*FPS)-1, round(t1*FPS)+1
    for f in range(a, b+1): step(f/FPS); keyall(items, f)
    ids = {o for o, _ in items}
    for o in ids:
        ad = o.animation_data
        if ad and ad.action:
            for fc in ad.action.fcurves:
                for k in fc.keyframe_points: k.interpolation = 'LINEAR'
def chair(m, legs, loc=(0, 0, 0), rz=0.):
    """channel-back velvet tub chair on brass legs; returns its parent"""
    p = bpy.data.objects.new('chair', None); bpy.context.collection.objects.link(p); n = 13; R = .62
    seat = lathe([(0, .74), (.40, .735), (.52, .71), (.565, .65), (.56, .55), (.52, .50), (0, .50)], m, 64); seat.parent = p; base = lathe([(0, .50), (.60, .50), (.63, .46), (.62, .36), (.56, .33), (0, .33)], m, 64); base.parent = p
    for i in range(n):
        a = math.pi*(-.10+1.20*i/(n-1)); r = .108; top = .92+.42*math.sin(math.pi*i/(n-1))**1.1; b = .36
        c = lathe([(0, b), (r*.7, b+.02), (r, b+.09), (r, top-r)]+[(r*math.cos(q*math.pi/12), top-r+r*math.sin(q*math.pi/12)) for q in range(1, 7)], m, 24, (R*math.cos(a), R*math.sin(a), 0)); c.parent = p; c.scale = (1.12, 1.12, 1)
    for x, y in ((-.42, -.36), (.42, -.36), (-.40, .42), (.40, .42)): g = lathe([(.012, 0), (.030, .34)], legs, 20, (x, y, 0)); g.parent = p; f = lathe([(0, 0), (.018, 0), (.018, .02), (0, .02)], legs, 20, (x, y, 0)); f.parent = p
    p.location = loc; p.rotation_euler = (0, 0, rz); return p
VELVET = lambda: mat('velvet', (.50, .19, .20), .82, 0, .12, 60., .12, Sheen_Weight=.9, Sheen_Roughness=.35, Sheen_Tint=(1, .72, .66, 1))
