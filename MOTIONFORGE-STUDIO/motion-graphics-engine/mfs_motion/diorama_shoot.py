"""Shoots one leg of a style 24 film: <python with bpy> diorama_shoot.py job.json. The job says what stands where, how the camera goes and which frames to make.

A film is a chain of legs. In a leg whole sets stand one inside another and one camera flies through them without a cut; two legs meet inside a set that both of them have,
with the camera at the same spot of it, or under a flash. So a film can go into a telephone in one place and come out of a small one in another."""
import json
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import numpy as np  # noqa: E402
import diorama_kit as D  # noqa: E402
import diorama_path as Q  # noqa: E402
import diorama_sets as P  # noqa: E402

FAR = 300.  # how far away a set stands that is seen through a glass
PALETTE = {
    "cream": "#fff4e6/type:.16", "cream2": "#e9d8c0/paper", "side": "#8a2ee6/type:.14", "ribbon": "#ffb82e/satin", "gold": "#f0b548/metal", "coin": "#f0b93c/metal", "ink": "#17131f/satin", "bag": "#ff6a3d/paper", "wood": "#6b3a20/wood", "wall": "#1d3f3c", "wall2": "#173431", "boards": "#4a2a1a/wood",
    "counter": "#28544f/satin", "counter2": "#316660/satin", "teal": "#2f9b94/gloss", "pink": "#e6679a/gloss", "brick": "#8a3f2e/brick", "stone": "#c9bdad/paper", "cobble": "#55525c/cobble", "leaf": "#3f7a46", "leaf2": "#2c5b3a", "far": "#141c36",
    "blush": "#f2a7a0", "coral": "#ef7f72/paper", "sun": "#ffc65a/paper", "night": "#1a1040", "night2": "#120a30/gloss", "step": "#3b1f8f/satin", "candy": "#ee2a7b/type:.2", "red": "#e02d3c/gloss", "glow": "#ffd98a/glow:4", "neon": "#ff5fa8/glow:6",
}


def hop(keys, sets):
    """A thing that hops from key to key: [{"t", "set", "at", "size", "hop"}]."""
    q = [(k["t"], np.array(sets[k["set"]]["at"]) + np.array(k["at"]) * sets[k["set"]]["size"], k.get("size", 1.) * sets[k["set"]]["size"], k.get("hop", .9)) for k in keys]

    jumps = [k["t"] for k in keys if k.get("jump")]

    def f(t):
        r = g(t)
        for a in jumps:  # on the spot, when it is meant
            if 0 < t - a < .3:
                r = {**r, "at": (*r["at"][:2], r["at"][2] + .32 * size * math.sin(math.pi * (t - a) / .3))}
        return r

    size = q[0][2]

    def g(t):
        if t <= q[0][0] or len(q) == 1:
            return {"at": tuple(q[0][1]), "size": q[0][2]}
        for a, b in zip(q, q[1:]):
            if t < b[0]:
                k = (t - a[0]) / (b[0] - a[0])
                n = max(1, round((b[0] - a[0]) / .34)) if np.linalg.norm(b[1] - a[1]) > .01 else 0
                p = a[1] + (b[1] - a[1]) * k
                j = (k * n) % 1 if n else 0
                s = a[2] + (b[2] - a[2]) * k
                y = math.sin(math.pi * j)
                return {"at": (p[0], p[1], p[2] + b[3] * s * y), "size": (s * (1 - .06 * y), s, s * (.9 + .18 * y) if n else s)}
        return {"at": tuple(q[-1][1]), "size": q[-1][2]}
    return f


def acts(q):
    """What a word does besides coming and going: {"kind", "at": second}."""
    a = q.get("act")
    if not a:
        return None
    t0, kind = a["at"], a["kind"]

    def f(t, i, n):
        u = t - t0
        if u <= 0:
            return {}
        if kind == "bounce":  # it jumps when it is said
            v = u - i * .04
            return {"up": .34 * math.sin(math.pi * D.cl(v / .24)) if v > 0 else 0., "size": 1 + .10 * math.sin(math.pi * D.cl(v / .24))}
        if kind == "fall":  # it topples over backwards
            return {"turn": (-1.5 * D.back((u - i * .05) / .3, .6) if u > i * .05 else 0., 0, 0)}
        if kind == "leave":  # it hops off to the camera
            return {"on": (0, -5 * max(0, u - i * .05) ** 1.6), "up": abs(math.sin(u * 9)) * .4}
        if kind == "shiver":
            return {"turn": (0, .05 * math.sin(50 * u + i) * math.exp(-4 * u), 0)}
        return {}
    return f


def main(job):
    t0 = time.time()
    fps, first, last = job["fps"], job["first"], job["last"]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    S = bpy.context.scene
    K = D.Kit(S, {**PALETTE, **job.get("palette", {})}, job["letters"])
    K.thing = job.get("thing")
    roots = []
    for q in job["sets"]:
        if q.get("through"):  # it stands elsewhere, as large as it is, and is seen through the glass
            K.root = None
            K.glass(q["at"], q["size"], q["through"], (0, FAR * len(roots), 0))
            roots.append(K.set((0, FAR * len(roots), 0), 1.))
        else:
            roots.append(K.set(q["at"], q["size"]))
        P.SETS[q["set"]](K, q)
    for q in job["words"]:
        K.root, K.size = roots[q["set"]], roots[q["set"]].scale[0]
        K.word(q["text"], q["at"], q["size"], q.get("come"), q.get("go"), tuple(q.get("m", ("cream", "side"))), tuple(q.get("turn", (0, 0, 0))), how=q.get("how", "grow"), act=acts(q), stand=q.get("stand"), fit=q.get("fit"), tall=q.get("tall"))
    K.root = None
    if job.get("bag"):
        go = hop(job["bag"], job["sets"])
        near = [q for q in job["sets"] if q.get("through") and any(job["sets"][k["set"]] is q for k in job["bag"])]

        def inside(t, q):
            p = go(t)
            return [(a - b) / q["size"] for a, b in zip(p["at"], q["at"])], p["size"]
        for q in [None] + near:  # in front of the glass, and behind it

            def f(t, q=q):
                p = go(t)
                if q is None:
                    return {**p, "size": 0.} if any(inside(t, x)[0][1] > .1 for x in near) else p
                at, n = inside(t, q)
                far = roots[job["sets"].index(q)].location
                n = tuple(v / q["size"] for v in n) if isinstance(n, tuple) else n / q["size"]
                return {"at": tuple(a + b for a, b in zip(at, far)), "size": 0. if at[1] < -.5 else n}
            g = K.group()
            K.bag((0, 0, 0), under=g)
            K.move(g, f)
    # the camera: every key is said in the measure of the set it is in
    from mathutils import Matrix, Vector
    cam = bpy.data.cameras.new("c")
    co = bpy.data.objects.new("c", cam)
    S.collection.objects.link(co)
    S.camera = co
    way = Q.way(job["camera"], job["sets"])
    cam.sensor_fit, cam.sensor_height, cam.clip_start, cam.clip_end = "VERTICAL", 36, .01, 200
    cam.dof.use_dof = True
    cam.shift_y = -job.get("lift", .06)  # everything stands higher on the picture: below it the apps write
    for n in range(first - 2, last + 3):
        q = Q.along(*way, n / fps)
        e, l = Vector(q[:3]), Vector(q[3:6])
        r = (l - e).to_track_quat("-Z", "Y")
        co.location, co.rotation_euler = e, (r.to_matrix() @ Matrix.Rotation(q[7], 3, "Z")).to_euler("XYZ", co.rotation_euler)
        cam.lens, cam.dof.focus_distance, cam.dof.aperture_fstop = q[8], (l - e).length, job.get("fstop", 1.4) / math.exp(q[6])
        for x, p in ((co, "location"), (co, "rotation_euler"), (cam, "lens"), (cam, "dof.focus_distance"), (cam, "dof.aperture_fstop")):
            x.keyframe_insert(p, frame=n)
    K.bake(first, last, fps)
    w = bpy.data.worlds.new("w")
    S.world = w
    w.use_nodes = True
    b = w.node_tree.nodes["Background"].inputs
    b[0].default_value, b[1].default_value = D.lin(job.get("sky", "#0b1638")), job.get("air", .5)
    R = S.render
    R.engine = "CYCLES"
    C = S.cycles
    C.device, C.samples, C.use_denoising, C.denoiser = "CPU", job["samples"], True, "OPENIMAGEDENOISE"
    C.use_adaptive_sampling, C.adaptive_threshold, C.adaptive_min_samples = True, job.get("noise", .05), 8
    C.max_bounces, C.diffuse_bounces, C.glossy_bounces, C.transmission_bounces = 4, 2, 2, 2
    C.sample_clamp_indirect, C.caustics_reflective, C.caustics_refractive, C.use_animated_seed = 4., False, False, True
    R.resolution_x, R.resolution_y, R.fps = *job["size"], round(fps)
    R.use_persistent_data, R.use_motion_blur, R.motion_blur_shutter = True, job.get("blur", True), .5
    R.image_settings.file_format, R.image_settings.quality = "JPEG", 97
    S.view_settings.view_transform, S.view_settings.look, S.view_settings.exposure = "AgX", "AgX - Medium High Contrast", job.get("exposure", .55)
    if job.get("threads"):
        R.threads_mode, R.threads = "FIXED", job["threads"]
    print("BUILT", round(time.time() - t0, 1), flush=True)
    for n in job.get("frames") or range(first, last + 1):
        out = os.path.join(job["out"], f"{n:05d}.jpg")
        if os.path.exists(out):
            continue
        S.frame_set(n)
        R.filepath = out + ".part.jpg"
        t = time.time()
        bpy.ops.render.render(write_still=True)
        os.replace(out + ".part.jpg", out)
        print("FRAME", n, round(time.time() - t, 1), flush=True)


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as f:
        main(json.load(f))
