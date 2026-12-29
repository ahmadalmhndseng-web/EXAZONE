"""The workshop of style 24: materials, things and lights for miniature sets. It runs inside Blender's own Python (see diorama_shoot), never inside the studio's."""
import math
import random

import bpy

TAU = 2 * math.pi


def cl(x, a=0., b=1.): return a if x < a else b if x > b else x
def ez(x): x = cl(x); return x * x * (3 - 2 * x)
def back(x, k=1.7): x = cl(x) - 1; return 1 + x * x * ((k + 1) * x + k)
def lin(h): return [((c + .055) / 1.055) ** 2.4 if c > .04 else c / 12.92 for c in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))] + [1.]
def mix(a, b, k): return "#" + "".join(f"{round(int(a[i:i + 2], 16) * (1 - k) + int(b[i:i + 2], 16) * k):02x}" for i in (1, 3, 5))


class Kit:
    """What a set is built with. Everything goes under one parent, so that a set can stand small inside another."""

    def __init__(self, scene, pal, letters):
        self.scene, self.pal, self.letters = scene, pal, letters
        self.mats, self.meshes, self.moves, self.root, self.thing = {}, {}, [], None, None

    # --- a set ---------------------------------------------------------------------------------------------------------
    def set(self, at=(0, 0, 0), size=1.):
        self.root = bpy.data.objects.new("set", None)
        self.root.location, self.root.scale, self.size = at, (size,) * 3, size
        self.scene.collection.objects.link(self.root)
        return self.root

    def put(self, data, m=None, at=(0, 0, 0), turn=(0, 0, 0), size=(1, 1, 1), under=None):
        o = bpy.data.objects.new("thing", data)
        self.scene.collection.objects.link(o)
        o.parent = under or self.root
        o.location, o.rotation_euler, o.scale = at, turn, size if isinstance(size, (tuple, list)) else (size,) * 3
        if m is not None and not len(data.materials):
            for x in m if isinstance(m, (tuple, list)) else [m]:
                data.materials.append(self.mat(x))
        return o

    def group(self, at=(0, 0, 0), under=None):
        return self.put(None, at=at, under=under)

    def move(self, o, f):
        """f(t) gives any of at, turn, size (one number or three), energy."""
        self.moves.append((o, f))
        return o

    def bake(self, first, last, fps):
        for o, f in self.moves:
            for n in range(first - 2, last + 3):
                q = f(n / fps)
                for k, path in (("at", "location"), ("turn", "rotation_euler"), ("size", "scale")):
                    if k in q:
                        v = q[k]
                        setattr(o, path, v if isinstance(v, (tuple, list)) else (max(v, 1e-3),) * 3)
                        o.keyframe_insert(path, frame=n)
                if "energy" in q:
                    o.data.energy = q["energy"]
                    o.data.keyframe_insert("energy", frame=n)

    # --- stuff ---------------------------------------------------------------------------------------------------------
    def mat(self, name):
        """A material by its name: "#rrggbb" plain, "#rrggbb/gloss", /satin, /metal, /cloth, /glow:3, /wood, /brick, /cobble, /tiles, /paper, /flowers; or cream, side, gold ..."""
        if name in self.mats:
            return self.mats[name]
        hexa, _, how = self.pal.get(name, name).partition("/")
        how, _, much = how.partition(":")
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        T, b = m.node_tree, m.node_tree.nodes["Principled BSDF"]
        I, N, L = b.inputs, T.nodes, T.links
        I["Base Color"].default_value = lin(hexa)
        I["Roughness"].default_value = {"gloss": .22, "satin": .4, "metal": .24, "wood": .36, "cobble": .22, "cloth": .9, "paper": .85, "tiles": .25, "glass": .05}.get(how, .55)

        def node(kind, **kw):
            n = N.new("ShaderNode" + kind)
            for k, v in kw.items():
                n.inputs[k].default_value = v
            return n

        def flat(k=1., rough=False):
            """Where a point is on an upright wall (or on the ground), in the units of the set."""
            c, s, j = node("TexCoord"), node("SeparateXYZ"), node("CombineXYZ")
            L.new(c.outputs["Object"], s.inputs[0]); L.new(s.outputs[0], j.inputs[0]); L.new(s.outputs[1 if rough else 2], j.inputs[1])
            q = node("Mapping", Scale=(k, k, k)); L.new(j.outputs[0], q.inputs[0])
            return q.outputs[0]

        def bump(out, k, far=.02):
            q = node("Bump", Strength=k, Distance=far); L.new(out, q.inputs["Height"]); L.new(q.outputs[0], I["Normal"])

        if how == "gloss":
            I["Coat Weight"].default_value = .5
        elif how == "metal":
            I["Metallic"].default_value = .8
        elif how == "type":  # the letters: a little light of their own, so that they are read in the dark
            I["Roughness"].default_value, I["Emission Color"].default_value, I["Emission Strength"].default_value = .4, lin(hexa), float(much or .16)
        elif how == "glow":
            I["Emission Color"].default_value, I["Emission Strength"].default_value = lin(hexa), float(much or 3)
        elif how == "glass":
            I["Transmission Weight"].default_value = 1
        elif how == "cloth":
            I["Sheen Weight"].default_value = .6
            w = node("TexNoise", Scale=60.); bump(w.outputs[0], .25)
        elif how == "paper":
            w = node("TexNoise", Scale=26.); bump(w.outputs[0], .15)
        elif how == "wood":
            I["Coat Weight"].default_value = .25
            c, q, w, r = node("TexCoord"), node("Mapping", Scale=(1.1, 13, 13)), node("TexNoise", Scale=2.6, Detail=4.), node("ValToRGB")
            r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = lin(mix(hexa, "#000000", .5)), lin(mix(hexa, "#ffffff", .10))
            L.new(c.outputs["Object"], q.inputs[0]); L.new(q.outputs[0], w.inputs["Vector"]); L.new(w.outputs[0], r.inputs[0]); L.new(r.outputs[0], I["Base Color"]); bump(w.outputs[0], .12)
        elif how in ("brick", "tiles"):
            w = node("TexBrick", Scale=1., **{"Mortar Size": .022 if how == "brick" else .012, "Brick Width": .62 if how == "brick" else .5, "Row Height": .24 if how == "brick" else .5, "Bias": -.2})
            if how == "tiles":
                w.offset = 0
            w.inputs["Color1"].default_value, w.inputs["Color2"].default_value = lin(hexa), lin(mix(hexa, "#000000", .3 if how == "brick" else .06))
            w.inputs["Mortar"].default_value = lin(mix(hexa, "#1a1210", .55) if how == "brick" else mix(hexa, "#777777", .5))
            L.new(flat(), w.inputs["Vector"]); L.new(w.outputs[0], I["Base Color"]); bump(w.outputs[1], -.6 if how == "brick" else -.3)
        elif how == "cobble":
            w, r = node("TexVoronoi", Scale=2.6), node("ValToRGB")
            w.feature = "DISTANCE_TO_EDGE"
            r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = lin(mix(hexa, "#000000", .7)), lin(hexa)
            r.color_ramp.elements[1].position = .12
            L.new(flat(1., True), w.inputs["Vector"]); L.new(w.outputs[0], r.inputs[0]); L.new(r.outputs[0], I["Base Color"]); bump(r.outputs[0], .5, .05)
        self.mats[name] = m
        return m

    def picture(self, path):
        """A material that shows a picture file (a client's mark)."""
        m = bpy.data.materials.new("picture")
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        i = m.node_tree.nodes.new("ShaderNodeTexImage")
        i.image = bpy.data.images.load(path)
        m.node_tree.links.new(i.outputs[0], b.inputs["Base Color"])
        m.node_tree.links.new(i.outputs[0], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = .5
        self.mats[path] = m
        return path

    def glass(self, at, size, box, far):
        """A sheet w × h with its foot on at: who looks into it looks out at far, where things are 1 / size as large."""
        w, h = box[0] * size / 2, box[1] * size
        o = self.put(self.mesh([(-w, 0, 0), (w, 0, 0), (w, 0, h), (-w, 0, h)], [(0, 1, 2, 3)]), at=at)
        m = bpy.data.materials.new("glass")
        m.use_nodes = True
        N, L = m.node_tree.nodes, m.node_tree.links
        p, a, b, c = N.new("ShaderNodeBsdfRayPortal"), N.new("ShaderNodeVectorMath"), N.new("ShaderNodeVectorMath"), N.new("ShaderNodeVectorMath")
        g = N.new("ShaderNodeNewGeometry")
        a.operation, b.operation, c.operation = "SUBTRACT", "SCALE", "ADD"
        a.inputs[1].default_value, b.inputs["Scale"].default_value, c.inputs[1].default_value = at, 1 / size, far
        L.new(g.outputs["Position"], a.inputs[0]); L.new(a.outputs[0], b.inputs[0]); L.new(b.outputs[0], c.inputs[0]); L.new(c.outputs[0], p.inputs["Position"])
        L.new(p.outputs[0], N["Material Output"].inputs["Surface"])
        o.data.materials.append(m)
        o.visible_shadow = o.visible_diffuse = False
        return o

    # --- shapes --------------------------------------------------------------------------------------------------------
    def mesh(self, V, F, smooth=False, uv=None):
        me = bpy.data.meshes.new("m")
        me.from_pydata(V, [], F)
        if smooth:
            me.polygons.foreach_set("use_smooth", [True] * len(F))
        if uv:
            u = me.uv_layers.new()
            for i, l in enumerate(me.loops):
                u.data[i].uv = uv[l.vertex_index]
        me.update()
        return me

    def box(self, w, d, h, m, at=(0, 0, 0), turn=(0, 0, 0), soft=.02, under=None):
        """Its foot stands on at."""
        x, y = w / 2, d / 2
        me = self.mesh([(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0), (-x, -y, h), (x, -y, h), (x, y, h), (-x, y, h)], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
        o = self.put(me, m, at, turn, under=under)
        if soft:
            b = o.modifiers.new("b", "BEVEL"); b.width, b.segments = min(soft, w / 3, d / 3, h / 3), 2
        return o

    def lathe(self, prof, m, at=(0, 0, 0), turn=(0, 0, 0), seg=36, size=1., under=None):
        """[(radius, height), ...] turned round the upright axis."""
        V = [(r * math.cos(TAU * k / seg), r * math.sin(TAU * k / seg), z) for r, z in prof for k in range(seg)]
        F = [(i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k) for i in range(len(prof) - 1) for k in range(seg)]
        me = self.mesh(V, F, True)
        o = self.put(me, m, at, turn, size, under)
        e = o.modifiers.new("e", "EDGE_SPLIT"); e.split_angle = .7
        return o

    def rod(self, r, h, m, at=(0, 0, 0), turn=(0, 0, 0), seg=24, under=None):
        return self.lathe([(0, 0), (r, 0), (r, h), (0, h)], m, at, turn, seg, under=under)

    def ball(self, r, m, at=(0, 0, 0), size=(1, 1, 1), under=None, seg=24):
        n = seg // 2
        return self.lathe([(r * math.sin(math.pi * i / n), -r * math.cos(math.pi * i / n)) for i in range(n + 1)], m, at, seg=seg, size=size, under=under)

    def tube(self, pts, r, m, at=(0, 0, 0), turn=(0, 0, 0), closed=False, under=None):
        c = bpy.data.curves.new("t", "CURVE")
        c.dimensions, c.bevel_depth, c.bevel_resolution, c.use_fill_caps = "3D", r, 3, True
        s = c.splines.new("POLY"); s.points.add(len(pts) - 1); s.use_cyclic_u = closed
        for a, p in zip(s.points, pts):
            a.co = (*p, 1)
        return self.put(c, m, at, turn, under=under)

    def cutout(self, lines, deep, m, at=(0, 0, 0), turn=(0, 0, 0), soft=.012, under=None, size=1.):
        """Outlines [(x, y)] as a solid body that stands upright and looks at the camera; a line inside another is a hole. m: (front, sides)."""
        key = id(lines), deep, str(m)
        me = self.meshes.get(key)
        if me is None:
            c = bpy.data.curves.new("w", "CURVE")
            c.dimensions, c.fill_mode, c.extrude, c.bevel_depth, c.bevel_resolution = "2D", "BOTH", max(deep / 2 - soft, 1e-3), soft, 2
            for p in lines:
                s = c.splines.new("POLY"); s.points.add(len(p) - 1); s.use_cyclic_u = True
                for a, b in zip(s.points, p):
                    a.co = (b[0], b[1], 0, 1)
            o = bpy.data.objects.new("w", c)
            me = bpy.data.meshes.new_from_object(o)
            bpy.data.objects.remove(o)
            me.materials.clear()
            for x in m if isinstance(m, (tuple, list)) else (m, m):
                me.materials.append(self.mat(x))
            me.polygons.foreach_set("material_index", [0 if p.normal.z > .6 else 1 for p in me.polygons])
            self.meshes[key] = me
        o = self.put(me, None, at, (turn[0] + math.pi / 2, turn[1], turn[2]), size, under)
        return o

    # --- words ---------------------------------------------------------------------------------------------------------
    def word(self, text, at, size, come=None, go=None, m=("cream", "side"), turn=(0, 0, 0), deep=.26, how="grow", act=None, stand=None, fit=None, tall=None):
        """A word whose line rests on at. come, go: the seconds it rises and folds away; None: it stands there from the first and to the last.
        act(t, i, n): extra {"up", "turn", "size", "on"} for its i-th piece. stand: what the block it stands on is made of, tall: how high that is. fit: the widest it may be."""
        q = self.letters[text]
        x0, y0, x1, y1 = q["box"]
        if fit:
            size = min(size, fit / (x1 - x0))
        g = self.group(at)
        g.rotation_euler, g.scale = turn, (size,) * 3
        n = len(q["pieces"])
        whole = self.group(under=g)
        for i, p in enumerate(q["pieces"]):
            px, py = p["at"]
            lines = self.meshes.setdefault(("l", text, i), [[(x - px, y - py) for x, y in l] for l in p["lines"]])
            o = self.cutout(lines, deep, m, (px, 0, py), under=whole)
            if come is None and go is None and not act:
                continue

            def f(t, i=i, px=px, py=py):
                a = 1. if come is None else (t - come - i * .055) / .2
                z = 1. if go is None else 1 - ez((t - go - i * .03) / .14)
                up, s, tilt = 0., (1., 1., 1.), 0.
                if how == "grow":
                    k = back(a) if a > 0 else 0.
                    s = (cl(.55 + .45 * a) if a > 0 else 0., k, cl(a * 2))
                elif how == "drop":
                    up = 0 if a >= 1 else 7.5 * (1 - cl(a)) ** 1.6 if a > 0 else 40.
                    b = (a - 1) * 1.3
                    s = (1 + .10 * math.exp(-5 * b) * math.cos(16 * b), 1 - .16 * math.exp(-5 * b) * math.cos(16 * b), 1.) if a > 1 else (.96, 1.1, 1.)
                e = act(t, i, n) if act else {}
                k = max(z, 1e-3) * e.get("size", 1.)
                r = e.get("turn", (0, 0, 0))
                return {"at": (px + e.get("on", (0, 0))[0], e.get("on", (0, 0))[1], py + up + e.get("up", 0.)), "size": tuple(max(v * k, 1e-3) for v in s), "turn": (math.pi / 2 + r[0], r[1], r[2])}
            self.move(o, f)
        if stand:
            h = tall or .36 * size
            b = self.box((x1 - x0) * size + .3 * size, .62 * size, h, stand, (at[0] + (x0 + x1) / 2 * size, at[1] + .31 * size, at[2] - h), soft=.03)
            if come is not None:
                self.move(b, lambda t: {"size": (1, 1, v) if (v := ez((t - come + .05) / .14) * (1 if go is None else 1 - ez((t - go - .06) / .15))) > .02 else 0.})
        return g

    # --- lights --------------------------------------------------------------------------------------------------------
    def light(self, kind, at, power, colour, size=.3, look=None, on=None):
        l = bpy.data.lights.new("l", kind)
        power *= self.size ** 2
        l.energy, l.color = power, lin(colour)[:3]
        if kind == "AREA":
            l.size = size
        else:
            l.shadow_soft_size = size
        o = self.put(l, at=at)
        if look:
            from mathutils import Vector
            o.rotation_euler = (Vector(look) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
        if on:
            self.move(o, lambda t: {"energy": power * on(t)})
        return o

    # --- things --------------------------------------------------------------------------------------------------------
    def phase(self, r, k, n=48):
        """The outline of a coin of which only a part is left: k = 1 all of it, 0 half, -.6 a sickle."""
        c = 0 if k > 0 else .10  # a sickle has blunt tips
        a = [(r * math.sin(math.pi * (c + (1 - 2 * c) * i / n)), r * math.cos(math.pi * (c + (1 - 2 * c) * i / n))) for i in range(n + 1)]
        return a + [(-k * x, y) for x, y in (a[::-1] if c else a[::-1][1:-1])] if k < 1 else [(r * math.cos(TAU * i / 72), r * math.sin(TAU * i / 72)) for i in range(72)]

    def coin(self, r, k, at, turn=(0, 0, 0), m=("coin", "gold"), deep=.16, under=None):
        g = self.group(at, under)
        g.rotation_euler = turn
        self.cutout([self.phase(r, k)], deep * r, m, soft=.05 * r, under=g)
        if k >= 1:
            ring = self.phase(r * .80, 1)
            self.cutout([ring, [(x * .9, y * .9) for x, y in ring]], deep * r * 1.35, ("gold", "gold"), soft=.02 * r, under=g)
            self.cutout([[(r * .34 * (1 if i % 2 else .42) * math.sin(math.pi * i / 5), r * .34 * (1 if i % 2 else .42) * -math.cos(math.pi * i / 5)) for i in range(10)]], deep * r * 1.35, ("gold", "gold"), soft=.02 * r, under=g)
        return g

    def hero(self, r, o, at, turn=(0, 0, 0), m=("coin", "gold")):
        """What comes back in every place: the coin that wanes, or the client's product, which is a different thing in each place and itself at the start and at the end."""
        q = self.thing
        if not q:
            return self.coin(r, o.get("coin", 1), at, turn, m)
        whole = o.get("coin", 1) >= 1
        own = self.shown(q) if whole else {"street": "#ffcf73/glow:1.0", "gift": "gold", "studio": "coin", "screen": "candy"}.get(o["set"], "coin")
        tall = r * 2.5
        g = self.group(at)
        g.rotation_euler = turn
        self.cutout(q["lines"], .12, (own, "cream" if whole else own), (0, 0, -tall / 2), size=tall, under=g)
        return g

    def shown(self, q):
        """The product's own picture on the front of its body."""
        name = "own:" + q["file"]
        if name not in self.mats:
            m = bpy.data.materials.new("own")
            m.use_nodes = True
            N, L = m.node_tree.nodes, m.node_tree.links
            c, p, i, b = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeMapping"), N.new("ShaderNodeTexImage"), N["Principled BSDF"]
            i.image, i.extension = bpy.data.images.load(q["file"]), "EXTEND"
            sx, sy, x, y = q["map"]
            p.inputs["Scale"].default_value, p.inputs["Location"].default_value = (sx, sy, 1), (x, y, 0)
            L.new(c.outputs["Object"], p.inputs[0]); L.new(p.outputs[0], i.inputs[0]); L.new(i.outputs[0], b.inputs["Base Color"]); L.new(i.outputs[0], b.inputs["Emission Color"])
            b.inputs["Emission Strength"].default_value, b.inputs["Roughness"].default_value = .35, .35
            self.mats[name] = m
        return name

    def bag(self, at, size=1., under=None):
        """The customer: a small shopping bag with a face to the camera."""
        g = self.group(at, under)
        g.scale = (size,) * 3
        b = self.group(under=g)
        w, d, h, u = .42, .22, .95, .06
        me = self.mesh([(-w, -d, 0), (w, -d, 0), (w, d, 0), (-w, d, 0), (-w - u, -d, h), (w + u, -d, h), (w + u, d, h), (-w - u, d, h)], [(3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
        o = self.put(me, "bag", under=b); s = o.modifiers.new("s", "SOLIDIFY"); s.thickness = .02
        for y in (-d, d):
            self.tube([(.22 * math.cos(math.pi * i / 14), y, h - .06 + .36 * math.sin(math.pi * i / 14)) for i in range(15)], .026, "cream", under=b)
        for x in (-.15, .15):
            self.ball(.052, "#1b1420/gloss", (x, -d - .02, .56), (1, .5, 1.25), b, 14)
        self.box(.5, .02, .1, "#ffffff/paper", (0, -d - .012, .12), soft=.004, under=b)
        return b

    def phone(self, w, h, at, size=1., under=None, colour="#1c1a24/gloss"):
        """A telephone that stands upright; its screen is a hole of w × h whose foot is on at."""
        g = self.group(at, under)
        g.scale = (size,) * 3

        def rr(a, b, r, z):
            return [(x + r * math.cos(k), z + y + r * math.sin(k)) for x, y, k0 in ((a - r, b - r, 0), (r - a, b - r, 1), (r - a, r - b, 2), (a - r, r - b, 3)) for k in [math.pi / 2 * (k0 + i / 10) for i in range(11)]]
        e = .16
        self.cutout([rr(w / 2 + e, h / 2 + e, .5, h / 2), rr(w / 2, h / 2, .36, h / 2)], .42, (colour, "#8d8a99/metal"), soft=.05, under=g)
        self.cutout([rr(.42, .11, .109, h - .3)], .06, ("#050507/gloss", "#050507/gloss"), (0, -.12, 0), under=g)
        return g

    def lamp(self, at, drop=1.2, colour="#7a2fd6/gloss", power=60, on=None):
        x, y, z = at
        self.rod(.02, drop, "#1a1412", (x, y, z + .3))
        self.lathe([(.05, .34), (.12, .32), (.2, .2), (.44, 0), (.42, 0), (.18, .18), (.1, .28)], colour, at)
        self.ball(.13, "#ffd9a0/glow:14", (x, y, z + .06), seg=16)
        return self.light("POINT", (x, y, z - .15), power, "#ffbe78", .16, on=on)

    def jar(self, at, m, r=.2, h=.5):
        self.lathe([(0, 0), (r, 0), (r * 1.04, h * .1), (r * 1.04, h * .75), (r * .7, h * .9), (r * .7, h)], m, at)
        self.lathe([(0, h), (r * .8, h), (r * .8, h * 1.16), (0, h * 1.16)], "gold", at)

    def sky(self, n, y, w, h, z0=6., seed=3):
        d = random.Random(seed)
        for _ in range(n):
            s = d.choice((.03, .04, .06, .09))
            self.ball(s, "#fff6e0/glow:5", (d.uniform(-w, w), y, d.uniform(z0, h)), seg=8)
