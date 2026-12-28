"""Automatic editor for the one world style ("directing": "world"): the film stands on one ground, and the camera is led from scene to scene.

It needs a voice; footage is not shown, only heard. The brief can name every scene ("scenes"); without that the words pick them.
  say     the word or words it opens with                kind   one of KINDS, "words" if left out
  lines   ["thin line", "*HEAVY LINE"]; left out, the words that are said are set. A heavy line of one word is drawn out to the width of the rest
  below   ["thin line", "*HEAVY LINE"] under the thing
  thing   asset, or {"prop": "clock"|"laptop"|"book"|"eye"}, or {"asset": name}, with: act (world.ACTS), w, tint "#rrggbb"
  go      where the next scene lies: "down" | "left" | "right"      link   what leads there: "line" | "dash" | "none"
  text    what stands on the button (button, click), on the band (eye), or the word itself (rail, name)
  items   count, stairs: ["256GB", ..] as they are said, for stairs also [["16GB", "chip"], ..] with one of world.ICONS
          place: ["area", "building"] as they are said            colours   spin: ["#rrggbb", ..]
The end card is cta {"headline", "button", "handle"}, with brand and the asset "logo". colors: "#ground,#hot", in either order.
"""
import itertools

from mfs_motion import world as W
from mfs_motion.collage import _mix
from mfs_roto.refine import CLEAN_EDGE
from mfs_timeline import timeline as T
from mfs_type.layout import cached, fit_size

from . import brand_director as B
from . import collage_director as C
from . import director as D
from .errors import StudioError
from .pop_director import _asset, _rows
from .scene_director import CONTACT, _find

KINDS = ("open", "words", "button", "count", "rail", "name", "spin", "stairs", "click", "reveal", "eye", "place")
EARLY = 0.10
WAY = ("down", "left", "down", "right")
ABOUT = {"clock": "ساعه وقت دقيقه ثانيه ثواني سرعه time minute hour".split(), "book": "كتاب تفاصيل معلومات شرح دليل book details guide".split()}
SIGN = {"chip": "رام ذاكره تخزين gb tb memory ram".split(), "tag": "سعر خصم دينار عرض price offer".split(), "bulb": "فكره حل idea".split(), "clock": ABOUT["clock"], "eye": "شوف عين نظر see look".split()}


def colours(st, brief):
    """Two colours of the brand: the ground takes the darker one and is darkened until thin type can be read on it, the other one is what glows."""
    from mfs_qc.checks import _lum, _rgb, contrast
    asked = brief.get("colors") or []
    asked = [c.strip() for c in asked.split(",")] if isinstance(asked, str) else list(asked)
    for c in asked:
        if len(c) != 7 or c[0] != "#" or any(x not in "0123456789abcdefABCDEF" for x in c[1:]):
            raise StudioError(f"'{c}' is not a colour. Write colors as #rrggbb")
    pal = st["palette"]
    ground, hot, ink = pal["ground"], pal["hot"], pal["ink"]
    asked = sorted(asked[:2], key=lambda c: _lum(_rgb(c)))
    if len(asked) == 2:
        ground, hot = asked
    elif asked and contrast(_rgb(asked[0]), _rgb(ink)) >= 3:
        ground = asked[0]
        hot = _mix("#ffffff", hot, 0.9) if contrast(_rgb(hot), _rgb(ground)) < 2.4 else hot
    elif asked:
        hot, ground = asked[0], pal["neutral"]
    while contrast(_rgb(_mix(ground, "#ffffff", 0.13)), _rgb(ink)) < 5.2:
        ground = _mix(ground, "#000000", 0.06)
    for _ in range(40):
        if contrast(_rgb(hot), _rgb(ground)) >= 2.8:
            break
        hot = _mix(hot, "#ffffff", 0.06)
    return {"ground": ground, "ink": ink, "hot": hot, "line": _mix(_mix(ground, "#ffffff", 0.62), hot, 0.12)}


# --- type and things in one place ---------------------------------------------------------------------------------

def _width(q):
    b = W.units(q)[1]
    return b[2] - b[0]


def block(rows, wide, F, big=220, small=122):
    """Lines of two weights as one block: (words with x, y from its middle, height, width). A heavy word that is shorter than the rest is drawn out."""
    out = []
    for r in rows:
        font, top = (F["display"], big) if r["main"] else (F["thin"], small)
        q = {"text": r["text"], "font": font, "size": round(min(top, fit_size(r["text"], font, wide, 1.15 * top, 1.0, wrap=False)), 1), "x": 0, "y": 0, "move": "rise", "tone": "ink" if r["main"] else "soft", "main": r["main"],
             "t": r["times"][0], "times": r["times"]}
        out.append(q)
    room = max([_width(q) for q in out], default=0)
    if len(out) == 1:
        room = min(wide, 1.6 * room)
    for q in out:
        w = _width(q)
        if q["main"] and " " not in q["text"] and W.joint(q["text"]) and 1.12 * w < room <= 3.4 * w:
            q["stretch"] = round(room, 1)
    y = 0.0
    for n, q in enumerate(out):
        q["y"] = y
        if n + 1 < len(out):
            y += 0.62 * (q["size"] + out[n + 1]["size"])
    top = (0.55 * out[0]["size"]) if out else 0
    high = y + top + (0.55 * out[-1]["size"] if out else 0)
    for q in out:
        q["y"] = round(q["y"] + top - high / 2, 1)
    return out, high, max([_width(q) if not q.get("stretch") else q["stretch"] for q in out], default=0)


class Plan:
    """The scenes with their places. Everything is measured from the middle of its own scene until `place` puts it on the ground."""
    def __init__(self, brief, F, size, end, assets):
        self.brief, self.F, self.at, self.end, self.assets = brief, F, W.stage(*size), end, assets
        hw, hh = self.at["hw"], self.at["hh"]
        self.k = min(1.0, hh / 960 * 1.1)  # lower pictures have less room
        self.wide = 870 if not self.at["wide"] else 1000
        self.high = 1.50 * hh
        self.sfx = []

    def ding(self, t, name, g):
        self.sfx.append({"t": round(min(max(t, 0), self.end), 3), "name": name, "gain_db": g})

    def thing(self, ask, a, w=None):
        q = ask.get("thing")
        if not q:
            return None
        q = dict(_asset(q))
        if "prop" not in q and q["asset"] in W.SHEETS and q["asset"] not in self.assets:
            q = {**q, "prop": q.pop("asset")}
        if "prop" in q:
            _, _, pw, ph = W.SHEETS.get(q["prop"]) or (0, 0, 1, 1)
            ratio = ph / pw
        else:
            ratio = self.ratio(q["asset"])
        w = q.get("w") or w or {"clock": 420, "laptop": 820, "book": 700, "eye": 680}.get(q.get("prop"), 620)
        w = min(w, 0.56 * self.high / ratio)
        return {**q, "w": round(w * self.k ** 0.3, 1), "h": round(w * self.k ** 0.3 * ratio, 1), "t": round(q.get("t", a + 0.12), 3)}

    def ratio(self, name):
        import skia
        im = skia.Image.open(str(self.assets[name])) if name in self.assets else None
        if im is None:
            raise StudioError(f"The brief names the picture '{name}', which the project does not have. Add it: mfs add P picture.png --as {name}")
        return im.height() / im.width()

    def heap(self, parts, gap=62):
        """Middle of every part when they stand below each other, and the height of all."""
        gap *= self.k
        whole = sum(parts) + gap * (len(parts) - 1)
        y, out = -whole / 2, []
        for h in parts:
            out.append(y + h / 2)
            y += h + gap
        return out, whole

    def scene(self, r, mine, n):
        """One scene: station, words and what comes after. r: {"a", "b", "shot", "ask"}."""
        F, ask, shot, a, b, k = self.F, r["ask"], r["shot"], r["a"], r["b"], self.k
        s, words, extra = {"kind": shot, "t": round(a, 3)}, [], {}
        when = lambda q, d: next((h[0] - 0.05 for h in [_find(mine, q, 0)] if h), d) if q else d
        lines = ask.get("lines")
        own = shot in ("count", "stairs", "place", "rail", "name", "click", "button", "eye")
        if lines is None and not own:
            rows = [dict(q) for st in B.stacks(mine, self.brief, self.style) for q in st["rows"]]
            rows = [{"text": q["text"], "main": bool(q.get("main")), "times": q["times"]} for q in rows][:5]
        else:
            rows = _rows([q for q in lines or [] if q.strip("* ")], mine, a, min(b, a + 1.1) if own else b)  # what is not said stands there before the camera walks on
            if own or any(q.startswith("*") for q in [*(lines or []), *(ask.get("below") or [])]):  # one heavy line at a time: beside a number, a button or a heavy line the others are thin
                asked = [q for q in lines or [] if q.strip("* ")]
                rows = [{**q, "main": p.startswith("*")} for q, p in zip(rows, asked)]
        for q in rows:
            q["times"] = [round(max(a, min(t - EARLY, b - 0.55) if shot == "rail" else t - EARLY), 3) for t in q["times"]]
        used = sum(len(q["times"]) for q in rows)
        read = max([t for q in rows for t in q["times"]], default=a) + 0.4  # what is not said comes after the lines
        rest = mine[used:]
        top, h, w = block(rows, self.wide, F, 220 * k ** 0.5, 122 * k ** 0.5)
        thing = self.thing(ask, a)
        low = _rows([q for q in ask.get("below") or [] if q.strip("* ")], rest, a, b)
        for q in low:
            q["times"] = [round(max(a, t - EARLY), 3) for t in q["times"]]
        foot, h2, w2 = block(low, self.wide, F, 196 * k ** 0.5, 116 * k ** 0.5)
        half = max(w, w2, 300) / 2
        put = lambda qs, y: words.extend({**q, "y": round(q["y"] + y, 1)} for q in qs)

        if shot in ("open", "words", "spin", "reveal"):
            if shot == "spin":
                thing = thing or self.thing({"thing": {"prop": "laptop"}}, a)
                cols = ask.get("colours") or ["#e8dcc6", "#5a6377", "#e9ebee"]
                t0, t1 = a + 0.75, b - 0.25
                step = min(0.80, max(0.55, (t1 - t0) / len(cols)))
                thing["turns"] = [[round(t0 + i * step, 3), q] for i, q in enumerate(cols) if t0 + i * step < b - 0.35]
                thing["spin"] = round(min(0.62, step * 0.92), 3)
                for t, _ in thing["turns"]:
                    self.ding(t + 0.28, "soft_air", -15)
            if shot == "reveal":
                if not thing or "prop" in thing:
                    raise StudioError("A scene of the kind 'reveal' needs thing: a cut-out picture of the project")
                thing["act"] = "ink"
                self.ding(a + 0.46, "ink", -14)
            if thing and (over := h + thing["h"] + h2 + 62 * k * (bool(top) + bool(foot)) - 1.42 * self.at["hh"]) > 0:  # room for the buttons of the apps
                small = max(0.75, 1 - over / thing["h"])
                thing.update(w=round(small * thing["w"], 1), h=round(small * thing["h"], 1))
            parts = [q for q in (h if top else 0, thing["h"] if thing else 0, h2 if foot else 0) if q]
            ys, whole = self.heap(parts or [100])
            ys = iter(ys)
            if top:
                put(top, next(ys))
            if thing:
                thing["y"] = round(next(ys), 1)
                s["thing"] = thing
                half = max(half, thing["w"] / 2)
            if foot:
                put(foot, next(ys))
            if shot == "open":
                for q in words[:3]:
                    q["sheen"] = True
        elif shot in ("button", "click"):
            text = ask.get("text") or " ".join(q["w"].strip(D.PUNCT) for q in (rest or mine))
            big = round(min(136 * k ** 0.5, fit_size(text, F["display"], self.wide - 190, 200, 1.0, wrap=False)), 1)
            q = {"text": text, "font": F["display"], "size": big, "x": 0, "y": 0, "move": "emerge", "tone": "ground" if shot == "click" else "ink", "main": True}
            bw, bh = round(_width(q) + 1.35 * big, 1), round(2.05 * big, 1)
            said = rest or mine
            t = round(max(a, when(text.split()[0], rest[0]["s"] if rest else read) - 0.16), 3)
            many = [round(max(t + 0.14, x["s"] - 0.06), 3) for x in said[:len(text.split())]] if ask.get("text") is None else []
            q.update(t=round(t + 0.14, 3), times=many or [round(t + 0.14, 3)])
            parts = [x for x in (h if top else 0, bh, thing["h"] if thing else 0) if x]
            ys, whole = self.heap(parts, 74)
            ys = iter(ys)
            if top:
                put(top, next(ys))
            y = round(next(ys), 1)
            s["button"] = {"t": t, "y": y, "w": bw, "h": bh, "round": round(bh * (0.5 if shot == "click" else 0.2), 1), "hot": shot == "click"}
            words.append({**q, "y": y})
            if thing:
                thing["y"], s["thing"] = round(next(ys), 1), thing
            half = max(half, bw / 2)
            self.ding(t + 0.02, "click", -10)
            self.ding(t + 0.14, "click", -13)
            if shot == "click":
                press = round(max(max(q["times"]) + 0.34, min(b - 0.34, (said[-1]["e"] if said else b) - 0.05)), 3)
                s["button"]["press"] = press
                s["cursor"] = {"t": round(press - 0.62, 3), "press": press, "x": round(0.40 * bw, 1), "y": round(y + 0.30 * bh, 1), "from": [round(0.5 * bw + 160, 1), round(y + 520, 1)]}
                self.ding(press, "mouse", -5)
                extra = {"fast": True, "after": press + 0.12}
        elif shot == "count":
            its = [str(q) for q in ask.get("items") or [w_["w"].strip(D.PUNCT) for w_ in mine if any(c.isdigit() for c in w_["w"])]]
            if not its:
                raise StudioError("A scene of the kind 'count' needs items: the numbers as they are said")
            r0 = round(340 * k, 1)
            ts, at_ = [], 0.0
            for q in its:
                hit = _find(mine, q, at_)
                ts.append(round(max(a + 0.1, (hit[0] if hit else (ts[-1] + 0.6 if ts else read)) - 0.08), 3))
                at_ = hit[1] if hit else at_
            ys, whole = self.heap([h, 2 * r0] if top else [2 * r0], 74)
            if top:
                put(top, ys[0])
            y = round(ys[-1], 1)
            s["ring"] = {"t": round(a + 0.15, 3), "y": y, "r": r0, "times": ts}
            unit = lambda q: "".join(c for c in q if not c.isdigit() and c != ".")
            num = lambda q: float("".join(c for c in q if c.isdigit() or c == ".") or 0)
            size = min(fit_size(q, F["number"], 1.46 * r0, 200, 1.0, wrap=False) for q in its)
            for i, q in enumerate(its):
                m = {"text": q, "font": F["number"], "size": round(size, 1), "x": 0, "y": y, "t": ts[i], "move": "count", "tone": "ink", "main": True}
                if i == 0:
                    m["from"] = 0
                elif unit(q) == unit(its[i - 1]):
                    m["from"] = num(its[i - 1])
                if i + 1 < len(its):
                    m.update(end=ts[i + 1], swap=True)
                words.append(m)
                self.ding(ts[i] + 0.24, "pop", -9)
            half = max(half, r0)
            t = ts[0] - 0.3
            while t < ts[-1] + 0.25:  # it ticks while it runs
                self.ding(t, "tick", -20)
                t += 0.11
        elif shot == "rail":
            text = ask.get("text") or (rest or mine)[-1]["w"].strip(D.PUNCT)
            size = round(260 * k, 1)
            got = W.pieces(text, F["display"], size)
            if not got:
                raise StudioError(f"'{text}' has no letters that can be drawn apart, so it cannot lead the camera. Give another word as text")
            head = got[2]
            t = max(a, when(text, rest[0]["s"] if rest else read) - 0.05, read - 0.35)
            t = round(min(t, max(a + 0.1, b - 0.30)), 3)  # the next scene waits at its other end
            ys, whole = self.heap([h, 1.1 * size] if top else [1.1 * size], 40)
            if top:
                put(top, ys[0])
            x = round(max(w / 2, 0.62 * head), 1)
            long = round(2 * self.at["hw"] * 1.02 + head * 0.6, 1)
            pull = [round(t + 0.12, 3), round(max(t + 0.95, min(b + 0.45, t + 1.25)), 3)]
            words.append({"text": text, "font": F["display"], "size": size, "x": x, "y": round(ys[-1], 1), "t": t, "move": "rail", "tone": "ink", "main": True, "long": long, "pull": pull})
            extra = {"rail": {"x": x - long + got[3] / 2, "y": ys[-1] + 0.5 * size, "a": pull[0], "b": pull[1]}}
            half = max(half, x)
            self.ding(pull[0] + 0.16, "whip_in", -9)
            self.ding(pull[1] - 0.30, "light_sweep", -14)
        elif shot == "name":
            text = ask.get("text") or self.brief.get("brand") or mine[-1]["w"]
            latin = not any(W.is_arabic_char(c) for c in text)
            size = round(min(250 * k, fit_size(text, F["display"], self.wide - 60, 300, 1.0, tracking=0.10 if latin else 0, wrap=False)), 1)
            t = round(max(a, when(text, rest[0]["s"] if rest else read) - 0.10), 3)
            q = {"text": text, "font": F["display"], "size": size, "x": 0, "t": t, "move": "letters" if latin else "rise", "tone": "ink", "main": True}
            room = _width(q)
            deep = 3.2 * size if latin else 1.5 * size
            ys, whole = self.heap([h, deep] if top else [deep], 80)
            if top:
                put(top, ys[0])
            y = round(ys[-1] - (0.78 * size if latin else 0), 1)
            words.append({**q, "y": y})
            n_ = len(text.replace(" ", "")) if latin else 1
            s["frame"] = {"t": round(t + W.LETTER * n_ + 0.10, 3), "box": [round(v, 1) for v in (-room / 2 - 62, y - 0.72 * size, room / 2 + 62, y + (0.72 if not latin else 0.66) * size)]}
            half = max(half, room / 2 + 70)
            self.ding(t + 0.05, "letters", -8)
            self.ding(s["frame"]["t"] + 0.15, "draw_line", -15)
            self.ding(t + W.LETTER * n_ + 0.05, "sub", -9)
            extra = {"after": t + W.LETTER * n_ + 0.62}
        elif shot == "stairs":
            its = [(q, None) if isinstance(q, str) else (q[0], q[1] if len(q) > 1 else None) for q in ask.get("items") or [q["text"] for q in r.get("items", [])]]
            if not its:
                raise StudioError("A scene of the kind 'stairs' needs items: what is said, one for each step")
            said = {D.norm(q["w"]) for q in mine}
            sign = next((i for i, keys in SIGN.items() if any(key in q for key in keys for q in said)), None)
            sw, sh, thick = 430, 300, 138
            y0 = h / 2 + 330 if top else 0
            rows_, at_ = [], 0.0
            for i, (q, ic) in enumerate(its):
                hit = _find(mine, q, at_)
                t = round(max(a + 0.15, (hit[0] if hit else (rows_[-1]["t"] + 0.5 if rows_ else read)) - 0.10), 3)
                at_ = hit[1] if hit else at_
                rows_.append({"t": t, "icon": ic or sign})
                x = -i * sw + 0.03 * sw
                size = round(min(110, fit_size(q, F["display"], sw - 60, 110, 1.0, wrap=False)), 1)
                words.append({"text": q, "font": F["display"], "size": size, "x": round(x, 1), "y": round(y0 + i * sh, 1), "t": round(t + 0.10, 3), "move": "rise", "tone": "ground", "main": True})
                self.ding(t + 0.16, "pop", -10)
                self.ding(t + 0.02, "swish", -15)
            s["steps"] = {"t": round(rows_[0]["t"] - 0.42, 3), "x": 0, "y": round(y0, 1), "w": sw, "h": sh, "thick": thick, "items": rows_, "tail": round(1.2 * self.at["hh"], 1), "leave": round(b + 0.25, 3)}
            self.ding(s["steps"]["t"] + 0.2, "boom", -13)
            if top:
                put(top, 0)
            m = len(its) - 1
            s["box"] = [round(-m * sw - sw, 1), round(-h / 2 if top else y0 - 260, 1), round(1.95 * sw, 1), round(y0 + m * sh + s["steps"]["tail"], 1)]
            half = max(half, sw / 2)
            walk = [{"t": q["t"], "x": -i * sw + (0.30 if i else 0.12) * sw, "y": y0 + i * sh - (110 if i else 200)} for i, q in enumerate(rows_)]
            extra = {"walk": walk, "low": y0 + m * sh, "x": -m * sw}
            whole = h if top else 520
        elif shot == "eye":
            text = ask.get("text") or " ".join(q["w"].strip(D.PUNCT) for q in rest or mine)
            thing = self.thing({"thing": {"prop": "eye", "w": 640}}, a)
            ys, whole = self.heap([h, thing["h"]] if top else [thing["h"]], 90)
            if top:
                put(top, ys[0])
            thing.update(x=-170, y=round(ys[-1], 1))
            s["thing"] = thing
            t = round(max(a + 0.72, read + 0.33, when(text.split()[0], a + 0.9) - 0.12), 3)  # the last line is read before the eye is left
            extra = {"band": {"text": text, "t": t, "from": [-170 + 0.30 * thing["w"], thing["y"] + 0.02 * thing["w"]]}}
            self.ding(a + 0.12, "sub", -9)
            self.ding(a + 0.35, "soft_air", -13)
            half = max(half, 500)
        else:  # place
            its = ask.get("items") or C._rows(self.brief.get("place"))
            if not its:
                raise StudioError("A scene of the kind 'place' needs items: the parts of the address as they are said")
            step = min(330 * k, 1.05 * self.at["hh"] / max(1, len(its)))
            size = round(min(150 * k ** 0.5, 0.62 * step), 1)
            ys, whole = self.heap([h, step * (len(its) + 0.1)] if top else [step * (len(its) + 0.1)], 60)
            if top:
                put(top, ys[0])
            y0, stops, ts, at_ = ys[-1] - step * (len(its) + 0.1) / 2 + 0.4 * step, [], [], 0.0
            for i, q in enumerate(its):
                hit = _find(mine, q, at_)
                t = round(max(a, (hit[0] if hit else (ts[-1] + 0.45 if ts else read)) - 0.10), 3)
                at_ = hit[1] if hit else at_
                side = 1 if i % 2 == 0 else -1
                m = {"text": q, "font": F["display"], "size": round(min(size, fit_size(q, F["display"], 0.66 * self.wide, 220, 1.0, wrap=False)), 1), "move": "rise", "tone": "ink", "main": True, "t": t, "x": 0, "y": 0}
                x = side * 0.40 * self.wide
                m.update(x=round(x - side * (_width(m) / 2 + 78), 1), y=round(y0 + (i + (0.35 if i and i == len(its) - 1 else 0)) * step, 1))
                stops.append([round(x, 1), m["y"]])
                ts.append(t)
                words.append(m)
                self.ding(t + 0.04, "pop" if i + 1 < len(its) else "impact", -14 if i + 1 < len(its) else -12)
            s["route"] = {"stops": stops, "times": ts}
            half = max(half, 0.42 * self.wide + 60)
            for t in ts[1:]:
                self.ding(t - 0.12, "swish", -17)
        for q in words:
            q["at"] = n
        s.setdefault("box", [round(v, 1) for v in (-half, -whole / 2, half, whole / 2)])
        self.sounds(s, words)
        return {"station": s, "words": words, "half": half, "high": whole, **extra}

    def sounds(self, s, words):
        for q in words:
            if q["move"] == "rise" and s["kind"] not in ("stairs", "place"):
                self.ding(q["t"] + 0.03, "tick", -19)
        if m := s.get("thing"):
            name = {"clock": ("swing_in", -9), "laptop": ("soft_air", -12), "book": ("paper", -10)}.get(m.get("prop"))
            if name:
                self.ding(m["t"] + 0.12, *name)
            elif "asset" in m and m.get("act") != "ink":
                self.ding(m["t"] + 0.05, "pop", -11)
            if m.get("act") == "flip":
                self.ding(m["t"] + 0.55, "swing_in", -10)


# --- from place to place --------------------------------------------------------------------------------------------------

def hits(p, q, gap=30):
    return p[0] - gap < q[2] and q[0] - gap < p[2] and p[1] - gap < q[3] and q[1] - gap < p[3]


def lay_out(plan, scenes, rows, end):
    """Puts the scenes on the ground so that none stands on another, and sends the camera from one to the next."""
    hw, hh, F = plan.at["hw"], plan.at["hh"], plan.F
    start, moves, links, taken, way = None, [], [], [], itertools.cycle(WAY)
    whole = lambda s, x, y: [x + s["box"][0], y + s["box"][1], x + s["box"][2], y + s["box"][3]]
    p = here = None
    extra_words = []
    for n, (sc, r) in enumerate(zip(scenes, rows)):
        s, last = sc["station"], n == len(scenes) - 1
        if p is None:
            x = y = 0.0
            first = next((q for q in sc["words"]), None)
            s.update(x=0.0, y=0.0)
            if s["kind"] == "open" and first:  # it begins far too close
                start = [round(0.18 * sc["half"], 1), first["y"], 2.0, 0.0]
                moves.append({"a": 0.13, "b": 1.02, "to": [0.0, 0.0, 1.0, 0.0]})
                plan.ding(0.42, "soft_air", -10)
            else:
                start = [0.0, 0.0, 1.0, 0.0]
            here = [0.0, 0.0, 1.0, 0.0]
        else:
            ask, ps = p["row"]["ask"], p["scene"]["station"]
            px, py = ps["x"], ps["y"]
            if rail := p["scene"].get("rail"):
                x, y = px + rail["x"] - 40, py + rail["y"] + 0.5 * sc["high"] + 110 * plan.k
                a, b, via = rail["a"], rail["b"] + 0.05, None
                box = whole(s, x, y)
            else:
                go = ask.get("go") or ("down" if p["scene"].get("walk") else next(way))
                if go not in ("down", "left", "right"):
                    raise StudioError(f"Unknown way '{go}' in the brief. Use: down, left, right")
                foot = p["scene"].get("low", ps["box"][3])
                foot += 260 if p["scene"].get("walk") else 0
                px += p["scene"].get("x", 0)
                for go, far in itertools.product((go, "down", "left", "right"), (1.0, 1.35, 1.8)):
                    if go == "down":
                        x, y = px + (-1) ** n * 0.10 * hw, py + foot + far * max((330 if ask.get("link") != "none" and not p["scene"].get("fast") else 200) * plan.k, 0.62 * hh - foot + (p["scene"].get("low", 0) and foot)) + sc["high"] / 2
                    else:
                        x, y = px + (1 if go == "right" else -1) * far * max(1.72 * hw, p["scene"]["half"] + sc["half"] + 300), py + (-1) ** n * 0.10 * hh + p["scene"].get("low", 0)
                    box = whole(s, x, y)
                    if not any(hits(box, q) for q in taken):
                        break
                said = max([t for q in p["scene"]["words"] for t in q.get("times") or [q["t"]]], default=r["a"] - 1)
                far = ((x - here[0]) ** 2 + (y - here[1]) ** 2) ** 0.5
                a = max(r["a"] - 0.42, said + 0.30, p["scene"].get("after", 0))
                a = min(a, r["a"] + (0.30 if p["scene"].get("after") else 0.18))
                b = a + (0.62 if p["scene"].get("fast") else 0.95 if far < 2200 else 1.1)
                via = None if p["scene"].get("fast") else [[round(here[0] + (0.10 * hw if go == "down" else 0.35 * (x - here[0])), 1), round(here[1] + (0.35 * (y - here[1]) if go == "down" else 0.10 * hh), 1)],
                                                             [round(x - (0.10 * hw if go == "down" else 0.35 * (x - here[0])), 1), round(y - (0.35 * (y - here[1]) if go == "down" else 0.10 * hh), 1)]]
                kind = ask.get("link") or ("none" if p["scene"].get("fast") or p["scene"].get("walk") else ("line", "dash")[n % 2])
                if kind not in ("line", "dash", "none"):
                    raise StudioError(f"Unknown link '{kind}' in the brief. Use: line, dash, none")
                if kind != "none":
                    top = y + (-sc["high"] / 2 if "walk" not in sc else s["box"][1])
                    sy = py + p["scene"].get("low", 0)
                    q0, q3 = ([px, py + foot + 34], [x, top - 40]) if go == "down" else ([px + (1 if go == "right" else -1) * (p["scene"]["half"] + 40), sy], [x - (1 if go == "right" else -1) * (sc["half"] + 44), y])
                    dx, dy = q3[0] - q0[0], q3[1] - q0[1]
                    lift = min(0.24 * hh, 0.55 * abs(dx))
                    q1, q2 = ([q0[0] + min(0.62 * hw, 0.9 * dy), q0[1] + 0.42 * dy], [q3[0] - min(0.62 * hw, 0.9 * dy), q3[1] - 0.42 * dy]) if go == "down" else ([q0[0] + 0.5 * dx, q0[1] - lift], [q3[0] - 0.5 * dx, q3[1] + lift])
                    links.append({"kind": kind, "p": [[round(v, 1) for v in q] for q in (q0, q1, q2, q3)], "a": round(a - 0.14, 3), "b": round(a + 0.52, 3), "off": round(a + 0.70, 3), "tone": "line"})
                    plan.ding(a + 0.10, "draw_line", -11)
                plan.ding(a + 0.22, "whoosh" if p["scene"].get("fast") else "soft_air", -9 if p["scene"].get("fast") else -11)
            ps["out"] = round(a, 3)
            s.update(x=round(x, 1), y=round(y, 1))
            to = [round(x, 1), round(y, 1), 1.0, 0.0]
            moves.append({"a": round(a, 3), "b": round(b, 3), "to": to, **({"via": via} if via else {})})
            here = to
        taken.append(whole(s, s["x"], s["y"]))
        if walk := sc.get("walk"):  # down the stairs, one step with each word
            for i, q in enumerate(walk):
                to = [round(s["x"] + q["x"], 1), round(s["y"] + q["y"], 1), 1.0, 0.0]
                moves.append({"a": round(q["t"] - 0.30, 3), "b": round(q["t"] + 0.60, 3), "to": to})
                here = to
        if band := sc.get("band"):  # the gaze throws a band; the camera rides on it and the words lie on it
            k, t = plan.k, band["t"]
            x, y = s["x"] + 1.55 * hw, s["y"] + 1.15 * hh
            sx, sy = s["x"] + band["from"][0] - x, s["y"] + band["from"][1] - y
            path = [[round(v, 1) for v in q] for q in ([sx, sy], [sx + 4.3 * hw, sy - 0.12 * hh], [2.9 * hw, -0.30 * hh], [-1.7 * hw, 0.36 * hh])]  # it turns back outside the picture, so what is read lies nearly flat
            thick = round(210 * k ** 0.5, 1)
            walk_ = W.curve(path)
            end_ = next((i for i, q in enumerate(walk_) if i > 0.5 * len(walk_) and q[0] < 0.62 * hw), len(walk_) - 1)
            size = round(min(142 * k ** 0.5, fit_size(band["text"], F["display"], 1.42 * hw, 200, 1.0, wrap=False)), 1)
            b_ = cached(band["text"], F["display"], size, None, "center", word_space=0.24).bounds
            mid = end_ + (b_[2] - b_[0]) / 2
            st = {"kind": "band", "t": round(t - 0.40, 3), "out": 0, "x": round(x, 1), "y": round(y, 1), "box": [round(min(sx, -1.55 * hw), 1), round(min(sy, -0.6 * hh), 1), round(sx + 3.4 * hw, 1), round(0.5 * hh, 1)],
                  "band": {"p": path, "w": thick, "a": round(t - 0.40, 3), "b": round(t + 0.34, 3)}}
            extra_words.append((n, st, {"text": band["text"], "font": F["display"], "size": size, "x": round(1 - min(0.97, mid / len(walk_)), 4), "y": 0, "t": round(t + 0.12, 3), "over": round(max(0.35, min(0.55, r["b"] - t - 0.5)), 3), "move": "curve", "tone": "ground", "main": True}))
            s["out"] = round(t - 0.36, 3)
            to = [round(x, 1), round(y + 0.16 * hh, 1), 1.0, 13.0]
            moves.append({"a": round(t - 0.36, 3), "b": round(t + 0.62, 3), "to": to, "via": [[round(s["x"] + 1.1 * hw, 1), round(s["y"] + 0.05 * hh, 1)], [round(x + 0.5 * hw, 1), round(y - 0.4 * hh, 1)]]})
            here = to
            taken.append([x - 1.1 * hw, y - 0.5 * hh, x + 2.2 * hw, y + 0.62 * hh])
            plan.ding(t - 0.22, "open_beam", -9)
            plan.ding(t + 0.05, "soft_air", -11)
            sc = {**sc, "station": {**st, "box": [-0.9 * hw, -0.4 * hh, 0.9 * hw, 0.50 * hh]}, "half": 0.95 * hw, "high": hh}
        s.setdefault("out", round(end, 3))
        p = {"scene": sc, "row": r}
        if band:
            p["real"] = st
    return start, moves, links, extra_words


def choose(rows, words, brief):
    """Which scene for which words, when the brief does not say."""
    turn, seen = itertools.cycle(("button", "words", "rail", "words", "eye")), set()
    brand = brief.get("brand")
    for n, r in enumerate(rows):
        mine = words[r["i"]:r["j"]]
        said = [D.norm(w["w"]) for w in mine]
        ask = r["ask"] = {}
        text = lambda ws: " ".join(w["w"].strip(D.PUNCT) for w in ws)
        if r["kind"] == "list":
            first = r["items"][0]["s"]
            lead = [w for w in mine if w["s"] < first - 1e-6]
            r["shot"] = "count" if "count" not in seen or len(r["items"]) > 5 else "stairs"
            ask["items"] = [i["text"] for i in r["items"]]
            ask["lines"] = _pair(text(lead))
        elif r["kind"] == "place":
            its = [q for q in C._rows(brief["place"]) if _find(mine, q, 0)]
            first = min(_find(mine, q, 0)[0] for q in its)
            r["shot"], ask["items"], ask["lines"] = "place", its, _pair(text([w for w in mine if w["s"] < first - 1e-6]))
        elif n == 0:
            r["shot"] = "open"
        elif brand and _find(mine, brand, 0) and "name" not in seen:
            at = _find(mine, brand, 0)[0]
            r["shot"], ask["text"], ask["lines"] = "name", brand, _pair(text([w for w in mine if w["s"] < at - 1e-6]))
        elif r["kind"] == "products":
            r["shot"], ask["thing"] = "words", {**_asset(next((q["asset"] for q in brief["products"] if "asset" in q), None) or {"prop": "laptop"}), "act": "flip"}
            if "prop" in ask["thing"]:
                r["shot"] = "spin"
                ask["thing"].pop("act")
                ask["colours"] = [q["body"] for q in brief["products"] if "body" in q][:4]
        elif len(mine) <= 4 and any(any(c in w for c in CONTACT) for w in said) and "click" not in seen:
            k = next(i for i, w in enumerate(said) if any(c in w for c in CONTACT))
            r["shot"], ask["text"], ask["lines"] = "click", text(mine[k:]), _pair(text(mine[:k]))
        else:
            r["shot"] = shot = next(turn)
            prop = next((p for p, keys in ABOUT.items() if any(k in w for k in keys for w in said)), None)
            if prop and prop not in seen:
                r["shot"], ask["thing"] = "words", {"prop": prop}
                seen.add(prop)
            elif shot == "rail":
                last = mine[-1]["w"].strip(D.PUNCT)
                if len(mine) < 2 or not W.joint(last) or n == len(rows) - 1:
                    r["shot"] = "words"
                else:
                    ask["text"], ask["lines"] = last, _pair(text(mine[:-1]))
            elif shot in ("button", "eye"):
                k = max(1, len(mine) // 2)
                if len(mine) < 2 or len(mine) > 6 or shot == "eye" and (n == len(rows) - 1 or "eye" in seen or mine[k]["s"] - r["a"] < 0.7 or r["b"] - mine[k]["s"] < 0.9):
                    r["shot"] = "words"
                else:
                    ask["text"], ask["lines"] = text(mine[k:]), _pair(text(mine[:k]))
        seen.add(r["shot"])


def _pair(text):
    """A thin line, and the last of its words as a heavy one."""
    ws = text.split()
    if not ws:
        return []
    if len(ws[-1]) < 3:  # a preposition is no word to shout
        return [text]
    return [f"*{ws[0]}"] if len(ws) == 1 else [" ".join(ws[:-1]), f"*{ws[-1]}"]


def direct(project, analyses, st, name, size, music, notes, say):
    """Returns (timeline, notes)."""
    brief, fps, F, assets = project.data["brief"], project.fps, st["fonts"], project.data["assets"]
    tl = T.new(*size, fps, name)
    spoken = any(a["speech"]["words"] for a in analyses)
    tl["segments"] = segs = D.cut(analyses, st, brief, size, fps, None if spoken else 0.5)
    cta, body = brief.get("cta"), segs[-1]["start"] + T.length(segs[-1])
    words = [w for w in C.mark_pauses(D.words_on_timeline(segs, analyses, fps), segs, analyses, fps) if w["s"] < body / fps]
    whole, snap = body, lambda t: round(t * fps) / fps
    if cta:
        last = _find(words, brief["end_on"], 0) if brief.get("end_on") and words else None
        if last:
            body = round(max(0, last[0] - EARLY) * fps)
            words = [w for w in words if w["s"] < last[0] - 1e-6]
        elif words:
            body = max(body, round((words[-1]["e"] + 0.40) * fps))  # the last scene is read in silence before the blow
        segs[-1]["hold"] = max(round(3.0 * fps) + body - whole, 0)
        if brief.get("length"):
            segs[-1]["hold"] = max(segs[-1]["hold"] if not spoken else 0, round(float(brief["length"]) * fps) - whole)
    elif words:
        segs[-1]["hold"] = max(0, round((words[-1]["e"] + 1.0) * fps) - whole)
        body = whole + segs[-1]["hold"]
    tl["duration_frames"] = segs[-1]["start"] + T.length(segs[-1])
    end, body_end = T.seconds(tl), body / fps
    tl["layers"] = [{"id": "footage", "type": "video", "look": st["look"], "background_fx": None},
                    {"id": "person", "type": "subject", "matte": dict(CLEAN_EDGE), "shapes": [], "shadow": 0}]
    pal = colours(st, brief)

    if words and brief.get("scenes"):
        rows, k = [], 0
        for n, q in enumerate(brief["scenes"]):
            if n:
                hit = _find(words[k + 1:], q.get("say") or "", 0) if q.get("say") else None
                if not hit:
                    raise StudioError(f"Scene {n + 1} of the brief opens with '{q.get('say', '')}', which is not said after scene {n}. Said: {' '.join(w['w'] for w in words[k:])}")
                rows[-1]["j"] = k = next(i for i, w in enumerate(words) if w["s"] == hit[0])
            if q.get("kind", "words") not in KINDS:
                raise StudioError(f"Unknown kind of scene '{q['kind']}' in the brief. Use: {', '.join(KINDS)}")
            rows.append({"i": k, "j": len(words), "ask": q, "shot": q.get("kind", "words"), "a": snap(max(0, words[k]["s"] - EARLY)) if n else 0.0})
        for p, q in zip(rows, [*rows[1:], None]):
            p["b"] = q["a"] if q else body_end
    elif words:
        rows = C.plan(words, brief, st, body_end)
        choose(rows, words, brief)
    else:
        texts = [q.replace("|", " ") for q in [brief.get("headline"), *(brief.get("keywords") or [])] if q]
        n = max(1, min(len(texts), int(body_end / 1.6)))
        rows = [{"i": 0, "j": 0, "a": snap(i * body_end / n), "b": snap((i + 1) * body_end / n), "shot": "open" if i == 0 else "words", "ask": {"lines": _pair(texts[i]) if i < len(texts) else ["*" + (brief.get("brand") or project.data["name"])]}} for i in range(n)]
    if words and brief.get("headline") and not C.spoken_early(C._rows(brief["headline"]), words):
        notes.append("The headline is not said, so it is not shown: this style writes what is heard. Give the first of the brief's scenes lines to show it")

    plan = Plan(brief, F, size, end, {k: project.path(v["file"]) for k, v in assets.items()})
    plan.style = st
    scenes = [plan.scene(r, words[r["i"]:r["j"]], n) for n, r in enumerate(rows)]
    start, moves, links, bands = lay_out(plan, scenes, rows, body_end)
    stations, qs, where = [], [], {}
    for n, sc in enumerate(scenes):
        where[n] = len(stations)
        stations.append(sc["station"])
        for m, st_, q in bands:
            if m == n:
                where[m, "band"] = len(stations)
                stations.append(st_)
    for n, sc in enumerate(scenes):
        qs += [{**q, "at": where[n]} for q in sc["words"]]
    for m, st_, q in bands:
        qs.append({**q, "at": where[m, "band"]})
    leave = [s["a"] for s in moves]
    for s in stations:  # a band is left when the camera moves on from it
        if not s.get("out"):
            s["out"] = round(min([a for a in leave if a > s["t"] + 0.6], default=body_end), 3)
    for q in qs:
        s = stations[q["at"]]
        for key in ("t", "end"):
            if key in q:
                q[key] = round(min(q[key], body_end - 0.3 if key == "t" else body_end), 3)
        if "times" in q:
            q["times"] = [round(min(t, body_end - 0.25), 3) for t in q["times"]]
        q.setdefault("end", round(min(body_end, max(s["out"] + 0.22, max(q.get("times") or [q["t"]]) + 0.3)), 3))
    end_world = body_end if cta else end
    layer = {"id": "world", "type": "world", "kind": "world", "start": 0.0, "end": round(end_world, 4), "font": F["display"], "small": F["thin"], "colors": pal,
             "camera": {"start": start, "moves": moves}, "stations": stations, "links": links, "words": qs}
    tl["layers"].append(layer)
    if cta:
        L = end_card(cta, brief, F, pal, plan, body_end, end, "logo" in assets)
        tl["layers"].append(L)
        ding = plan.ding
        plan.sfx = [e for e in plan.sfx if e["t"] < body_end - 0.10]  # quiet before the blow
        ding(body_end + 0.02, "impact", -3)
        ding(body_end + 0.02, "boom", -6)
        if L.get("button"):
            ding(body_end + L["button"]["press"], "mouse", -5)
            ding(body_end + L["button"]["press"] + 0.08, "ding", -13)
    if music and "asset" not in music and words and brief.get("music", "auto") != "bed":
        music = None
        notes.append("No music under the voice, as in this style's model: the effects carry the rhythm. \"music\": \"bed\" in the brief brings a quiet one, or add a song: mfs add P song.mp3 --as music")
    tl["audio"]["music"] = music
    tl["audio"]["sfx"] = sorted((e for e in plan.sfx if 0 <= e["t"] <= end), key=lambda e: e["t"])
    notes.append(f"{sum(a['info']['duration'] for a in analyses):.1f}s of voice became {end:.1f}s in {len(stations)} places of one world")
    if not project.blank:
        notes.append("The footage is not shown: this style takes its voice only")
    notes += [f"{s['t']:5.1f}s {s['kind']}: " + " / ".join(q["text"] for q in qs if q["at"] == i) for i, s in enumerate(stations)]
    for key in ("badge", "name", "chat", "footer"):
        if brief.get(key):
            notes.append(f"'{key}' of the brief is not shown: this style has no place for it")
    return tl, notes


def end_card(cta, brief, F, pal, plan, a, b, logo):
    hh, k = plan.at["hh"], plan.k
    name = (brief.get("brand") or "").strip()
    line = (cta.get("headline") or "").replace("|", " ").strip()
    if not logo and not name:
        name, line = line, ""
    line = "" if line == name else line
    parts, L = [], {"id": "end-card", "type": "world", "kind": "end", "start": round(a, 4), "end": round(b, 4), "font": F["display"], "small": F["thin"], "colors": pal, "words": []}
    fit = lambda text, font, big, wide: round(min(big, fit_size(text, font, wide, 400, 1.0, wrap=False)), 1)
    if logo:
        parts.append(("logo", 330 * k))
    elif name:
        size = fit(name, F["display"], 270 * k ** 0.5, plan.wide)
        parts.append(("name", 0.95 * size))
    if line:
        ls = fit(line, F["display"], 92 * k ** 0.5, plan.wide)
        parts.append(("line", 1.0 * ls))
    if cta.get("button"):
        bs = fit(cta["button"], F["display"], 104 * k ** 0.5, 660)
        parts.append(("button", 2.1 * bs))
    touch = [q.strip() for q in str(cta.get("handle") or "").split("|") if q.strip()][:3]
    parts += [(("touch", q), 66 * k ** 0.5) for q in touch]
    ys, whole = plan.heap([h for _, h in parts] or [10], 66)
    ys = [y - 0.05 * hh for y in ys]
    put = lambda text, font, size, y, t, **kw: L["words"].append({"text": text, "font": font, "size": size, "x": 0, "y": round(y, 1), "t": round(t, 3), "move": "rise", "tone": "ink", **kw})
    press = round(min(1.05, b - a - 0.5), 3)
    for (what, h), y in zip(parts, ys):
        if what == "logo":
            L["logo"] = {"asset": "logo", "y": round(y, 1), "w": 620, "h": round(h, 1)}
            L["glow_y"] = round(y, 1)
        elif what == "name":
            put(name, F["display"], size, y, 0.06, main=True)
            L["glow_y"] = round(y, 1)
        elif what == "line":
            put(line, F["display"], ls, y, 0.22)
        elif what == "button":
            q = {"text": cta["button"], "font": F["display"], "size": bs, "x": 0, "y": 0, "move": "emerge"}
            bw = round(_width(q) + 1.7 * bs, 1)
            L["button"] = {"t": 0.36, "y": round(y, 1), "w": bw, "h": round(h, 1), "round": round(h / 2, 1), "hot": True, "press": press}
            L["cursor"] = {"t": round(press - 0.55, 3), "press": press, "x": round(0.40 * bw, 1), "y": round(y + 0.30 * h, 1), "from": [round(0.5 * bw + 120, 1), round(y + 460, 1)]}
            put(cta["button"], F["display"], bs, y, 0.48, tone="ground", move="emerge", main=True)
        else:
            put(what[1], F["display"], fit(what[1], F["display"], 68 * k ** 0.5, plan.wide), y, 0.70, tone="soft")
    return L
