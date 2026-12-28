"""Style 20, app3d: the 3D film of an app, from a voice, from music alone, and from the words of the footage."""
import json

import cv2
import numpy as np
import pytest
import skia
import soundfile as sf

import media as M
from mfs_audio import synth
from mfs_core import app3d_director as D
from mfs_core import cli, pipeline
from mfs_core.director import styles
from mfs_core.errors import StudioError
from mfs_motion import app3d as S
from mfs_motion import app3d_art as A
from mfs_motion import scenes
from mfs_project.project import Project

ST, SIZE, U = styles()["app3d"], (1080, 1920), 0.12
F = ST["fonts"]


def word(part, text, t, **kw): return {"text": text, "t": t, "part": part, **kw}


def film(**kw):
    ws = [word("item0", "برگر", 1.4), word("circle0", "ماما", 2.2), word("glass0", "كلشي", 4.6), word("glass1", "بتطبيق", 5.0), word("glass2", "واحد", 5.5), word("wall0", "وخصم", 6.6), word("wall1", "لحد", 7.1),
          word("wall2", "50%", 7.6), word("neon0", "نزّله", 9.3), word("neon1", "هسه", 9.9), word("neon2", "واطلب!", 11.0), word("tag", "كلشي بتطبيق واحد", 13.4)]
    return {"id": "film", "type": "app3d", "kind": "film", "start": 0.0, "end": 15.5, "font": F["display"], "small": F["body"], "ui": F["bold"], "colors": {"main": "#e0243f", "second": "#ffa511"}, "brand": "طلباتي",
            "cuts": [4.4, 6.4, 9.2, 13.0], "items": [{"asset": "a"}, {}], "circles": [{"asset": "a"}], "tiles": [], "sections": [["مطاعم"]], "outline": ["مطاعم"], "hello": ["", "أهلاً"], "note": ["خصم", ""], "buttons": ["اطلب", "المزيد"], "words": ws, **kw}


@pytest.fixture(scope="module")
def image():
    px = np.zeros((300, 400, 4), np.uint8)
    cv2.ellipse(px, (200, 150), (180, 130), 0, 0, 360, (240, 160, 40, 255), -1)
    im = skia.Image.fromarray(px, skia.kRGBA_8888_ColorType)
    return lambda name: im


def test_registered_and_valid():
    assert scenes.of({"type": "app3d"}) is S and S.problems(film()) == [] and S.assets(film()) == ["a", "a"]


def test_problems_in_words():
    say = lambda **kw: " ".join(S.problems(film(**kw)))
    assert "no 'second'" in say(colors={"main": "#ff0000"}) and "cuts needs" in say(cuts=[4, 3, 9, 13]) and "cuts needs" in say(cuts=[1.0, 6.4, 9.2, 13.0])
    assert "unknown part 'glass7'" in say(words=[word("glass7", "x", 5)]) and "there twice" in say(words=[word("tag", "x", 5), word("tag", "y", 5)]) and "no entry in items" in say(words=[word("item2", "x", 1)])


def test_every_scene_runs_forward_and_changes_on_its_cut():
    for cuts in ([4.4, 6.4, 9.2, 13.0], [6.85, 8.6, 10.95, 13.0], [3.2, 4.2, 5.6, 7.1], [9, 14, 20, 27]):
        ws = [q for q in film()["words"] if q["part"][:-1] in ("item", "circle")]
        for k, a, b in (("glass", cuts[0], cuts[1]), ("wall", cuts[1], cuts[2]), ("neon", cuts[2], cuts[3])):
            ws += [word(f"{k}{i}", "كلمة", a + (b - a) * (.05 + .25 * i)) for i in range(3)]
        L = film(cuts=cuts, end=cuts[3] + 2.5, words=ws)
        f = S.clock(L)
        t = np.linspace(S.stops(L)[1], L["end"], 2000)
        assert (np.diff(f(t)) >= -1e-9).all(), cuts
        assert np.allclose(f(cuts), S.CUTS[:4], atol=1e-6)


def test_the_camera_stops_at_what_is_named_and_passes_by_what_has_no_time():
    L = film(words=[word("circle0", "بابا", .5), word("item0", "برگر", 1.4), word("item1", "مندي", 2.4), *film()["words"][2:]], cuts=[5.5, 7, 9.5, 13])
    st, orbit = S.stops(L)
    assert [p for p, _, _ in st] == ["item0", "item1"] and st[-1][2] == orbit == pytest.approx(5.5 - 1.41)
    assert all(b - a > .3 for _, a, b in st)


def test_letters_are_taken_apart_in_reading_order():
    ls, w = A.letters("واطلب!", F["display"])
    assert len(ls) == 6 and ls[0][1] > ls[1][1] > ls[4][1] > ls[5][1] and w > 2  # the "!" comes last, on the left
    ls, _ = A.letters("Go!", F["display"])
    assert len(ls) == 3 and ls[0][1] < ls[1][1] < ls[2][1]


def test_the_mark_is_what_stands_on_the_logos_ground():
    px = np.zeros((300, 300, 4), np.uint8)
    cv2.rectangle(px, (10, 10), (290, 290), (220, 30, 60, 255), -1)
    cv2.rectangle(px, (90, 120), (210, 180), (255, 255, 255, 255), -1)
    tile = A.mark(skia.Image.fromarray(px, skia.kRGBA_8888_ColorType), "x", F["display"])
    assert tile.shape[1] / tile.shape[0] == pytest.approx(120 / 60, rel=.15) and (tile[:, :, 3] > 128).mean() > .7
    px = np.zeros((300, 300, 4), np.uint8)
    cv2.circle(px, (150, 150), 80, (10, 10, 10, 255), 14)
    free = A.mark(skia.Image.fromarray(px, skia.kRGBA_8888_ColorType), "x", F["display"])
    assert abs(free.shape[0] - free.shape[1]) < 10 and (free[:, :, 3] > 128).mean() < .5 and free[free[:, :, 3] > 250][:, :3].min() > 200


def test_every_scene_draws_in_the_brands_colour(image):
    ts = (.5, 1.1, 1.7, 2.5, 3.4, 4.2, 4.9, 6.0, 6.9, 8.0, 9.0, 9.7, 10.6, 12.0, 14.5)
    seen = [S.frame(film(samples=2), t, SIZE, U, None, image) for t in ts]
    assert all(p.shape == (230, 130, 3) and p.std() > 4 for p in seen)
    assert all(np.abs(a.astype(int) - b).mean() > .8 for a, b in zip(seen, seen[1:]))
    blue = S.frame(film(samples=2, colors={"main": "#1f56d8", "second": "#ffa511"}), 5.6, SIZE, U, None, image).astype(int)
    red = seen[6].astype(int)
    assert red[:, :, 0].mean() > 2 * red[:, :, 2].mean() and blue[:, :, 2].mean() > 2 * blue[:, :, 0].mean()


def test_words_are_a_layer_of_their_own_and_stay_in_the_picture(image):
    a, b = (S.frame(film(samples=2), 5.8, SIZE, U, None, image, words=w).astype(int) for w in (True, False))
    assert np.abs(a - b).max() > 100
    for size in ((1080, 1920), (1080, 1080), (1920, 1080)):
        L = film()
        for q in L["words"]:
            if not S.moving(q):
                x0, y0, x1, y1 = S.on_screen(L, q, size)[0]
                assert x0 > 0 and y0 > 0 and x1 < size[0] and y1 < size[1] and x1 - x0 > .03 * size[0], (q["text"], size, x0, y0, x1, y1)


def test_the_cameras_way_is_not_taken_for_an_overlap():
    L = film()
    ws = {q["part"]: S.on_screen(L, q, SIZE)[1] for q in L["words"] if not S.moving(q)}
    for a, b in (("wall0", "wall1"), ("wall1", "wall2"), ("neon0", "neon1"), ("neon1", "neon2"), ("glass0", "glass1"), ("glass1", "glass2")):
        p, q = ws[a], ws[b]
        both = max(0, min(p[2], q[2]) - max(p[0], q[0])) * max(0, min(p[3], q[3]) - max(p[1], q[1]))
        assert both < .15 * min((k[2] - k[0]) * (k[3] - k[1]) for k in (p, q)), (a, b)


def test_long_words_are_made_smaller(image):
    L = film(words=[{**q, "text": "المستشفيات"} if q["part"][:-1] in ("glass", "wall", "neon") else q for q in film()["words"]])
    for q in L["words"][2:]:
        x0, _, x1, _ = S.on_screen(L, q, SIZE)[0]
        assert x0 > 0 and x1 < 1080, (q["part"], x0, x1)


def test_scenes_of_a_film_to_music_change_on_its_hits():
    hs = [(t, 9.0) for t in (1.9, 4.2, 6.5, 7.0, 7.4, 9.3, 9.9, 11.2, 12.2, 13.1)]
    cuts, at, strike = D.to_music(15.5, hs, ["item0", "circle0", "item1"], {"glass": ["a"], "wall": ["a", "b", "c"], "neon": ["a", "b", "c"]})
    assert cuts == [4.2, 6.5, 9.3, 13.1] and at["wall1"] == 7.0 and at["wall2"] == 7.4 and at["neon2"] == 11.2 and strike == 12.2
    with pytest.raises(StudioError):
        D.to_music(8.0, hs, [], {})


def test_hits_are_heard_where_they_are():
    x = np.zeros(44100 * 6, np.float32)
    r = np.random.default_rng(1)
    for t in (1.0, 2.5, 4.2):
        i = int(t * 44100)
        x[i:i + 4000] += r.normal(size=4000) * np.exp(-np.arange(4000) / 800)
    got = [h for h, v in D.hits(x, 44100) if v > 3]
    assert len(got) == 3 and np.allclose(got, (1.0, 2.5, 4.2), atol=.05)


def test_colours_are_the_brands():
    assert D.colours(ST, {"colors": "#0b3a7a, #fdc50a"}) == {"main": "#0b3a7a", "second": "#fdc50a"} and D.colours(ST, {}) == {"main": "#e0243f", "second": "#ffa511"}
    with pytest.raises(StudioError):
        D.colours(ST, {"colors": "red"})


SAID = "ماما تريد برگر والصغير يريد دونات. افتح التطبيق. كلشي بمكان واحد، وخصم لحد خمسين. نزله هسه واطلب."
APP = {"items": [{"name": "برگر", "asset": "dish"}, {"name": "دونات", "asset": "dish"}], "circles": [{"name": "ماما", "asset": "dish"}], "glass": ["كلشي", "بمكان", "واحد"],
       "wall": ["وخصم", "لحد", {"text": "50%", "say": "خمسين"}], "neon": ["نزله", "هسه", "واطلب"], "tag": "كلشي بمكان واحد"}


def project(root, sound, tmp, **brief):
    assert cli.main(["new", str(root), "--voice", str(sound)]) == 0
    p, px = Project(root), np.zeros((300, 400, 4), np.uint8)
    cv2.ellipse(px, (200, 150), (180, 130), 0, 0, 360, (30, 140, 220, 255), -1)
    cv2.imwrite(str(tmp / "dish.png"), px)
    p.add_asset("dish", tmp / "dish.png")
    p.data["brief"] = json.loads(json.dumps({"style": "app3d", "brand": "سلة", "colors": "#7a3ff2", "pauses": "keep", "language": "ar", **brief}))
    p.data["settings"] = {"render": {"workers": 3, "preview_height": 480}}
    p.save()
    return p


@pytest.mark.slow
def test_a_voice_becomes_the_film(tmp_path):
    p = project(tmp_path / "p", M.voice("app3d", SAID, "ar-IQ-BasselNeural")[0], tmp_path, app=APP, cta={"headline": "سلة", "handle": "@demo"})
    pipeline.analyze(p)
    (tmp_path / "s.txt").write_text(SAID, encoding="utf-8")
    assert cli.main(["transcript", str(p.root), "--script", str(tmp_path / "s.txt")]) == 0
    tl, notes = pipeline.edit(p)
    L, ws = tl["layers"][-1], {q["part"]: q for q in tl["layers"][-1]["words"]}
    assert [q["text"] for q in L["words"]] == ["برگر", "دونات", "ماما", "كلشي", "بمكان", "واحد", "وخصم", "لحد", "50%", "نزله", "هسه", "واطلب", "كلشي بمكان واحد", "@demo"] and not any("Not heard" in n for n in notes)
    heard = {D.D.norm(w["w"]): w["s"] for a in pipeline._analyses(p, lambda m: None) for w in a["speech"]["words"]}
    assert abs(ws["glass0"]["t"] - heard["كلشي"]) < .25 and abs(ws["wall0"]["t"] - heard["وخصم"]) < .25 and tl["audio"]["music"]["cuts"] == L["cuts"] and len(tl["audio"]["sfx"]) > 30
    _, report = pipeline.preview(p)
    assert report["ok"], [i for i in report["items"] if i["level"] == "fail"]
    assert not [i for i in report["items"] if i["check"] in ("text in frame", "overlap") and i["level"] != "pass"]


@pytest.mark.slow
def test_music_alone_becomes_the_film(tmp_path):
    sf.write(tmp_path / "song.wav", synth.music("energetic", 20)[0], synth.SR)
    p = project(tmp_path / "p", tmp_path / "song.wav", tmp_path, app={**APP, "sound": "music"})
    pipeline.analyze(p)
    tl, notes = pipeline.edit(p)
    assert tl["duration_frames"] == 465 and tl["audio"]["voice"] == {"enabled": False} and tl["audio"]["music"]["asset"] == "voice" and not tl["audio"]["sfx"]
    assert any(n.startswith("Your music leads") for n in notes) and not any("Synthesised" in n for n in notes)
    _, report = pipeline.preview(p)
    assert report["ok"], [i for i in report["items"] if i["level"] == "fail"]


def test_an_unknown_picture_is_named():
    class P:
        data = {"brief": {"app": {"items": [{"name": "x", "asset": "nothing"}]}}, "assets": {}, "name": "n"}
        fps, blank = 30, True
    a = {"id": "s1", "info": {"width": 1080, "height": 1920, "duration": 7.0, "frames": 210}, "faces": [], "scan": {}, "speech": {"words": [{"w": "x", "s": 1.0, "e": 1.4}], "vad": []}}
    with pytest.raises(StudioError, match="nothing"):
        D.direct(P(), [a], ST, "app3d", (1080, 1920), None, [], None)
