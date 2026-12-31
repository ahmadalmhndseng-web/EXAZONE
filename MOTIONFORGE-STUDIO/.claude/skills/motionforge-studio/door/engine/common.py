"""What both worlds of style 36 need inside Blender."""
import json
import os
import sys
import time

J = json.load(open(sys.argv[-1], encoding="utf-8"))
sys.path.insert(0, J["kit"])
import bpy  # noqa: E402
from mathutils import Matrix, Vector as V  # noqa: E402,F401

import diorama_kit as D  # noqa: E402

FPS, cl, ez, back, lin = J["fps"], D.cl, D.ez, D.back, D.lin
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
S = bpy.context.scene
K = D.Kit(S, {}, J["letters"])
K.set()
_keep = []


def mix(a, b, k):
    return a + (b - a) * k


def cut(lines, *a, **k):
    _keep.append(lines)  # the kit knows a body by the place of its outline in memory: that place must not be used again
    return K.cutout(lines, *a, **k)


def lines_of(p, x=None, y=None):
    """The outlines of a letter round its own foot (or round x, y)."""
    x, y = p["at"][0] if x is None else x, p["at"][1] if y is None else y
    return [[(a - x, b - y) for a, b in l] for l in p["lines"]]


def photo(q, grey=False):
    """The client's own picture on the front of its body; in the paper world without colour, as in a newspaper."""
    return K.shown({**q, "file": q["grey"] if grey else q["file"]})


def sun(at, look, power, size, colour="#ffffff"):
    l = bpy.data.lights.new("l", "AREA")
    l.energy, l.size, l.color = power, size, lin(colour)[:3]
    o = bpy.data.objects.new("l", l)
    S.collection.objects.link(o)
    o.location, o.rotation_euler = at, (V(look) - V(at)).to_track_quat("-Z", "Y").to_euler()
    return o


def shoot(camera, each, world, exposure, png, bounces, extra=()):
    """Set the camera and everything that moves, then make the pictures that are missing. A picture is written under another name first, so a stopped run leaves no half ones."""
    w = bpy.data.worlds.new("w")
    S.world, w.use_nodes = w, True
    b = w.node_tree.nodes["Background"].inputs
    b[0].default_value, b[1].default_value = lin(world[0]), world[1]
    cam = bpy.data.cameras.new("c")
    co = bpy.data.objects.new("c", cam)
    S.collection.objects.link(co)
    S.camera = co
    cam.sensor_fit, cam.sensor_height, cam.clip_start, cam.clip_end, cam.lens = "VERTICAL", 36, .01, 300, 36
    cam.dof.use_dof = True
    F = J["frames"]
    for n in range(F[0] - 2, F[-1] + 3):
        camera(n / FPS, cam, co)
        for o, p in ((co, "location"), (co, "rotation_euler"), (cam, "dof.focus_distance"), *((x, "location") for x in extra)):
            o.keyframe_insert(p, frame=n)
    K.bake(F[0], F[-1], FPS)
    R, C, W = S.render, S.cycles, J["width"]
    R.engine, C.device, C.samples, C.use_denoising, C.denoiser = "CYCLES", "CPU", J["rays"], True, "OPENIMAGEDENOISE"
    C.use_adaptive_sampling, C.adaptive_threshold, C.adaptive_min_samples = True, .05, min(8, J["rays"])
    C.max_bounces, C.diffuse_bounces, C.glossy_bounces, C.transmission_bounces = bounces
    C.sample_clamp_indirect, C.caustics_reflective, C.caustics_refractive, C.use_animated_seed = 4., False, False, True
    R.resolution_x, R.resolution_y, R.fps, R.threads_mode, R.threads = W, W * 16 // 9, FPS, "FIXED", J["threads"]
    R.use_persistent_data, R.use_motion_blur, R.motion_blur_shutter = True, True, .5
    if png:
        R.film_transparent, R.image_settings.file_format, R.image_settings.color_mode, R.image_settings.compression = True, "PNG", "RGBA", 30
    else:
        R.image_settings.file_format, R.image_settings.quality = "JPEG", 97
    S.view_settings.view_transform, S.view_settings.look, S.view_settings.exposure = "Standard", "None", exposure
    ext = "png" if png else "jpg"
    for n in F:
        out = os.path.join(J["out"], f"{n:05d}.{ext}")
        if os.path.exists(out):
            continue
        if each:
            each(n / FPS)
        S.frame_set(n)
        R.filepath, t = os.path.join(J["out"], f"half-{n:05d}.{ext}"), time.time()
        bpy.ops.render.render(write_still=True)
        os.replace(R.filepath, out)
        print("FRAME", n, round(time.time() - t, 1), flush=True)
