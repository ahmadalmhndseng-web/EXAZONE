"""Product clip used as the 'client footage'. python scene.py <outdir> <scale%> <samples> <shot:frame-frame> ..."""
import bpy, math, sys, os
out, pct, spp, jobs = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4:]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
def srgb(h):
    c = [int(h[i:i+2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (1,)
def mat(name, color, rough=.4, metal=0, trans=0, ior=1.45, coat=0, emit=0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs
    b["Base Color"].default_value = srgb(color); b["Roughness"].default_value = rough; b["Metallic"].default_value = metal
    b["Transmission Weight"].default_value = trans; b["IOR"].default_value = ior; b["Coat Weight"].default_value = coat
    if emit: b["Emission Color"].default_value = srgb(color); b["Emission Strength"].default_value = emit
    return m
def finish(o, m, bevel=0, seg=6):
    o.data.materials.append(m)
    if bevel:
        b = o.modifiers.new("b", "BEVEL"); b.width = bevel; b.segments = seg; b.limit_method = "ANGLE"
    for p in o.data.polygons: p.use_smooth = True
    return o
def box(size, loc, m, bevel):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = bpy.context.object; o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); return finish(o, m, bevel)
def cyl(r, h, loc, m, bevel=.02, v=96):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, vertices=v); return finish(bpy.context.object, m, bevel, 4)
def ball(r, loc, m):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=64, ring_count=32); return finish(bpy.context.object, m)

cobalt = mat("backdrop", "#1c0d08", .5); plinth = mat("plinth", "#120c0a", .25, coat=1); glass = mat("glass", "#ffffff", .02, trans=1, ior=1.47)
amber = mat("amber", "#ff7a1a", .03, trans=.86, ior=1.34, emit=.12); black = mat("cap", "#0c0b0e", .22, coat=1)
gold = mat("gold", "#ffb454", .18, metal=1); orange = mat("orange", "#ff4d12", .3, coat=.6, emit=.25); lime = mat("black orb", "#17100d", .2, coat=1)

# backdrop: floor and wall in one curved sweep
pts = [(-6, 0)] + [(3 + 2 * math.sin(a), 2 - 2 * math.cos(a)) for a in [i * math.pi / 32 for i in range(17)]] + [(5, 12)]
me = bpy.data.meshes.new("sweep"); n = len(pts)
me.from_pydata([(x, y, z) for x in (-14, 14) for y, z in pts], [], [(i, i + n, i + n + 1, i + 1) for i in range(n - 1)])
o = bpy.data.objects.new("sweep", me); sc.collection.objects.link(o); finish(o, cobalt)

cyl(1.25, .36, (0, 0, .18), plinth, .05); cyl(1.0, .05, (0, 0, .385), orange, .01); cyl(.98, .2, (0, 0, .5), plinth, .04)
bottle = bpy.data.objects.new("bottle", None); sc.collection.objects.link(bottle)
for o in (box((1.18, .56, 1.5), (0, 0, 1.33), glass, .13), box((1.0, .38, 1.12), (0, 0, 1.23), amber, .08), cyl(.2, .16, (0, 0, 2.14), gold, .015),
          cyl(.028, 1.1, (0, 0, 1.45), glass, .004, 24), box((.52, .4, .5), (0, 0, 2.46), black, .05), box((.53, .41, .035), (0, 0, 2.24), gold, .008)):
    o.parent = bottle
orbs = [(ball(r, (0, 0, 0), m), rad, z, ph) for r, m, rad, z, ph in
        [(.22, orange, 1.55, 1.75, .4), (.13, lime, 1.3, 2.7, 2.3), (.3, lime, 1.95, .95, 3.5), (.1, orange, 1.25, 1.2, 5.2), (.16, gold, 1.65, 2.35, 4.4)]]

def area(loc, size, power, color, target=(0, 0, 1.4), sy=None):
    l = bpy.data.lights.new("a", "AREA"); l.energy = power; l.color = srgb(color)[:3]; l.size = size
    if sy: l.shape = "RECTANGLE"; l.size_y = sy
    o = bpy.data.objects.new("a", l); sc.collection.objects.link(o); o.location = loc
    d = __import__("mathutils").Vector(target) - o.location; o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
area((-3.6, -1.2, 3.4), .7, 330, "#ffd9b8", sy=3.4); area((3.4, .9, 2.6), .6, 520, "#ff7a3a", sy=3.8)
area((0, 1.9, 1.5), 1.7, 150, "#ff6a2a"); area((0, -.6, 5.2), 1.6, 120, "#ffe6d0"); area((0, 3.2, .3), 3.4, 260, "#ff4a14", target=(0, 6, 3))
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.10, .05, .03, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .25

cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
r = sc.render; r.engine = "CYCLES"; r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, pct
c = sc.cycles; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = .1; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"
c.max_bounces = 9; c.transmission_bounces = 9; c.glossy_bounces = 4; c.diffuse_bounces = 2; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 6
r.use_persistent_data = True; sc.view_settings.view_transform = "Standard"; r.image_settings.file_format = "PNG"
V = __import__("mathutils").Vector
def pose(shot, f):
    """Everything is a function of the frame number, so any frame can be rendered alone."""
    u = f / 47
    if shot == "a": ang, dist, z, look, lens = -.55 + 1.1 * u, 8.6 - 1.2 * u, 2.5 - .3 * u, (0, 0, 1.55), 50
    else: ang, dist, z, look, lens = .95 - .75 * u, 4.6 - .5 * u, 1.15 + .5 * u, (0, 0, 1.95), 55
    cam.location = (dist * math.sin(ang), -dist * math.cos(ang), z); cam.data.lens = lens
    cam.rotation_euler = (V(look) - cam.location).to_track_quat("-Z", "Y").to_euler()
    bottle.rotation_euler[2] = .25 + 1.5 * u + (1.2 if shot == "b" else 0)
    for o, rad, oz, ph in orbs:
        a = ph + 1.7 * u; o.location = (rad * math.cos(a), rad * math.sin(a), oz + .12 * math.sin(ph * 3 + 4 * u))
os.makedirs(out, exist_ok=True)
for j in jobs:
    shot, rng = j.split(":"); a, b = (rng.split("-") + [rng])[:2]
    for f in range(int(a), int(b) + 1):
        p = os.path.join(out, f"{shot}{f:03d}.png")
        if os.path.exists(p): continue
        pose(shot, f); r.filepath = p; bpy.ops.render.render(write_still=True)
