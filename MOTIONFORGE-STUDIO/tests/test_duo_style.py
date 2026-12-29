"""The speaker and the goods (style 28), and the proof card."""
import json

import cv2
import numpy as np
import pytest
import skia

import e2e
from mfs_comp import duo, effects
from mfs_core import cli, duo_director, pipeline
from mfs_core import effects as inserts
from mfs_core.director import styles
from mfs_core.errors import StudioError
from mfs_project.project import Project
from mfs_qc import checks
from mfs_timeline import timeline as T

W, H = 1080, 1920
BLUE, RED, GREY = (40, 60, 230), (220, 30, 30), (120, 130, 140)
FACE = [[0.0, 420, 560, 660, 860], [4.0, 420, 560, 660, 860]]


def image(c, w=600, h=600, a=255):
    px = np.full((h, w, 4), (*c, a), np.uint8)
    px[::8, ::8, :3] = 250
    return skia.Image.fromarray(px, skia.kRGBA_8888_ColorType)


def layer(*shots, **kw):
    return {"id": "a", "type": "duo", "start": 0.0, "end": 4.0, "colors": {"main": "#0b3a7a", "accent": "#fdc50a"}, "font": "cairo:900 / montserrat:900", "small": "tajawal:800 / montserrat:800",
            "rtl": True, "face": FACE, "shots": [{"t": t, "layout": how, "item": it} for t, how, it in shots], **kw}


def ctx(k=.5, **pics):
    have = {"blue": image(BLUE), "red": image(RED), **pics}
    return {"w": W, "h": H, "fps": 30, "asset": have.__getitem__, "clip": lambda L, t: image(BLUE if t < 1 else RED)}


def film(k=.5):
    """A grey film with a green head where the face is."""
    px = np.full((round(H * k), round(W * k), 3), np.array(GREY) / 255, np.float32)
    _, x0, y0, x1, y1 = (int(v * k) for v in FACE[0])
    px[y0:y1, x0:x1] = (0, 1, 0)
    return px


def draw(L, t, k=.5, **pics):
    return duo.apply(film(k), L, t, ctx(k, **pics))


def head(px):
    m = (px[..., 1] > .7) & (px[..., 0] < .4) & (px[..., 2] < .4)
    y, x = np.nonzero(m)
    return (x.min(), y.min(), x.max(), y.max()) if len(x) else None


ONE = {"asset": "blue"}


def test_the_film_is_untouched_before_and_after_and_drawn_the_same_twice():
    L = layer((0, "split", ONE), (1.5, "product", {"asset": "red"}))
    pic = film()
    assert duo.apply(pic, {**L, "start": 1.0}, .5, ctx()) is pic and duo.apply(pic, L, 4.0, ctx()) is pic
    assert np.array_equal(draw(L, .8), draw(L, .8)) and not np.array_equal(draw(L, .8), draw(L, 1.2))
    assert np.abs(draw(L, 0.0) - pic).mean() < .02 and np.abs(draw(L, 3.99) - pic).mean() < .02  # it grows out of the film and back into it


def test_split_shows_the_goods_above_and_the_whole_head_below():
    px, seam = draw(layer((0, "split", ONE)), 1.5), duo.seam({}, (W, H)) // 2
    assert np.abs(px[seam // 2, 40] - np.array(BLUE) / 255).max() < .25
    x0, y0, x1, y1 = head(px)
    assert y0 > seam + 10 and y1 < H // 2 and abs((x0 + x1) / 2 - W / 4) < 30 and x1 - x0 > .15 * W / 2


def test_product_hides_the_speaker_and_inset_keeps_a_small_one():
    assert head(draw(layer((0, "product", ONE)), 1.5)) is None
    who = duo.rects({}, "inset", (W, H))[0]
    x0, y0, x1, y1 = head(draw(layer((0, "inset", ONE)), 1.5))
    assert who[0] / 2 <= x0 and x1 <= who[2] / 2 and who[1] / 2 <= y0 and y1 <= who[3] / 2
    assert who[3] < .82 * H and who[0] > .04 * W  # clear of the buttons of the apps


@pytest.mark.parametrize("a, b", [(a, b) for a in duo.LAYOUTS[1:] for b in duo.LAYOUTS[1:]])
def test_no_hole_opens_on_the_way_from_one_layout_to_another(a, b):
    L = layer((0, a, ONE), (1.0, b, {"asset": "red"}))
    for t in np.arange(0, 4, 1 / 15):
        assert (draw(L, t, k=.25).max(-1) < .02).mean() < .001, (a, b, t)


def test_every_shape_of_picture_and_a_wide_film():
    for w, h in ((1600, 500), (400, 1200), (700, 700)):
        px = draw(layer((0, "split", {"asset": "blue"})), 1.2, blue=image(BLUE, w, h))
        assert (px.max(-1) < .02).mean() < .001
    L, size = layer((0, "split", ONE)), (1920, 1080)
    px = duo.apply(np.full((270, 480, 3), .5, np.float32), L, 1.5, {**ctx(), "w": 1920, "h": 1080})
    assert np.abs(px[135, 60] - np.array(BLUE) / 255).max() < .25 and np.abs(px[135, 420] - .5).max() < .05  # side by side
    x, y = duo.captions_at(L, "split", size, 60)
    assert x < duo.seam(L, size)


def test_a_transparent_picture_stands_on_the_brand_and_a_clip_plays():
    cut = image(RED, 300, 300)
    px = draw(layer((0, "split", {"asset": "cut", "cut": True})), 1.5, cut=cut)
    assert px[60, 20, 2] > 1.5 * px[60, 20, 0]  # the ground is the client's blue
    L = layer((0, "product", {"asset": "x", "clip": True}))
    assert draw(L, .7)[480, 270, 2] > .6 and draw(L, 2.0)[480, 270, 0] > .6


def test_one_layer_of_the_package_only_moves_with_the_speaker():
    mine = np.zeros((960, 540, 4), np.float32)
    mine[300:400, 200:300] = 1
    out = duo.apply(mine, layer((0, "split", ONE)), 1.5, ctx())
    assert out.shape == mine.shape and out[:400].max() == 0 and out[..., 3].max() > .99


def chat():
    """A made-up message: a light page with two dark lines, and a number at the top."""
    px = np.full((500, 800, 4), 255, np.uint8)
    rng = np.random.default_rng(1)
    px[30:70, 100:700, :3] = np.where(rng.random((40, 600, 1)) > .5, 0, 255)
    px[220:250, 100:700, :3] = np.where(rng.random((30, 600, 1)) > .5, 20, 255)
    return skia.Image.fromarray(px, skia.kRGBA_8888_ColorType)


def test_the_highlighter_runs_from_right_to_left_over_the_line_and_the_number_cannot_be_read():
    it = {"asset": "chat", "proof": True, "mark": [[.125, .42, .75, .1]], "hide": [[.1, .04, .8, .12]]}
    yellow = lambda px: np.nonzero(((px[..., 0] > .8) & (px[..., 2] < .45) & (px[..., 1] > .7))[:430].sum(0) > 4)[0]
    early, late = (yellow(draw(layer((0, "split", it)), t, chat=chat())) for t in (.95, 1.8))
    assert late.max() - late.min() > 250 and early.min() > late.min() + 60 and abs(int(early.max()) - int(late.max())) < 12
    left = yellow(draw(layer((0, "split", it), rtl=False), .95, chat=chat()))
    assert left.max() < late.max() - 60
    img, _ = duo.clean(chat(), it["hide"])
    was, now = (q.toarray(colorType=skia.kRGBA_8888_ColorType)[30:70, 100:700, 0].astype(float) for q in (chat(), img))
    assert now.std() < .25 * was.std() and len(np.unique(np.round(now.mean(0) / 24))) <= 5


def test_dark_screenshots_keep_their_words_under_the_marker():
    px = np.full((400, 600, 4), (20, 22, 28, 255), np.uint8)
    px[190:210, 100:500, :3] = 240
    out = draw(layer((0, "split", {"asset": "d", "proof": True, "mark": [[.1, .4, .8, .2]]})), 2.0, d=skia.Image.fromarray(px, skia.kRGBA_8888_ColorType))
    box = duo.proof_box({}, skia.Rect(0, 0, W, duo.seam({}, (W, H))), 1.5)
    y, x = int(box.centerY() / 2), int(box.centerX() / 2)
    assert checks.contrast(out[y, x], out[y - int(.055 * box.height() / 2), x]) > 2.5


def test_faults_are_named_before_rendering():
    def why(L, have=("blue",)):
        tl = {**T.new(W, H, 30, "duo"), "duration_frames": 120, "layers": [{"id": "v", "type": "video"}, L], "segments": [{"source": "s1", "in": 0, "out": 120, "start": 0, "crop": [W, H], "frame_keys": [[0, 540, 960]]}]}
        T.validate(tl, {"s1": 120}, {n: {} for n in have})
    why(layer((0, "split", ONE)))
    for L, text in ((layer((0, "half", ONE)), "unknown layout"), (layer((0, "split", {})), "shows nothing"), (layer((0, "split", {"asset": "sun"})), "sun"), (layer((.5, "split", ONE)), "starts at 0"),
                    (layer((0, "split", {**ONE, "proof": True, "mark": [[.5, .5, .8, .1]]})), "from 0 to 1"), (layer((0, "split", ONE), (0.1, "inset", ONE)), "out of order")):
        with pytest.raises(StudioError, match=text):
            why(L)


# --- the director --------------------------------------------------------------------------------

def said(*w):
    return [{"w": q, "s": i * .6, "e": i * .6 + .5} for i, q in enumerate(w)]


class Bare:
    """A project with pictures and nothing else."""
    def __init__(self, tmp, **files):
        self.root, self.data = tmp, {"assets": {n: {"file": f"{n}{ext}"} for n, ext in files.items()}, "brief": {}}
        for n, ext in files.items():
            if ext == ".png":
                px = np.full((60, 60, 4), 255, np.uint8)
                px[..., 3] = 0 if n == "cut" else 255
                px[20:40, 20:40, 3] = 255
                cv2.imwrite(str(tmp / f"{n}.png"), px)

    def path(self, *a):
        return self.root.joinpath(*a)


LINE = said(*"هذا هو البيت الجديد وبيه حديقة كبيرة ومسبح وبعدها غرفة النوم والمطبخ وكلها جاهزة للسكن اليوم".split())


def test_each_picture_comes_on_its_word_and_the_speaker_is_seen_most_of_the_time(tmp_path):
    p, notes = Bare(tmp_path, a=".mp4", b=".mp4", c=".png", cut=".png"), []
    shots = duo_director.plan(p, {"pictures": [{"asset": "a", "say": "البيت"}, {"asset": "b", "say": "حديقة"}, {"asset": "c", "say": "غرفة"}, {"asset": "cut", "say": "المطبخ", "label": "المطبخ"}]}, LINE, LINE[-1]["e"], notes)
    at = {q["w"]: q["s"] for q in LINE}
    assert [round(s[0], 2) for s in shots if s[3]["asset"] == "b"][0] == pytest.approx(at["حديقة"] - duo_director.EARLY, abs=.01)
    assert all(b > a and b - a <= duo_director.ALONE + .01 for a, b, how, _ in shots if how == "product")
    assert sum(b - a for a, b, how, _ in shots if how == "product") <= .5 * LINE[-1]["e"]
    assert [s[2] for s in shots if s[3]["asset"] == "cut"] == ["split"] and all(b[0] >= a[1] - 1e-6 for a, b in zip(shots, shots[1:]))


def test_long_goods_bring_the_speaker_back_and_faults_say_which_picture(tmp_path):
    p, notes = Bare(tmp_path, a=".mp4", c=".png"), []
    shots = duo_director.plan(p, {"pictures": [{"asset": "a", "say": "البيت", "layout": "product", "for": 5}]}, LINE, LINE[-1]["e"], notes)
    assert [s[2] for s in shots] == ["product", "inset"] and "face" in " ".join(notes)
    for brief, text in (({"asset": "zz"}, "mfs add"), ({"asset": "a", "say": "مدرسة"}, "Picture 1"), ({"asset": "a", "layout": "third"}, "unknown layout"), ({"say": "البيت"}, "no asset"), ({"asset": "a", "proof": True}, "screenshot")):
        with pytest.raises(StudioError, match=text):
            duo_director.plan(p, {"pictures": [brief]}, LINE, LINE[-1]["e"], [])


def test_without_pictures_words_stand_in_and_the_person_is_told(tmp_path):
    notes = []
    shots = duo_director.plan(Bare(tmp_path), {}, LINE, LINE[-1]["e"], notes)
    assert shots and all(s[3].get("big") for s in shots) and "mfs add" in " ".join(notes)
    p = Bare(tmp_path, a=".mp4", c=".png", logo=".png")
    assert {s[3]["asset"] for s in duo_director.plan(p, {}, LINE, LINE[-1]["e"], [])} == {"a", "c"}


def test_captions_part_at_the_change_stand_on_the_goods_and_do_not_repeat_them():
    words = said("شوف", "البيت", "بالمنصور", "السعر", "هنا", "واضح")
    cap = {"start": 0.0, "end": 4.0, "size": 60, "groups": [{"s": 0, "e": 3.6, "words": words}]}
    L = layer((0, "split", ONE), (1.8, "split", {"big": "السعر"}), end=2.9, start=.6)
    duo_director.regroup(cap, duo_director.changes([L]), 4)
    assert [w["w"] for g in cap["groups"] for w in g["words"]] == [w["w"] for w in words]
    assert not [g for g in cap["groups"] for t in duo_director.changes([L]) if g["s"] + .02 < t < g["e"] - .02]
    duo_director.lift_captions(cap, L, (W, H))
    seam = duo.seam({}, (W, H))
    up = [g for g in cap["groups"] if g.get("y")]
    assert up and all(g["y"] + 60 < seam for g in up) and not any([w["w"] for w in g["words"]] == ["السعر"] for g in cap["groups"])


def test_areas_of_a_picture_are_read_or_refused():
    assert inserts.areas([".1,.2,.5,.1"]) == [[.1, .2, .5, .1]]
    for bad in ("1,2,3", "a,b,c,d", ".1,.2,3,.1", ".1,.1,0,.1"):
        with pytest.raises(StudioError):
            inserts.areas([bad])


def test_the_style_keeps_type_off_the_speaker():
    assert styles()["duo"]["behind"] == "clear" and "duo" in effects.TYPES


# --- whole films ---------------------------------------------------------------------------------

@pytest.mark.slow
def test_a_film_with_its_goods_and_a_proof_over_another_style(tmp_path, capsys):
    a, b, c = tmp_path / "goods.png", tmp_path / "goods.mp4", tmp_path / "chat.png"
    cv2.imwrite(str(a), np.full((800, 900, 3), (200, 80, 40), np.uint8))
    chat().save(str(c), skia.kPNG)
    from mfs_core.media import ffmpeg
    ffmpeg("-f", "lavfi", "-i", "testsrc2=size=640x480:rate=30:duration=3", "-pix_fmt", "yuv420p", b)
    p = e2e.fresh(tmp_path, style="duo", headline="سر المحتوى", colors="#0b3a7a,#fdc50a",
                  pictures=[{"asset": "one", "say": "الأول"}, {"asset": "two", "say": "القوي", "layout": "product"}, {"asset": "one", "say": "التصوير", "layout": "inset", "label": "التصوير"}])
    p.add_asset("one", a)
    p.add_asset("two", b)
    p.save()
    pipeline.edit(p)
    _, rep = pipeline.preview(p)
    e2e.keep_mattes(p)
    assert rep["ok"] and not [i for i in rep["items"] if i["level"] != "pass" and i["check"] in ("face covered", "text in frame", "overlap", "contrast", "still picture")], rep["items"]
    tl = T.Document(p).load()
    made = [x for x in tl["layers"] if x["type"] == "duo"]
    assert made[0]["title"]["text"] == "سر المحتوى" and {s["layout"] for x in made for s in x["shots"]} == {"split", "product", "inset"}
    # the proof, on a film of another style
    p.data["brief"] = {"style": "minimal"}
    p.save()
    pipeline.edit(p)
    before = T.Document(p).load()
    assert cli.main(["effect", str(p.root), "proof", "--at", "1.0", "--pictures", str(c), "--mark", ".125,.42,.75,.1", "--hide", ".1,.04,.8,.12"]) == 0
    tl = T.Document(p).load()
    L = next(x for x in tl["layers"] if x["id"] == "proof-1")
    cap = next(x for x in tl["layers"] if x["type"] == "captions")
    assert L["shots"][0]["layout"] == "split" and L["face"] and any(g.get("for") == "proof-1" for g in cap["groups"])
    assert cli.main(["effect", str(p.root), "proof", "--at", "1.5", "--pictures", str(c)]) != 0 and "on screen" in capsys.readouterr().err
    from mfs_render.render import Renderer
    r = Renderer(Project(p.root), tl, 360)
    r.prepare()
    px = r.still(int((L["start"] + 1.6) * 30)).astype(int)
    assert ((px[..., 0] > 200) & (px[..., 2] < 120) & (px[..., 1] > 170)).sum() > 400  # the marker
    assert cli.main(["effect", str(p.root), "remove", "--id", "proof-1"]) == 0
    after = T.Document(p).load()
    assert [x["id"] for x in after["layers"]] == [x["id"] for x in before["layers"]] and after["audio"]["sfx"] == before["audio"]["sfx"]
    assert not any("y" in g for x in after["layers"] if x["type"] == "captions" for g in x["groups"])
    json.dumps(after)
