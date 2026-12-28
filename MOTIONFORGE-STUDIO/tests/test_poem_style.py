"""Style 21, poem: drawn places for a poem, words that light up as they are said."""
import cv2
import numpy as np
import pytest
import skia
import soundfile as sf

import media as M
from mfs_audio import synth
from mfs_core import cli, pipeline
from mfs_core import poem_director as D
from mfs_core.director import styles
from mfs_core.errors import StudioError
from mfs_motion import poem as S
from mfs_motion import scenes
from mfs_project.project import Project

ST, SIZE, U = styles()["poem"], (1080, 1920), 0.12
F, C = ST["fonts"], {k: ST["palette"][k] for k in S.COLOURS}
OWN = "void main(){vec2 p=pix();o=vec4(vec3(.05,.1,.2)+vec3(3.,1.,.3)*exp(-dot(p,p)*(40.-30.*V.y))+texture(X,p+.5).rgb*.2,1.);}"


def word(text, t, group=0, **kw): return {"text": text, "t": t, "group": group, **kw}


def film(names=("alley",), each=4., words=(), **kw):
    return {"id": "film", "type": "poem", "kind": "film", "start": 0.0, "end": len(names) * each, "font": F["display"], "bold": F["bold"], "small": F["body"], "colors": C, "words": list(words),
            "scenes": [{"scene": n, "start": i * each, **({"code": OWN, "pictures": ["a"]} if n == "own" else {})} for i, n in enumerate(names)], **kw}


def image(name):
    px = np.full((60, 60, 4), 255, np.uint8)
    return skia.Image.fromarray(px, skia.kRGBA_8888_ColorType)


def spoken(text, t=.3):
    """Words half a second apart; | is a pause."""
    out = []
    for w in text.split():
        if w == "|":
            t += 1.6
        else:
            out.append({"w": w, "s": round(t, 2), "e": round(t + .4, 2)})
            t += .5
    return out


def test_registered_and_valid():
    assert scenes.of({"type": "poem"}) is S and S.problems(film(["alley", "own"])) == [] and S.assets(film(["alley", "own"])) == ["a"]


def test_problems_in_words():
    say = lambda **kw: " ".join(S.problems(film(**kw)))
    assert "no 'neon'" in say(colors={"ink": "#ffffff", "main": "#ffffff", "second": "#ffffff"}) and "unknown scene 'moon'" in say(names=["moon"])
    assert "not in order" in " ".join(S.problems({**film(["alley", "home"]), "scenes": [{"scene": "alley", "start": 0}, {"scene": "home", "start": .2}]}))
    assert "unknown place" in say(words=[word("x", 1, place="left")]) and "no t" in say(words=[{"text": "x"}]) and "more than 8" in say(words=[word("x", 1)] * 9)
    assert "GLSL" in " ".join(S.problems({**film(), "scenes": [{"scene": "own", "start": 0}]})) and "unknown cut" in " ".join(S.problems({**film(), "scenes": [{"scene": "alley", "start": 0, "cut": "spin"}]}))


@pytest.mark.parametrize("name", sorted(S.SCENES_))
def test_every_scene_draws_moves_and_differs(name):
    L = film([name, "star" if name != "star" else "alley"], 5.)
    a, b = (S.frame(L, t, SIZE, U, None, image).astype(float) for t in (1.2, 4.))
    assert a.shape == (230, 130, 3) and a.std() > 8 and 4 < b.mean() < 235 and np.abs(a - b).mean() > .8


def test_the_drawings_are_there():
    for name, (_, common, pics, place, look, cue, ar) in S.SCENES_.items():
        assert S._code(common) and (name == "own" or S._code(S.SAME.get(name, name))) and place in S.PLACES and look in ("ink", "neon") and 0 <= cue < 1 and ar
        assert all(S._drawn(p).shape[2] == 4 for p in pics.values())


def test_words_are_a_layer_of_their_own_inside_the_picture_and_read_from_the_right():
    ws = [word("ضحكة", 1.), word("الجار", 1.5), word("البيت", 2., row=1)]
    for size in (SIZE, (1080, 1350), (1080, 1080), (1920, 1080)):
        for place in S.PLACES:
            L = film(words=[{**w, "place": place} for w in ws])
            box = [S.on_screen(L, q, size)[0] for q in L["words"]]
            assert box[1][2] < box[0][0] and box[2][1] > box[0][1] and all(b[0] > .02 * size[0] and b[2] < .98 * size[0] and b[1] > .04 * size[1] and b[3] < .87 * size[1] for b in box)
    L = film(words=ws)
    full, none, one = (S.frame(L, 3.2, SIZE, .25, words=w).astype(int) for w in (True, False, [1]))  # a list names the words to leave out
    d = np.abs(full - none).max(2) > 90
    x = [int(v * .25) for v in S.on_screen(L, L["words"][1], SIZE)[0]]
    assert d[x[1]:x[3], x[0]:x[2]].mean() > .15 and np.abs(one - none)[x[1]:x[3], x[0]:x[2]].max(2).mean() < 25


def test_a_word_lights_up_when_it_is_said_and_long_lines_shrink():
    L = film(words=[word("كرسي", 1.), word("فارغ", 2.5)])
    box = [int(v * .2) for v in S.on_screen(L, L["words"][1], SIZE)[0]]
    ink = lambda t: (S.frame(L, t, SIZE, .2)[box[1]:box[3], box[0]:box[2]].min(2) > 225).mean()
    assert ink(2.4) < .02 < ink(3.5)
    long = film(words=[word(w, 1.) for w in "والمستشفيات بالمسؤوليات والاستثمارات".split()])
    assert min(S.on_screen(long, q, SIZE)[0][0] for q in long["words"]) > 60


def test_a_hard_cut_flashes_and_a_mix_does_not():
    light = lambda cut: [S.frame({**film(["doors", "alley_now"]), "scenes": [{"scene": "doors", "start": 0}, {"scene": "alley_now", "start": 4., "cut": cut}]}, t, SIZE, U).mean() for t in (3.95, 4.02)]
    a, b = light("flash"), light("mix")
    assert a[1] > a[0] + 80 and abs(b[1] - b[0]) < 15


def test_the_gate_opens_on_what_comes_next():
    a, b = (S.frame(film(["gate", n]), 3.9, SIZE, U).astype(int) for n in ("river", "city"))
    assert np.abs(a - b)[80:150, 45:85].mean() > 12


def test_places_come_from_what_is_said():
    ws = spoken("قبل جان الجار للجار | وهسه كلمن بابه مسدود | شايب وحيد يمه الدولار مكدس | وبغداد بالليل تبجي على النهر")
    sc = D.choose_scenes(ws, 16., [])
    assert [q["scene"] for q in sc] == ["doors", "alley_now", "chair", "city"] and sc[1]["cut"] == "flash" and sc[2]["money"] and sc[2]["cue"] == next(w["s"] for w in ws if w["w"] == "الدولار")
    assert sc[0]["start"] == 0 and all(D.LEAST <= b["start"] - a["start"] for a, b in zip(sc, sc[1:]))
    assert D.choose_scenes([], 30., [])[0]["start"] == 0 and len({q["scene"] for q in D.choose_scenes([], 30., [])}) == 4  # nothing said: places follow each other
    lines = D.choose_lines(ws, sc, 16.)
    assert "الدولار" not in " ".join(q["text"] for q in D.choose_lines(ws, sc, 16., {(w["w"], w["s"]) for w in ws if w["w"] == "الدولار"}))
    shown = " ".join(q["text"] for q in lines).replace("|", " ")
    assert "الجار" in shown and "الدولار" in shown and all(len(q["at"]) <= 3 for q in lines)


def test_scenes_and_lines_follow_the_brief():
    ws, notes = spoken("قبل جان الجار للجار | وهسه كلمن بابه مسدود"), []
    sc = D.set_scenes(["alley", {"scene": "doors", "say": "الجار"}, "river", {"scene": "home", "at": 5.0, "cue_say": "مسدود"}], ws, 8., notes)
    assert [round(q["start"], 2) for q in sc] == [0, .95, 2.98, 5.0] and sc[3]["cue"] == 5.4 and not notes
    q = D.set_lines([{"text": "الجار|للجار"}, {"text": "غير موجود"}, {"text": "بابه مسدود", "until": 7.5}], ws, sc, 8., notes)
    assert [w["text"] for w in q] == ["الجار", "للجار", "بابه", "مسدود"] and [w["t"] for w in q] == [1.3, 1.8, 4.9, 5.4] and q[0]["row"] == 0 and q[1]["row"] == 1
    assert q[2]["end"] == 7.5 and "غير موجود" in notes[0] and "left out" in notes[0]


def test_only_words_heard_clearly_are_shown_until_the_text_is_corrected():
    said = [{**w, "p": .2 if w["w"] == "الدولار" else .9} for w in spoken("شايب وحيد يمه الدولار مكدس")]
    a, segs = {"id": "s1", "speech": {"words": said}}, [{"source": "s1", "in": 15, "out": 300, "start": 0}]
    ws = [{"w": w["w"], "s": round(w["s"] - .5, 3), "e": w["e"] - .5} for w in said[1:]]
    assert {w for w, _ in D.unsure(ws, segs, [a], 30)} == {"الدولار"}
    assert D.unsure(ws, segs, [{**a, "speech": {"words": said, "corrected": True}}], 30) == set()


def test_music_under_a_voice_is_heard():
    sr = 44100
    t = np.arange(6 * sr) / sr
    talk = ((t % 2) < 1) * np.sin(2 * np.pi * 180 * t) * .3
    ws = [{"w": "x", "s": s, "e": s + 1} for s in (0, 2, 4)]
    rng = np.random.default_rng(1)
    assert not D.has_music((talk + rng.normal(0, .001, len(t))).astype(np.float32), sr, ws)
    assert D.has_music((talk + .1 * np.sin(2 * np.pi * 330 * t)).astype(np.float32), sr, ws)


def test_colours_and_wrong_settings_are_named():
    assert D.colours(ST, {"colors": "#112233"})["ink"] == "#112233" and D.colours(ST, {})["main"] == ST["palette"]["main"]
    with pytest.raises(StudioError, match="not a colour"):
        D.colours(ST, {"colors": "red"})


@pytest.mark.slow
def test_music_alone_becomes_a_drawn_film_that_keeps_its_sound(tmp_path):
    sf.write(tmp_path / "song.wav", synth.music("cinematic", 9)[0], synth.SR)
    assert cli.main(["new", str(tmp_path / "p"), "--voice", str(tmp_path / "song.wav")]) == 0
    p = Project(tmp_path / "p")
    p.data["brief"] = {"style": "poem", "poem": {"scenes": ["river", {"scene": "own", "at": 3, "code": OWN}, {"scene": "home", "at": 6}], "lines": [{"text": "ليل|هادئ", "at": 1.0}], "sound": "whole"}, "cta": {"handle": "@mfs"}}
    p.data["settings"] = {"render": {"workers": 2, "preview_height": 480}}
    p.save()
    pipeline.analyze(p)
    tl, notes = pipeline.edit(p)
    L = tl["layers"][-1]
    assert [q["scene"] for q in L["scenes"]] == ["river", "own", "home"] and tl["audio"]["voice"] == {"enabled": False} and tl["audio"]["music"]["asset"] == "voice"
    assert any("poet" in n for n in notes) and [q["text"] for q in L["words"]] == ["ليل", "هادئ", "@mfs"]
    out, report = pipeline.preview(p)
    assert report["ok"], [i for i in report["items"] if i["level"] == "fail"]


def test_an_unknown_scene_is_named(tmp_path):
    a = {"id": "s1", "info": {"duration": 4., "frames": 120, "width": 1080, "height": 1920, "fps": 30}, "speech": {"words": [{"w": "قبل", "s": .5, "e": .9}]}, "faces": [], "scan": []}
    p = Project.create(tmp_path / "p")
    for poem, said in (({"scenes": ["moon"]}, "Unknown scene 'moon'"), ({"sound": "loud"}, "poem.sound must be")):
        p.data["brief"] = {"poem": poem}
        with pytest.raises(StudioError, match=said):
            D.direct(p, [a], ST, "poem", SIZE, None, [], lambda m: None)
