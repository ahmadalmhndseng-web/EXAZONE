"""Style 25, the tower of words: rows on two faces, the last word of a line that slams and becomes the next roof."""
import numpy as np
import pytest
import skia
import soundfile as sf
from mfs_audio import synth
from mfs_core import cli, menu, pipeline
from mfs_core import tower_director as D
from mfs_core.director import styles
from mfs_core.errors import StudioError
from mfs_motion import scenes
from mfs_motion import tower as S
from mfs_project.project import Project

ST, SIZE, U = styles()["tower"], (1080, 1920), 0.15
C = {k: ST["palette"][k] for k in S.COLOURS}
LINES = (("كل", "كلمة", "*تقال", "بصدق", "تبني", "مدينة"), ("وكل", "وعد", "ينكسر", "يصير", "ذكرى"))


def film(lines=LINES, step=.45, rest=1.6, **kw):
    words, t = [], .1
    for n, q in enumerate(lines):
        for i, w in enumerate(q):
            words.append({"text": w.strip("*"), "t": round(t, 2), "line": n, **({"key": True} if w[0] == "*" else {}), **({"slam": True} if i == len(q) - 1 else {})})
            t += step
        t += rest
    return {"id": "film", "type": "tower", "kind": "film", "start": 0.0, "end": round(t, 2), "font": ST["fonts"]["display"], "small": ST["fonts"]["body"], "colors": C, "words": words, **kw}


def spoken(text, t=.3, step=.4):
    """Words one after the other; | is a pause."""
    out = []
    for w in text.split():
        if w == "|":
            t += 1.2
        else:
            out.append({"w": w, "s": round(t, 2), "e": round(t + step * .85, 2)})
            t += step
    return out


def shown(lines): return [[" ".join(w["w"] for w in row) for row in line] for line in lines]


# --- the layer ---------------------------------------------------------------------------------

def test_registered_with_its_lasting_number():
    assert scenes.of({"type": "tower"}) is S and S.problems(film()) == [] and S.assets(film()) == [] and S.assets(film(mark={"asset": "logo", "t": 1})) == ["logo"]
    assert menu.numbered()[24][1] == "tower"


def test_problems_in_words():
    say, L = lambda L: " ".join(S.problems(L)), film()
    w = L["words"]
    assert "no 'key'" in say({**L, "colors": {"ground": "#000000", "ink": "#ffffff"}}) and "needs words" in say({**L, "words": []})
    assert "unknown face" in say({**L, "words": [{**w[0], "face": "top"}, *w[1:]]}) and "unknown act" in say({**L, "words": [{**w[0], "act": "jump"}, *w[1:]]})
    assert "in the order" in say({**L, "words": [w[1], w[0], *w[2:]]}) and "no line" in say({**L, "words": [{"text": "x", "t": 1}]}) and "is empty" in say({**L, "words": [{**w[0], "text": " "}, *w[1:]]})
    assert "needs one word with slam" in say({**L, "words": [{k: v for k, v in q.items() if k != "slam"} for q in w]}) and "only the last slam" in say({**L, "words": [{**w[0], "under": True}, *w[1:]]})
    assert "mark has no t" in say({**L, "mark": {"asset": "logo"}})


@pytest.mark.parametrize("size", [(1080, 1920), (1080, 1350), (1080, 1080), (1920, 1080)])
def test_every_word_is_whole_in_the_picture_when_it_is_said(size):
    L = film()
    for q in L["words"]:
        a, b, c, d = S.on_screen(L, q, size)[0]
        assert 0 < a < c < size[0] and 0 < b < d < size[1], (q["text"], a, b, c, d)
        assert d < size[1] * .87 and (c - a) > .16 * min(size), q["text"]  # above the buttons of the apps, and large


def test_a_word_is_drawn_from_the_second_it_is_said():
    L = film()
    q = L["words"][2]
    before, after = S.frame(L, q["t"] - .1, SIZE, U).astype(int), S.frame(L, q["t"] + .3, SIZE, U).astype(int)
    red = lambda p: ((p[..., 0] > 200) & (p[..., 1] < 90)).mean()
    assert red(after) > red(before) + .01
    assert np.array_equal(S.frame(L, 1.3, SIZE, U, seed=4), S.frame(L, 1.3, SIZE, U, seed=4))


def test_the_camera_never_jumps_and_never_stands_still():
    F = S.tower(film(), SIZE)
    for n, q in enumerate(F.lines):
        t = np.arange(max(0, q["from"]), min(F.shown[n + 1] if n + 1 < len(F.shown) else 9e9, F.end), 1 / 120)
        s = np.array([F.camera(n, v) for v in t])
        assert np.abs(np.diff(s, 2, axis=0)).max(0)[:3].max() < 1.6 and np.abs(np.diff(s[::12], axis=0)).max(1).min() > 1e-3


def test_a_slam_hits_and_becomes_the_roof():
    L = film()
    i, q = next((i, q) for i, q in enumerate(L["words"]) if q.get("slam"))
    F = S.tower(L, SIZE)
    ids = lambda t: [v[0] for v in F.things(t)]
    assert set(ids(q["t"] + .5)) & set(range(i)) == set() and i in ids(q["t"] + .5)  # the old tower is gone
    assert (i, 1) in ids(q["t"] + 1.6) and (i, 1) not in [v[0] for v in S.tower({**L, "echo": False}, SIZE).things(q["t"] + 1.6)]  # it echoes while nothing is said
    nxt = L["words"][i + 1]
    flat = next(v for v in F.things(nxt["t"] + .35) if v[0] == i)
    assert {i, i + 1} <= set(ids(nxt["t"] + .35)) and flat[4] < .6  # it lies on top, in the dark
    last = len(L["words"]) - 1
    assert last in ids(L["end"] - .1)


def test_a_word_waits_in_the_dark_and_words_play_out_their_sense():
    L = film((("سعر", "غالي", "يرخص", "بسرعة", "اليوم"),))
    w = L["words"]
    L = {**L, "words": [{**w[0], "t": .9, "from": 0.}, {**w[1], "t": 1.3, "act": "tall"}, {**w[2], "t": 1.8, "act": "sink"}, {**w[3], "t": 2.4}, {**w[4], "t": 2.9}]}
    F = S.tower(L, SIZE)
    light = lambda t: next(v for v in F.things(t) if v[0] == 0)[4]
    assert light(.5) < .4 * light(1.15) and S.shape("غالي", L["font"], 1.6)[2] == pytest.approx(1.6 * S.shape("غالي", L["font"])[2])
    k = lambda t: abs(np.linalg.det(next(v for v in F.things(t) if v[0] == 2)[2]))
    assert k(2.35) < k(2.02)


def test_the_name_and_the_mark_stand_under_and_over_the_last_slam():
    L = film()
    n, t = len(LINES), L["end"]
    L = {**L, "end": t + 3, "words": [*L["words"], {"text": "ابدأ اليوم", "t": t, "line": n, "slam": True}, {"text": "@demo", "t": t + .4, "line": n, "under": True, "size": .4}], "mark": {"asset": "logo", "t": t + .2, "ratio": 1.}}
    assert S.problems(L) == []
    F = {v[0]: v for v in S.tower(L, SIZE).things(t + 1.5)}
    y = lambda v: (v[2] @ [v[6] / 2, v[7] / 2, 1.])[1] / (v[2] @ [v[6] / 2, v[7] / 2, 1.])[2]
    k = len(L["words"])
    assert 0 < y(F["mark"]) < y(F[k - 2]) < y(F[k - 1]) < 1920
    logo = skia.Image.fromarray(np.full((64, 64, 4), (0, 255, 0, 255), np.uint8))
    p = S.frame(L, t + 1.5, SIZE, U, image=lambda a: logo)
    assert ((p[..., 1] > 200) & (p[..., 0] < 60)).mean() > .01


def test_the_light_follows_the_sound_and_goes_at_the_end():
    a, b = (S.ground(film(glow=[v] * 90), 1., 108, 192).mean() for v in (0., 1.))
    assert b > a * 1.3 and S.ground(film(dim=5.), 6., 108, 192).mean() < .4 * S.ground(film(), 6., 108, 192).mean()


def test_a_hair_before_zero_is_still_a_number():
    from mfs_motion import ease
    assert ease.glide(-1e-17) == 0 and ease.glide(1) == 1


# --- the automatic editor ----------------------------------------------------------------------

def test_lines_end_at_a_pause_on_a_word_that_carries():
    q = D.split(spoken("كل كلمة تقال بصدق تبني مدينة | وكل وعد ينكسر يصير ذكرى | نرجع نكتبها من جديد"))
    assert [line[-1]["w"] for line in q] == ["مدينة", "ذكرى", "جديد"]
    long = D.split(spoken("في بيت على نهر من نور " * 8))
    assert all(D.FEW <= len(v) <= D.MANY for v in long) and not any(D.leans(v[-1]["w"]) for v in long)


def test_lines_end_on_the_rhyme():
    words = spoken("نمشي سوية ونكتب حلمنا على الجدار ونسمع صوت قديم بعيد ينادي الأنهار ونرجع نحلم مرة ثانية بضوء النهار", step=.45)
    assert [v[-1]["w"] for v in D.split(words)] == ["الجدار", "الأنهار", "النهار"]


def test_a_small_word_stands_with_the_next():
    line = [{**w, "key": False} for w in spoken("نسأل عن قيمة الوقت")]
    assert shown([D.rows(line)]) == [["نسأل", "عن قيمة"]]


def test_the_marks_of_a_line():
    words, notes = spoken("نسأل عن قيمة الوقت | سعره غالي ويرخص اليوم"), []
    a, b = D.set_lines(["نسأل عن_قيمة *الوقت*", {"text": "سعره *غالي^* ويرخص~ اليوم"}], words, notes)
    assert shown([a, b]) == [["نسأل", "عن قيمة", "الوقت"], ["سعره", "غالي", "ويرخص", "اليوم"]] and not notes
    assert a[2][0]["key"] and not a[1][0]["key"] and (b[1][0]["key"], b[1][0]["act"], b[2][0]["key"], b[2][0]["act"], b[3][0]["key"]) == (True, "tall", False, "sink", False)
    assert b[1][0]["s"] == next(w["s"] for w in words if w["w"] == "غالي")
    q = D.set_lines(["*كلمتين سوية* هنا"], spoken("كلمتين سوية هنا"), notes)[0]
    assert [r[0]["key"] for r in q] == [True, True, False]


def _voice(tmp_path, words, seconds, brief=(), hum=False):
    t = np.arange(int(44100 * seconds)) / 44100
    x = .02 * np.sin(2 * np.pi * 220 * t)
    if hum:
        x = .2 * np.sin(2 * np.pi * 110 * t) + .4 * np.sin(2 * np.pi * 440 * t) * np.exp(-(t % .7) * 20)
    sf.write(tmp_path / "v.wav", x, 44100)
    assert cli.main(["new", str(tmp_path / "p"), "--voice", str(tmp_path / "v.wav"), "--style", "tower"]) == 0
    p = Project(tmp_path / "p")
    p.data["brief"].update(brief)
    p.save()
    pipeline.analyze(p)
    from mfs_core import jsonio
    f = p.path("analysis", "s1.json")
    a = jsonio.load(f)
    a["speech"]["words"], a["speech"]["corrected"] = words, True
    jsonio.save(f, a)
    return p


def test_a_voice_becomes_a_film(tmp_path):
    p = _voice(tmp_path, spoken("كل كلمة تقال بصدق تبني مدينة | وكل وعد ينكسر يصير ذكرى"), 8, {"tower": {"sound": "voice"}, "cta": {"headline": "ابدأ اليوم", "handle": "@demo"}, "badge": "x"})
    tl, notes = pipeline.edit(p)
    L, text = tl["layers"][-1], " ".join(notes)
    assert L["type"] == "tower" and [q["text"] for q in L["words"] if q.get("slam")] == ["مدينة", "ذكرى", "ابدأ اليوم"] and L["words"][-1]["text"] == "@demo" and "dim" not in L
    assert {e["name"] for e in tl["audio"]["sfx"]} <= set(synth.SFX) and "impact" in {e["name"] for e in tl["audio"]["sfx"]} and tl["audio"]["voice"]["enabled"]
    assert "'badge' of the brief is not shown" in text and len(L["glow"]) >= L["end"] * 10 - 1


def test_a_song_beats_before_the_voice_and_is_left_as_it_is(tmp_path):
    p = _voice(tmp_path, spoken("ليل وليل وليل على مدينة | وليل يطول ويصير ذكرى", 4.5), 11, hum=True)
    tl, notes = pipeline.edit(p)
    L = tl["layers"][-1]
    first = [q for q in L["words"] if q["line"] == 0]
    assert {q["text"] for q in first} == {"وليل"} or {q["text"] for q in first} == {"ليل"}
    assert len(first) > 2 and first[-1]["slam"] and first[-1]["t"] < 4.3 and L["dim"] < L["end"]
    assert tl["audio"]["voice"] == {"enabled": False} and tl["audio"]["music"]["asset"] == "voice" and not tl["audio"]["sfx"]
    p.data["brief"]["tower"] = {"refrain": "no"}
    assert next(q for q in pipeline.edit(p)[0]["layers"][-1]["words"])["t"] == 4.5


def test_mistakes_of_the_brief_and_the_quran(tmp_path):
    p = _voice(tmp_path, spoken("كل كلمة تقال بصدق تبني مدينة"), 5)
    for brief, said in (({"colors": "red"}, "is not a colour"), ({"tower": {"sound": "loud"}}, "must be"), ({"tower": {"lines": ["  "]}}, "has no text")):
        q = Project(p.root)
        q.data["brief"].update(brief)
        with pytest.raises(StudioError, match=said):
            pipeline.edit(q)
    from mfs_core import jsonio
    f = p.path("analysis", "s1.json")
    a = jsonio.load(f)
    a["speech"]["words"] = spoken("قل هو الله أحد الله الصمد لم يلد ولم يولد ولم يكن له كفوا أحد", step=.35)
    jsonio.save(f, a)
    with pytest.raises(StudioError, match="recitation of the Quran"):
        pipeline.edit(p)


@pytest.mark.slow
def test_the_film_renders_and_passes_the_checks(tmp_path):
    p = _voice(tmp_path, spoken("كل كلمة تقال بصدق تبني مدينة | وكل وعد ينكسر يصير ذكرى"), 8, {"tower": {"sound": "voice"}, "cta": {"headline": "ابدأ اليوم", "handle": "@demo"}})
    p.data["settings"] = {"render": {"workers": 2, "preview_height": 640}}
    p.save()
    pipeline.edit(p)
    _, report = pipeline.preview(p)
    assert report["ok"], [i for i in report["items"] if i["level"] == "fail"]
