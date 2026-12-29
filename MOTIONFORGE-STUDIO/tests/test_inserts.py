"""Five inserts on a spoken word: ring of pictures, prints, grid, map card, picture inside a word."""
import cv2
import numpy as np
import pytest
import skia

import e2e
from mfs_audio import synth
from mfs_core import cli, effects, pipeline
from mfs_core.errors import StudioError
from mfs_motion import inserts
from mfs_motion.graphics import draw_layer
from mfs_render.render import Renderer
from mfs_timeline import timeline as T
from test_type_motion import render

W, H, F = 1080, 1920, "cairo:900 / montserrat:900"
COLOURS = {"red": (220, 30, 30), "green": (30, 200, 60), "blue": (40, 60, 230)}
BOXES = [[60, 300, 300, 620], [780, 300, 1020, 620]]
LAYERS = {
    "photo_ring": {"items": [{"asset": n} for n in COLOURS], "half": "front", "x": 540, "y": 800},
    "photo_prints": {"items": [{"asset": "red", "x": 300, "y": 800, "rot": -5}, {"asset": "green", "x": 780, "y": 800, "rot": 5, "t": .2}]},
    "photo_grid": {"items": [{"asset": "red", "box": BOXES[0], "label": "البيت"}, {"asset": "green", "box": BOXES[1], "t": .1, "swap": {"asset": "blue", "t": 1.0}}], "font": F},
    "map_card": {"text": "بغداد", "sub": "العراق", "font": F, "x": 540, "y": 700, "w": 481, "h": 640, "water": "river"},
    "photo_word": {"text": "أحلامهم", "font": F, "size": 220, "x": 540, "y": 900, "asset": "red"},
}


def image(name):
    wave = (12 * np.sin(np.add(*np.mgrid[:400, :300]) / 9))[..., None]  # so that a slow move can be seen
    return skia.Image.fromarray(np.dstack([(np.array(COLOURS[name]) + wave).clip(0, 255).astype(np.uint8), np.full((400, 300), 255, np.uint8)]), skia.kRGBA_8888_ColorType)


CTX = {"w": W, "h": H, "fps": 30, "asset": image, "clip": lambda L, t: image("blue" if t > .5 else "green")}


def frame(kind, t, n=2.5, k=.5, **kw):
    def paint(cv):
        cv.scale(k, k)
        draw_layer(cv, {"id": "x", "type": kind, **LAYERS[kind], **kw}, t, n, CTX)
    return render(paint, round(W * k), round(H * k))


def at(px, x, y, k=.5): return px[round(y * k), round(x * k), :3].astype(int)
def near(px, x, y, name, off=45): return np.abs(at(px, x, y) - COLOURS[name]).max() < off


@pytest.mark.parametrize("kind", sorted(LAYERS))
def test_draws_the_same_twice_moves_and_goes_away(kind):
    assert set(LAYERS) == set(inserts.LAYERS) and not set(inserts.NEEDS[kind]) - set(LAYERS[kind])
    a = frame(kind, 1.2)
    assert (a[..., 3] > 250).sum() > 4000 and np.array_equal(a, frame(kind, 1.2)) and not np.array_equal(a, frame(kind, 1.7))
    assert frame(kind, 2.499)[..., 3].mean() < .22 * a[..., 3].mean()


def test_four_k_is_the_same_picture_with_more_detail():
    for kind in LAYERS:
        a, b = frame(kind, 1.3), cv2.resize(frame(kind, 1.3, k=2.0), (W // 2, H // 2), interpolation=cv2.INTER_AREA)
        assert np.abs(a.astype(int) - b).mean() < 1.2, kind


def test_ring_halves_are_apart_and_solid():
    back, front = (frame("photo_ring", 1.2, half=h) for h in ("back", "front"))
    rows = [np.average(np.arange(H // 2), weights=q[..., 3].sum(1).astype(float) + 1e-6) for q in (back, front)]
    assert rows[0] + 30 < rows[1]  # what is far away stands higher
    assert front[..., :3][front[..., 3] > 250].mean() > 1.4 * back[..., :3][back[..., 3] > 250].mean()  # and is darker
    assert (front[..., 3] > 250).sum() > .8 * (front[..., 3] > 5).sum()  # moments of the blur add up to a solid picture


def test_pictures_flash_white_on_their_moment():
    assert at(frame("photo_prints", 0), 300, 800).min() > 245 and at(frame("photo_prints", .19), 780, 800).max() == 0 and at(frame("photo_prints", .201), 780, 800).min() > 240
    p = at(frame("photo_prints", 1), 300, 800)
    assert np.ptp(p) < 12 and near(frame("photo_prints", 1, tone="colour"), 300, 800, "red")  # black and white unless asked
    g = frame("photo_grid", 0)
    assert at(g, 180, 460).min() > 245 and at(g, 900, 460).max() == 0


def test_grid_swaps_and_plays_clips():
    assert near(frame("photo_grid", .8), 900, 400, "green") and near(frame("photo_grid", 1.5), 900, 400, "blue")
    clip = {"items": [{"asset": "red", "clip": True, "box": BOXES[0]}]}
    assert near(frame("photo_grid", .3, **clip), 180, 400, "green") and near(frame("photo_grid", .9, **clip), 180, 400, "blue")


def test_word_is_joined_filled_and_blinks():
    px = frame("photo_word", 1)
    red = (px[..., 3] > 250) & (px[..., 0] > 150) & (px[..., 1] < 160)
    assert red.sum() > 6000 and cv2.connectedComponents(cv2.erode(red.astype(np.uint8), np.ones((3, 3), np.uint8)))[0] - 1 <= 8  # five pieces of letters, and dots
    assert frame("photo_word", 5.5 / 30)[..., 3].max() == 0 and frame("photo_word", 5.5 / 30, blinks=False)[..., 3].max() > 250
    marble = frame("photo_word", 1, asset=None, colors=["#7b3cff", "#ffffff"])
    assert marble[marble[..., 3] > 250][..., :3].std() > 30


def test_map_name_and_pin_stand_in_the_part_that_is_seen():
    a, b = frame("map_card", 1.3), frame("map_card", 1.3, text="البصرة", sub="")
    rows = np.flatnonzero((np.abs(a.astype(int) - b).sum(2) > 60).any(1)) * 2
    assert rows.min() > 700 - 320 and rows.max() < 700 - 320 + .33 * 640
    assert len({frame("map_card", 1.3, water=w).tobytes() for w in ("none", "river", "sea")}) == 3 and len({frame("map_card", 1.3, look=q).tobytes() for q in inserts.LAND}) == 3


def film(layer):
    return {**T.new(W, H, 30, "minimal"), "duration_frames": 90, "layers": [{"id": "v", "type": "video"}, {"id": "x", "start": 0, "end": 3, **layer}],
            "segments": [{"source": "s1", "in": 0, "out": 90, "start": 0, "crop": [W, H], "frame_keys": [[0, 540, 960]]}]}


def test_faults_are_named_before_rendering():
    have = {n: {} for n in COLOURS}
    for kind, L in LAYERS.items():
        T.validate(film({"type": kind, **L}), {"s1": 90}, have)
    say = lambda kind, **kw: pytest.raises(StudioError, T.validate, film({"type": kind, **LAYERS[kind], **kw}), {"s1": 90}, have).value.args[0]
    assert "back or front" in say("photo_ring", half="left") and "no box" in say("photo_grid", items=[{"asset": "red"}]) and "two colors" in say("photo_word", asset=None)
    assert "water is" in say("map_card", water="lake") and "unknown asset 'sun'" in say("photo_grid", items=[{"asset": "red", "box": BOXES[0], "swap": {"asset": "sun", "t": 1}}])


def said(*w): return [{"w": q, "s": i * .5, "e": i * .5 + .4} for i, q in enumerate(w)]


def test_finds_the_word_as_it_is_said():
    ws = said("هذا", "بيتي", "وأحلامهم", "بالبيت", "الكبير،", "هذا")
    assert effects.moment(ws, "احلامهم") == (1.0, 1) and effects.moment(ws, "البيت الكبير") == (1.5, 1) and effects.moment(ws, "هذا", 2) == (2.5, 2)
    with pytest.raises(StudioError, match="2 times"):
        effects.moment(ws, "هذا", 3)
    with pytest.raises(StudioError, match="not said"):
        effects.moment(ws, "شمس")


HEADS = {"middle": [340, 560, 740, 1060], "right": [470, 580, 880, 1180], "left and high": [120, 260, 480, 760], "small": [440, 500, 640, 760], "close": [220, 330, 860, 1240]}


@pytest.mark.parametrize("head", HEADS)
@pytest.mark.parametrize("cap", [None, [1290, 1420]])
def test_room_is_made_around_the_person(head, cap):
    q, size = HEADS[head], (W, H)
    face = [q[0], q[1] + .31 * (q[3] - q[1]), q[2], q[3]]
    inside = lambda b: b[0] >= 0 and b[2] <= W and b[1] >= 0 and b[3] <= .9 * H
    for n in (2, 3, 4, 5):
        g = effects.place("grid", size, q, cap, n)["boxes"]
        assert len(g) == n and all(inside(b) and b[2] - b[0] > 100 and b[3] - b[1] > 100 for b in g)
        for i, b in enumerate(g):
            over = lambda o: max(0, min(b[2], o[2]) - max(b[0], o[0])) * max(0, min(b[3], o[3]) - max(b[1], o[1]))
            assert over(face) == 0 and not any(over(o) for o in g[i + 1:]) and (cap is None or over([0, cap[0], W, cap[1]]) == 0), (n, i, b)
    m = effects.place("map", size, q, cap, 0)
    assert inside([m["x"] - m["w"] / 2, m["y"] - m["h"] / 2, m["x"] + m["w"] / 2, m["y"] + m["h"] / 2])
    for p in effects.place("prints", size, q, cap, 4)["items"]:
        assert 0 <= p["x"] - p["w"] / 2 and p["x"] + p["w"] / 2 <= W and p["y"] - p["h"] / 2 > 0
    r = effects.place("ring", size, q, cap, 6)
    assert r["y"] + 126 * r["u"] > q[3] - 1  # the front pictures pass under the chin
    a, b = effects.place("word", size, q, cap, 0)["band"]
    assert b - a > 90 and a >= q[3]


@pytest.mark.slow
def test_on_real_footage(tmp_path, capsys):
    p = e2e.fresh(tmp_path, style="minimal", headline="", music="none")
    pipeline.edit(p)
    d = T.Document(p)
    tl = d.load()
    d.save({**tl, "layers": [x for x in tl["layers"] if x["type"] in ("video", "captions")]}, "bare")
    pics = []
    for n, c in COLOURS.items():
        pics.append(str(tmp_path / f"{n} 1.png"))
        cv2.imwrite(pics[-1], np.full((400, 300, 3), c[::-1], np.uint8))
    run = lambda *a: cli.main(["effect", str(p.root), *a])
    assert run("ring", "--word", "السر", "--for", "2", "--pictures", *pics) == 0
    p = type(p)(p.root)
    tl = T.Document(p).load()
    ids = [x["id"] for x in tl["layers"]]
    assert ids.index("ring-1-back") < ids.index("person") < ids.index("ring-1-front") < ids.index("captions") and {"red-1", "green-1", "blue-1"} <= set(p.data["assets"])
    ring = T.layer(tl, "ring-1-front")
    word = effects.moment(effects.director.words_on_timeline(tl["segments"], effects.analyses(p), 30), "السر")[0]
    assert 0 <= ring["start"] - word < 1 / 30 + 1e-3 and all(e["name"] in synth.SFX for e in tl["audio"]["sfx"]) and len([e for e in tl["audio"]["sfx"] if e.get("for") == "ring-1"]) == 2
    assert run("prints", "--at", str(ring["start"] + .5), "--pictures", pics[0]) != 0 and "One insert at a time" in "".join(capsys.readouterr())
    r = Renderer(p, tl, 270)
    r.prepare()
    f = round((ring["start"] + 1) * 30)
    _, plate, alpha = next(iter(r.plates(f, f + 1, force_matte=True)))
    pic, solid = r.still(f).astype(int), alpha > .97
    back = r.canvas_back.draw(r.back, f / 30 + 1e-4, r.ctx, None)[..., 3].copy() > 250
    front = r.canvas_front.draw([x for x in r.front if x["type"] == "photo_ring"], f / 30 + 1e-4, r.ctx, None)[..., 3].copy() > 250
    face = np.rint(plate * 255).astype(int)
    assert (back & solid & ~front).sum() > 20 and (front & solid).sum() > 200
    assert np.abs(pic - face)[back & solid & ~front].mean() < 12 < np.abs(pic - face)[front & solid].mean()  # behind them, and over them
    e2e.keep_mattes(p)
    assert run("remove", "--id", "ring-1-back") == 0
    after = T.Document(p).load()
    assert not [x for x in after["layers"] if x["type"] == "photo_ring"] and not [e for e in after["audio"]["sfx"] if e.get("for")]
    assert run("map", "--at", "0.5", "--text", "بغداد", "--water", "river") == 0 and run("grid", "--word", "قمر", "--pictures", *pics) != 0
    assert any(x["id"] == "map-1" for x in T.Document(p).load()["layers"])
