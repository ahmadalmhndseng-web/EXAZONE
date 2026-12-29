"""Style 27, the drawn tale: figures that speak in painted places, things on their word, words above the head; and the check for a picture that stands still."""
import subprocess

import numpy as np
import pytest
import skia
import soundfile as sf
from mfs_audio import synth
from mfs_core import cli, jsonio, menu, pipeline
from mfs_core import tale_director as D
from mfs_core.director import styles
from mfs_core.errors import StudioError
from mfs_motion import scenes
from mfs_motion import tale as S
from mfs_motion import tale_people as W
from mfs_motion.tale_kit import Pen
from mfs_motion.tale_places import PLACES
from mfs_motion.tale_things import THINGS
from mfs_project.project import Project
from mfs_qc import checks

ST, SIZE, U = styles()["tale"], (1080, 1920), 0.2
SHAPES = ((1080, 1920), (1080, 1350), (1080, 1080), (1920, 1080))
C = {k: ST["palette"][k] for k in S.COLOURS}


def film(pages=None, words=None, **kw):
    pages = pages or [{"t": 0., "place": "room", "hero": "cup", "acts": [{"t": 0., "act": "talk"}]}, {"t": 3., "place": "kitchen", "hero": "cup", "things": [{"thing": "clock", "t": 3.5}]}]
    words = words or [{"text": "كوب", "t": .2, "group": 0}, {"text": "دافي", "t": .6, "group": 0, "key": True, "row": 1, "size": 1.22}, {"text": "كل", "t": 3.2, "group": 1}, {"text": "ساعة", "t": 3.5, "group": 1}]
    return {"id": "film", "type": "tale", "kind": "film", "start": 0., "end": 6., "font": ST["fonts"]["display"], "small": ST["fonts"]["body"], "colors": C, "scenes": pages, "words": words, **kw}


def spoken(text, t=.2, step=.4):
    """Words one after the other; | is a pause."""
    out = []
    for w in text.split():
        if w == "|":
            t += .6
        else:
            out.append({"w": w, "s": round(t, 2), "e": round(t + step * .85, 2)})
            t += step
    return out


# --- the layer ---------------------------------------------------------------------------------

def test_registered_with_its_lasting_number():
    assert scenes.of({"type": "tale"}) is S and S.problems(film()) == [] and S.assets(film()) == [] and menu.numbered()[26][1] == "tale"
    assert S.assets(film([{"t": 0, "place": "room", "things": [{"asset": "pic", "t": 1}]}], mark={"asset": "logo", "t": 1})) == ["pic", "logo"]


def test_problems_in_words():
    say, page = lambda *q, **k: " ".join(S.problems(film(list(q) or None, **k))), {"t": 0., "place": "room", "hero": "cup"}
    assert "unknown place 'moon'" in say({**page, "place": "moon"}) and "unknown figure 'robot'" in say({**page, "hero": "robot"}) and "unknown shot" in say({**page, "shot": "wide"})
    assert "unknown act 'jump'" in say({**page, "acts": [{"t": 0, "act": "jump"}]}) and "unknown thing 'sword'" in say({**page, "things": [{"thing": "sword", "t": 0}]})
    assert "3 can stand together" in say({**page, "things": [{"thing": "cup", "t": 0}] * 4}) and "two scenes" in say({**page, "things": [{"thing": "cup", "t": 0}, {"who": "man", "t": 0}]})
    assert "does not begin after" in say(page, page) and "unknown hair" in say({**page, "hero": {"figure": "man", "hair": "green"}}) and "unknown cut" in say({**page, "cut": "fade"})
    assert "in the order" in say(words=[{"text": "ب", "t": 2, "group": 1}, {"text": "ا", "t": 1, "group": 0}]) and "no 'main'" in " ".join(S.problems({**film(), "colors": {"accent": "#ffffff", "ink": "#000000", "paper": "#ffffff"}}))


def test_everything_can_be_drawn():
    for name in PLACES:
        q = [{"t": 0., "place": name, "hero": "girl"}]
        assert S.frame(film(q), 1., SIZE, .1).std() > 12, name
    s = skia.Surface(300, 300)
    for name, (paint, face, label, words) in THINGS.items():
        c = s.getCanvas()
        c.clear(skia.ColorTRANSPARENT)
        c.save(); c.translate(150, 150); c.scale(.7, .7)
        paint(Pen(c), C["main"], C["accent"])
        c.restore()
        a = s.toarray()[..., 3]
        assert .03 < (a > 100).mean() < .8 and label and (words or name == "person"), name


def test_the_mouth_follows_the_letters_and_the_blink_is_short():
    L = film(say=[["ما", 1., 1.4]], loud=[1.] * 200)
    assert S.mouth(L, .5)[0] == 0 and S.mouth(L, 1.03)[0] < .1 < .8 < S.mouth(L, 1.33)[0]
    assert S.mouth({**L, "loud": [0.] * 200}, 1.33)[0] < .5
    shut = [S.blink(t / 30) for t in range(300)]
    assert 6 < sum(shut) < 24


@pytest.mark.parametrize("size", SHAPES)
def test_words_never_touch_the_one_who_speaks(size):
    for who in [*W.FIGURES, "tooth", "bulb", "phone", "palm"]:
        for shot in S.SHOTS:
            for things in ([], [{"thing": "clock", "t": .4}, {"thing": "cup", "t": .5}, {"thing": "key", "t": .6}]):
                L = film([{"t": 0., "place": "room", "hero": who, "shot": shot, "things": things}], [{"text": w, "t": .1 * i, "group": 0, "row": i // 2, "size": 1.2} for i, w in enumerate("عندنا اليوم أحسن فكرة للمشاريع الصغيرة".split())])
                for t in (1., 5.8):
                    h = S.hero_box(L, t, size)
                    for q in L["words"]:
                        b = S.on_screen(L, q, size)[0]
                        assert 0 <= b[0] and b[2] <= size[0] and b[1] > 0, (who, shot, q)
                        assert b[3] < h[1] + 2 or b[0] > h[2] or b[2] < h[0], (who, shot, q["text"], b, h)


def test_the_height_that_is_told_is_the_height_that_is_drawn():
    for who in (*W.FIGURES, "tooth", "burger", "bulb", "cup", "car"):
        F, s = W.Figure(who, C["main"], C["accent"]), skia.Surface(500, 560)
        c = s.getCanvas()
        c.translate(250, 540); c.scale(.5, .5)
        F.draw(Pen(c), {**W.pose([{"t": 0, "act": "idle"}], 0, 0, False), "_t": 0}, 0., .5, 0.)
        y = np.where((s.toarray()[..., 3] > 150).sum(1) > 6)[0].min()
        assert abs((540 - y) * 2 - F.top()) < 34, (who, (540 - y) * 2, F.top())


def test_the_brush_turns_the_page_only_to_another_place():
    page = {"place": "room", "hero": "cup"}
    L = film([{**page, "t": 0.}, {**page, "t": 2., "shot": "close"}, {**page, "t": 4., "place": "day"}])
    assert [S.swept(L, i) for i in (1, 2)] == [False, True]
    pink = lambda t: float((np.abs(S.frame(L, t, SIZE, .1, words=False).astype(int) - np.array([0xee, 0x5a, 0x78])).max(2) < 40).mean())
    assert pink(3.95) > pink(3.4) + .12 and pink(1.95) < .1
    assert S.leaves(film(L["scenes"], [{"text": "ا", "t": 1., "group": 0}]), 0) == pytest.approx(4 - S.SWEEP[0] / 2)


def test_a_yellow_accent_is_not_written_in():
    assert S.key_colour(C) != C["main"] and S.lum(S.key_colour({**C, "main": "#c4452a", "accent": "#f0d63a"})) < .2


# --- the automatic editor ----------------------------------------------------------------------

def test_rows_of_a_group():
    g = lambda s, k=None: [q["row"] for q in D.layout([{"w": w, "s": i, "key": i == k} for i, w in enumerate(s.split())])]
    assert g("كلمة") == [0] and g("هاي فكرة") == [0, 0] and g("صارلي شهر أفكر", 2) == [0, 0, 1] and len(set(g("نحضر القهوة الساخنة لكل الضيوف"))) == 2


def test_who_tells_it():
    assert D.who_speaks(spoken("أني كوب وأحب الشاي")) == "cup" and D.who_speaks(spoken("أهلا بيكم بالمطعم")) == "seller" and D.who_speaks(spoken("شي ما")) == "man"


def test_a_question_is_found():
    assert [w["w"] for w in D.asked_first(spoken("ليش تبرد القهوة؟ | لأن الكوب مفتوح"))][-1] == "القهوة؟"
    assert len(D.asked_first(spoken("شلون نحفظ الورد | نقص الساق"))) == 3 and D.asked_first(spoken("هذا كوب. شنو بيه؟")) is None


def _voice(tmp_path, words, seconds, brief=()):
    t = np.arange(int(44100 * seconds)) / 44100
    sf.write(tmp_path / "v.wav", .02 * np.sin(2 * np.pi * 220 * t), 44100)
    assert cli.main(["new", str(tmp_path / "p"), "--voice", str(tmp_path / "v.wav"), "--style", "tale"]) == 0
    p = Project(tmp_path / "p")
    p.data["brief"].update(brief)
    p.save()
    pipeline.analyze(p)
    f = p.path("analysis", "s1.json")
    a = jsonio.load(f)
    a["speech"]["words"], a["speech"]["corrected"] = words, True
    jsonio.save(f, a)
    return p


EXPLAIN = "ليش تبرد القهوة؟ | تخيل كوب ساخن بالمطبخ | أول شي غطي الكوب بصحن | وبعدها خلي ساعة يمك | الغطا يحفظ الحرارة"


def test_a_film_that_explains(tmp_path):
    p = _voice(tmp_path, spoken(EXPLAIN), 13, {"tale": {"sound": "voice", "steps": True, "answer": "الغطا|*يحفظ الحرارة*"}, "cta": {"headline": "جرّبها اليوم", "handle": "@demo"}, "badge": "x"})
    tl, notes = pipeline.edit(p)
    L, text = tl["layers"][-1], " ".join(notes)
    first = [w for w in L["words"] if w["group"] == 0]
    assert L["type"] == "tale" and [w["text"] for w in first] == ["ليش", "تبرد", "القهوة؟"] and first[-1]["t"] < .2 and L["scenes"][0]["things"][0]["thing"] == "question"
    assert [w["text"] for w in L["words"]][-6:] == ["الغطا", "يحفظ", "الحرارة", "جرّبها", "اليوم", "@demo"] and L["words"][-1]["under"]
    assert all(w["end"] > w["t"] for w in L["words"]) and L["scenes"][0]["hero"] == "seller"
    n = [v["n"] for q in L["scenes"] for v in q["things"] if v.get("n")]
    assert n == list(range(1, len(n) + 1)) and n
    assert "The answer stands" in text and "opens with the question" in text and "'badge' of the brief is not shown" in text
    assert {e["name"] for e in tl["audio"]["sfx"]} <= set(synth.SFX) and "whoosh" in {e["name"] for e in tl["audio"]["sfx"]}


def test_the_pages_of_the_brief(tmp_path):
    p = _voice(tmp_path, spoken("أني كوب | وعندي صديق بالمحل | للرجال والنساء"), 6, {"tale": {"sound": "voice", "lines": ["أني|*كوب*", "وعندي صديق"], "scenes": [
        {"place": "room", "acts": [{"act": "wave", "at": 0}]}, {"place": "shop", "say": "وعندي", "things": [{"who": "man", "say": "صديق"}]}, {"say": "للرجال", "hero": None, "place": "day"}]}})
    L = pipeline.edit(p)[0]["layers"][-1]
    assert [q["place"] for q in L["scenes"]] == ["room", "shop", "day"] and L["scenes"][0]["hero"] == "cup" and L["scenes"][1]["things"][0]["who"] == "man"
    assert [v["who"] for v in L["scenes"][2]["things"]] == ["man", "woman"] and [w["text"] for w in L["words"]] == ["أني", "كوب", "وعندي", "صديق"]
    p.data["brief"]["tale"]["scenes"][1]["say"] = "قطار"
    with pytest.raises(StudioError, match="is not said"):
        pipeline.edit(p)


def test_mistakes_of_the_brief_and_the_quran(tmp_path):
    p = _voice(tmp_path, spoken("كل كلمة تقال بصدق تبني مدينة"), 5)
    for brief, said in (({"colors": "red"}, "is not a colour"), ({"tale": {"sound": "loud"}}, "must be"), ({"tale": {"hero": "robot"}}, "unknown figure"), ({"tale": {"lines": [" "]}}, "has no text"), ({"pictures": [{"asset": "pic"}]}, "no picture 'pic'")):
        q = Project(p.root)
        q.data["brief"].update(brief)
        with pytest.raises(StudioError, match=said):
            pipeline.edit(q)
    f = p.path("analysis", "s1.json")
    a = jsonio.load(f)
    a["speech"]["words"] = spoken("قل هو الله أحد الله الصمد لم يلد ولم يولد ولم يكن له كفوا أحد", step=.35)
    jsonio.save(f, a)
    with pytest.raises(StudioError, match="recitation of the Quran"):
        pipeline.edit(p)


def test_a_picture_that_stands_still_is_found(tmp_path):
    def clip(name, motion):
        f = tmp_path / name
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=320x568:r=30:d=9", "-vf", motion, "-pix_fmt", "yuv420p", str(f)], check=True)
        return checks.still(f)
    assert clip("moves.mp4", "null") == []
    a, b = clip("stops.mp4", "select='if(between(n,60,210),eq(n,60),1)',fps=30")[0]  # five seconds of the same picture
    assert 1.5 <= a <= 2.5 and 6 <= b <= 7.5
    assert clip("short.mp4", "select='if(between(n,60,140),eq(n,60),1)',fps=30") == []


@pytest.mark.slow
def test_the_film_renders_and_passes_the_checks(tmp_path):
    p = _voice(tmp_path, spoken(EXPLAIN), 13, {"tale": {"sound": "voice", "answer": "الغطا|*يحفظ الحرارة*"}, "cta": {"headline": "جرّبها اليوم", "handle": "@demo"}})
    p.data["settings"] = {"render": {"workers": 2, "preview_height": 640}}
    p.save()
    pipeline.edit(p)
    _, report = pipeline.preview(p)
    assert report["ok"], [i for i in report["items"] if i["level"] == "fail"]
    assert not {i["check"] for i in report["items"] if i["level"] == "warn"} & {"overlap", "text in frame", "still picture", "contrast"}, report["items"]
