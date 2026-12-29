"""Style 23, the journey of the thread: words as things along one flight, and the Quran from the mushaf only."""
import unicodedata

import cv2
import numpy as np
import pytest
import soundfile as sf

from mfs_audio import synth
from mfs_core import cli, pipeline
from mfs_core import journey_director as D
from mfs_core import quran as Q
from mfs_core.director import styles
from mfs_core.errors import StudioError
from mfs_motion import journey as S
from mfs_motion import journey_acts as X
from mfs_motion import journey_places as P
from mfs_motion import scenes
from mfs_project.project import Project

ST, SIZE, U = styles()["journey"], (1080, 1920), 0.12
C = {k: ST["palette"][k] for k in S.COLOURS}


def film(groups=(("نور", "الليل"),), places=("alley",), each=2.4, **kw):
    words = [{"text": w, "t": round(.4 + g * each + .4 * i, 2), "group": g, "row": i, "stuff": "gold"} for g, q in enumerate(groups) for i, w in enumerate(q)]
    return {"id": "film", "type": "journey", "kind": "film", "start": 0.0, "end": len(groups) * each + 1, "font": ST["fonts"]["display"], "small": ST["fonts"]["body"], "colors": C, "words": words,
            "places": [{"place": n, "start": 0 if i == 0 else round(.4 + i * each, 2)} for i, n in enumerate(places)], **kw}


def spoken(text, t=.3, step=.5):
    """Words half a second apart; | is a pause."""
    out = []
    for w in text.split():
        if w == "|":
            t += 1.4
        else:
            out.append({"w": w, "s": round(t, 2), "e": round(t + step * .8, 2)})
            t += step
    return out


# --- the layer ---------------------------------------------------------------------------------

def test_registered_and_valid():
    assert scenes.of({"type": "journey"}) is S and S.problems(film()) == [] and S.assets(film()) == []


def test_problems_in_words():
    say = lambda L: " ".join(S.problems(L))
    L = film()
    assert "no 'thread'" in say({**L, "colors": {"main": "#ffffff", "second": "#ffffff", "ink": "#ffffff"}}) and "unknown place 'moon'" in say(film(places=["moon"]))
    assert "needs places" in say({**L, "places": []}) and "not in order" in say({**L, "places": [{"place": "sea", "start": 2}]}) and "needs words" in say({**L, "words": []})
    assert "unknown stuff" in say({**L, "words": [{"text": "x", "t": 1, "stuff": "jelly"}]}) and "no t" in say({**L, "words": [{"text": "x"}]}) and "more than 12" in say(film([["x"] * 13]))


@pytest.mark.parametrize("name", list(P.PLACES))
def test_every_place_draws(name):
    a = S.frame(film(places=[name]), 1.6, SIZE, U)
    b = S.frame(film(places=[name]), 1.6, SIZE, U, words=False)
    assert a.shape == (230, 130, 3) and 12 < a.mean() < 235 and a.std() > 12
    assert np.abs(a.astype(int) - b).mean() > 1.5  # the words are there


@pytest.mark.parametrize("stuff", list(S.STUFF))
def test_every_material_draws(stuff):
    L = film([["ورد"]])
    L["words"][0]["stuff"] = stuff
    a, b = S.frame(L, 1.5, SIZE, U), S.frame(L, 1.5, SIZE, U, words=False)
    assert np.abs(a.astype(int) - b).mean() > 1


def test_the_same_second_is_the_same_picture():
    L = film()
    a = S.frame(L, 1.2, SIZE, U).copy()
    S.frame(L, .3, SIZE, U)
    assert np.array_equal(a, S.frame(L, 1.2, SIZE, U))


def test_words_stand_until_they_are_read():
    """Every word is in the picture when it has been said, and still when the last of its group has."""
    L = film([["وين", "المسافر"], ["يرجع", "عالي"], ["لأن", "الغيمة"]], each=1.7)
    W = S.way(L, SIZE)
    for s in W.stops:
        assert s["leave"] >= s["b"] + .2
        for k in range(len(s["ids"])):
            M, shown, gone = W.matrix(s, k, s["b"] + .24)
            assert shown > .95 and gone == 0
    for q in L["words"]:
        x0, y0, x1, y1 = S.on_screen(L, q, SIZE)[0]
        assert x0 > -10 and x1 < 1090 and y0 > 60 and y1 < 1500, q["text"]


def test_the_thread_never_runs_in_front_of_words():
    W = S.way(film([["وين", "المسافر"], ["يرجع", "عالي"], ["لأن", "الغيمة"], ["دجلة"]], each=1.7), SIZE)
    for s in W.stops:
        z = W.points[:, 2] - s["c"][2]
        near = W.points[(z > .95) & (z < s["dist"] * 1.2)]
        assert (near[:, 1] < s["c"][1] - s["hh"] - .25).all()


@pytest.mark.parametrize("text,font", [("يسألك؟", "lemonada:700"), ("القيّوم", Q.FONT), ("أَحَدُۢ", Q.FONT), ("ٱلرَّحۡمَٰنِ", Q.FONT)])
def test_no_mark_of_a_letter_is_lost(text, font):
    a = S.ink(text, font)[0] > 127
    f = S.solid(text, font)[2][..., 0]
    f = cv2.resize(f, a.shape[::-1], interpolation=cv2.INTER_AREA)
    n, lab, stat, _ = cv2.connectedComponentsWithStats(a.astype(np.uint8))
    assert (a & (f < .3)).sum() < .01 * a.sum()
    for i in range(1, n):
        assert f[lab == i].mean() > .8, "a dot or a sign is missing"


# --- the director ------------------------------------------------------------------------------

def test_groups_follow_the_sense():
    got = [" ".join(w["w"] for w in g) for g in D.gather(spoken("وين المسافر يرجع باجر؟ مو لأن دربك طويل، لأن ما عرف الطريق. | رجعنا"))]
    assert got == ["وين المسافر يرجع باجر؟", "مو لأن دربك طويل،", "لأن ما عرف الطريق.", "رجعنا"]


def test_places_come_from_the_words():
    g = D.gather(spoken("مشينا على دجلة وقت المغيب | | | الورد يعطر الحديقة كلها | | | نجوم الليل تضوي", step=.6))
    q = D.choose_places(g, 30)
    assert [x["place"] for x in q][:2] == ["river", "garden"] and q[0]["start"] == 0 and all(b["start"] - a["start"] >= D.LEAST for a, b in zip(q, q[1:]))


def test_rows():
    assert D.rows(["نور"]) == [0] and D.rows(["من", "بغداد", "للقلب"]) == [0, 0, 1] and max(D.rows(["ذكريات", "المدينة", "القديمة", "وسوالفها", "الحلوة"])) == 2


# --- the Quran ---------------------------------------------------------------------------------

IKHLAS = "قل هو الله أحد الله الصمد لم يلد ولم يولد ولم يكن له كفوا أحد"


def test_the_book_is_whole():
    b = Q.book()
    assert len(b["words"]) == 77432 and len(b["ayah_starts"]) == 6236 and len(b["surahs"]) == 114 and sum(s["ayah_count"] for s in b["surahs"]) == 6236
    nfc = lambda s: unicodedata.normalize("NFC", s)
    assert nfc(" ".join(Q.word(i) for i in range(*Q.span("112")))) == nfc("قُلۡ هُوَ ٱللَّهُ أَحَدٌ ٱللَّهُ ٱلصَّمَدُ لَمۡ يَلِدۡ وَلَمۡ يُولَدۡ وَلَمۡ يَكُن لَّهُۥ كُفُوًا أَحَدُۢ")
    from mfs_type import fonts
    face = fonts.stack(Q.FONT)[0]
    assert {c for i in range(len(b["words"])) for c in Q.word(i) if not face.has(c)} == set()


def test_verses_are_found_and_written_from_the_mushaf():
    said, sure = Q.verses(spoken("أعوذ بالله من الشيطان الرجيم بسم الله الرحمن الرحيم " + IKHLAS))
    assert sure > .95 and [w["text"] for w in said[4:]] == [Q.word(i) for i in range(*Q.span("112"))] and sum(w["lead"] for w in said) == 4
    assert [w["last"] for w in said if w["last"]] == [1, 2, 3, 4] and said[4]["s"] == pytest.approx(.3 + 9 * .5)
    # heard badly: two words wrong, one missing. The text shown is the mushaf's all the same
    said, _ = Q.verses(spoken("قل هو الله احد الله السمد لم يلد ولم يولد ولم يكن كفون أحد"))
    assert [w["text"] for w in said] == [Q.word(i) for i in range(*Q.span("112"))] and all(a["s"] < b["s"] for a, b in zip(said, said[1:]))


def test_other_speech_is_no_verse():
    assert Q.verses(spoken("اريد اسوي اعلان لمطعم ببغداد وبيه اكل طيب وسعر زين للكل")) is None
    assert Q.verses(spoken("والله العظيم هذا الفيديو كلش حلو وشكرا الكم على المتابعة")) is None


def test_named_verses():
    said, _ = Q.verses(spoken("الله الصمد لم يلد ولم يولد"), "112:2-3")
    assert [w["last"] for w in said] == [None, 2, None, None, None, 3]
    for bad in ("115", "112:9", "fatiha"):
        with pytest.raises(StudioError):
            Q.span(bad)
    with pytest.raises(StudioError, match="Nothing of"):
        Q.verses(spoken("hello good morning everyone"), "112")


def test_every_verse_stands_whole():
    """Nothing of a verse is left out or changes its order, whatever the pieces it is shown in."""
    for ref in ("1", "2:255", "55:1-13", "2:282", "108"):
        words = [{"w": Q.plain(i), "s": k * .7, "e": k * .7 + .6} for k, i in enumerate(range(*Q.span(ref)))]
        groups, _, _, _ = D.quran_words(Q.verses(words, ref)[0], True)
        flat = [w["w"] for g in groups for w in g if w["w"][0] != "\u06dd"]
        assert flat == [Q.word(i) for i in range(*Q.span(ref))] and all(len(g) <= 7 for g in groups)
        assert [w["w"] for g in groups for w in g if w["w"][0] == "\u06dd"][-1] == "\u06dd" + Q.number(Q.place(Q.span(ref)[1] - 1)[1])


# --- whole projects ----------------------------------------------------------------------------

def recording(tmp_path, words, brief, tail=1.5):
    """A project from a tone that stands for a voice, and what would have been heard in it."""
    n = int(synth.SR * (words[-1]["e"] + tail))
    t = np.arange(n) / synth.SR
    x = sum((np.where((t > w["s"]) & (t < w["e"]), .2 * np.sin(2 * np.pi * 190 * t), 0.) for w in words), np.zeros(n))
    sf.write(tmp_path / "v.wav", x, synth.SR)
    assert cli.main(["new", str(tmp_path / "p"), "--voice", str(tmp_path / "v.wav")]) == 0
    p = Project(tmp_path / "p")
    p.data["brief"] = {"style": "journey", "language": "ar", **brief}
    d = n / synth.SR
    a = {"id": "s1", "info": {"duration": d, "frames": int(d * 30), "width": 1080, "height": 1920, "fps": 30}, "speech": {"words": words, "corrected": True}, "faces": [], "scan": []}
    return p, a


def direct(p, a, **brief):
    p.data["brief"] = {**p.data["brief"], **brief}
    notes = ["Synthesised cinematic music bed"]
    return D.direct(p, [a], ST, "journey", SIZE, {"mood": "cinematic", "gain_db": -15}, notes, lambda m: None)


def test_a_recitation_is_calm_and_has_no_music(tmp_path):
    p, a = recording(tmp_path, spoken("بسم الله الرحمن الرحيم | " + IKHLAS, step=.8), {})
    tl, notes = direct(p, a)
    L = tl["layers"][-1]
    assert not {"hook", "signs"} & set(L) and not any("act" in q for q in L["words"])
    assert L["calm"] and "hits" not in L and tl["audio"]["sfx"] == [] and tl["audio"]["music"]["asset"] == "voice" and tl["audio"]["music"]["gain_db"] == 0 and tl["audio"]["voice"] == {"enabled": False}
    assert {q["place"] for q in L["places"]} <= set(P.CALM) and S.problems(L) == []
    holy = [q["text"] for q in L["words"] if q.get("font") == Q.FONT and q["text"][0] != "\u06dd"]
    assert holy == [Q.word(i) for i in [*range(4), *range(*Q.span("112"))]]
    assert any("MUST READ EVERY VERSE" in n for n in notes) and not any("Synthesised" in n for n in notes) and any("الإخلَاص" in n for n in notes)
    with pytest.raises(StudioError, match="only nature and arches"):
        direct(p, a, journey={"places": ["street"]})
    tl, _ = direct(p, a, journey={"verses": "no"})  # said to be none
    assert "calm" not in tl["layers"][-1]


def test_a_word_of_the_quran_is_never_seen_in_part(tmp_path):
    p, a = recording(tmp_path, spoken(IKHLAS, step=.8), {})
    L = direct(p, a)[0]["layers"][-1]
    W = S.way(L, SIZE)
    for s in W.stops:
        for k in range(len(s["ids"])):
            for T in np.arange(s["a"] - .3, s["b"] + 3, .1):
                if m := W.matrix(s, k, T):
                    assert m[2] == 0 and 0 <= m[1] <= 1  # it fades as a whole: nothing is wiped, torn or flies apart
    st = S.Film(L, 64, 112, SIZE)
    assert all(q["shown"] == 1 and q["gone"] == 0 for T in (1., 3., 6.) for q in st.state(T)["words"])
    st.close()


def test_lines_places_and_mistakes_of_the_brief(tmp_path):
    p, a = recording(tmp_path, spoken("من بغداد للقلب | يا ليل دجلة"), {})
    tl, notes = direct(p, a, journey={"places": ["alley", {"place": "river", "say": "يا"}], "lines": ["من بغداد|للقلب", {"text": "دجلة", "say": "دجلة", "stuff": "ice"}]}, colors="#112233", cta={"handle": "@mfs"})
    L = tl["layers"][-1]
    assert [q["text"] for q in L["words"]] == ["من", "بغداد", "للقلب", "دجلة", "@mfs"] and L["words"][3]["stuff"] == "ice" and [q["place"] for q in L["places"]] == ["alley", "river"]
    assert L["colors"]["thread"] == "#112233" and tl["audio"]["music"]["mood"] == "cinematic" and L["words"][0]["t"] == .3
    for way, said in (({"places": ["moon"]}, "Unknown place 'moon'"), ({"sound": "loud"}, "journey.sound must be")):
        with pytest.raises(StudioError, match=said):
            direct(p, a, journey=way)
    with pytest.raises(StudioError, match="not a colour"):
        direct(p, a, journey={}, colors="red")


# --- words that play out their meaning, what the thread draws, the hook and the mark ------------------------------------

def logo(ground=(40, 60, 200), parts=((255, 255, 255), (20, 20, 40))):
    px = np.zeros((300, 300, 4), np.uint8)
    px[:] = (*ground, 255) if ground else 0
    cv2.circle(px, (150, 110), 60, (*parts[0], 255), -1)
    cv2.rectangle(px, (60, 200), (240, 250), (*parts[1], 255), -1)
    return px


@pytest.mark.parametrize("act", X.ACTS)
def test_an_act_ends_where_the_word_can_be_read(act):
    box = (-.8, -.2, .8, .7)
    assert X.move(act, -.5, box, True) is None  # not there before its time
    for t in (.26, .6, 1.4):
        M, warp, sweep = X.move(act, t, box, True)
        p = np.array([M @ [x, y, 0, 1] for x in (-.8, .8) for y in (-.2, .7)])[:, :3]
        q = np.array([[x, y, 0] for x in (-.8, .8) for y in (-.2, .7)])
        assert np.abs(p - q).max() < (.3 if act not in ("spin", "fly") or t > .5 else 3), (act, t)
        assert abs(warp[0]) < .15 and abs(warp[2]) < .3
    L = film((("ليل", "نور"),), act=None)
    L["words"][1]["act"] = act
    assert S.problems(L) == []
    a = S.frame(L, L["words"][1]["t"] + .4, SIZE, U).astype(int)
    b = S.frame({**L, "words": [L["words"][0], {k: v for k, v in L["words"][1].items() if k != "act"}]}, L["words"][1]["t"] + .4, SIZE, U).astype(int)
    assert np.abs(a - b).max() > 40


def test_every_sign_can_be_drawn():
    for name in X.SIGNS:
        s, hw, hh = X.sign(name)
        V, I, long, pens = X.tube(s, .05)
        assert .15 < hw < .9 and .1 < hh < .7 and long > 1 and np.isfinite(V).all() and I.max() < len(V), name
        assert np.allclose(X.pen(pens, 0)[:2], s[0][0]) and np.allclose(X.pen(pens, long + 1)[:2], s[-1][-1])
    for d in (S and D.DRAWN, D.ACTS):
        assert set(d) <= set(X.SIGNS if d is D.DRAWN else X.ACTS)


def test_a_sign_stands_above_the_words_and_is_drawn_bit_by_bit():
    L = film((("ليل", "نور"),))
    M = {**L, "signs": [{"group": 0, "form": "heart", "t": .4, "d": 1.}]}
    st = S.way(M, SIZE).stops[0]
    top = max(y + S.ink(q["text"], L["font"])[3][3] * z for q, (_, y, z) in zip(L["words"], st["at"]))
    assert st["sign"]["y"] - st["sign"]["k"] * X.sign("heart")[2] > top
    F = S.Film(M, 64, 112, SIZE)
    upto = [F.state(T)["lines"][1][2] for T in (.6, .9, 1.6)]
    assert upto[0] < upto[1] < upto[2]
    F.close()


def test_the_mark_keeps_its_own_colours():
    m = X.read_mark(logo())
    assert m["tile"] == (40, 60, 200) and m["ratio"] == 1 and {c for _, c in m["parts"]} == {(255, 255, 255), (20, 20, 40)}
    m = X.read_mark(logo(None))
    assert m["tile"] is None and len(m["parts"]) == 2 and m["ratio"] < 1.3
    assert X.read_mark(np.random.default_rng(1).integers(0, 255, (200, 200, 3), np.uint8)) is None  # a photograph is no sign
    L = {**film((("Mfs",),), ("city",), each=4.), "signs": [{"group": 0, "form": "mark", "asset": "logo", "ratio": 1., "tall": 2.4, "t": .4, "d": .8}]}
    assert S.problems(L) == [] and S.assets(L) == ["logo"]
    px = S.frame(L, 3.6, SIZE, .3, image=lambda name: logo()).astype(int)
    blue = (px[..., 2] > 150) & (px[..., 2] > px[..., 0] + 60)
    white = px.min(2) > 215
    assert blue.mean() > .04 and white.mean() > .005


def test_the_hook_opens_close_by():
    L = film((("ليش", "الزبون", "نور"), ("بعد",)))
    L["words"] = [{**q, "row": 0} for q in L["words"]]
    H = {**L, "hook": True, "words": [{**L["words"][0], "act": "burst", "from": 0.}, *L["words"][1:]]}
    a, b = S.way(L, SIZE), S.way(H, SIZE)
    far = lambda W, T: np.linalg.norm(W.eye(T)[0] - W.stops[0]["c"])
    assert far(b, 0) < .8 * min(far(a, 0), far(b, .9)) and abs(far(b, 1.4) - far(a, 1.4)) < 1.
    assert b.matrix(b.stops[0], 0, 0.) is not None and a.matrix(a.stops[0], 0, 0.) is None  # the word is there with the first picture
    assert S.frame(H, 0, SIZE, U).mean() > 20


def test_mistakes_in_acts_and_signs():
    say = lambda L: " ".join(S.problems(L))
    L = film()
    assert "unknown act 'dance'" in say({**L, "words": [{**L["words"][0], "act": "dance"}]}) and "unknown form 'cat'" in say({**L, "signs": [{"group": 0, "form": "cat"}]})
    assert "has no t, d, asset" in say({**L, "signs": [{"group": 0, "form": "mark"}]}) and "group that has words" in say({**L, "signs": [{"group": 9, "form": "star", "t": 1, "d": 1}]})
    for kw in ({"hook": True}, {"signs": [{"group": 0, "form": "star", "t": 1, "d": 1}]}, {"words": [{**L["words"][0], "act": "beat"}]}):
        assert "calm film" in say({**L, "calm": True, **kw})


def test_what_is_said_brings_acts_and_signs(tmp_path):
    p, a = recording(tmp_path, spoken("هذا سعر غالي | صورة حلوة هنا | قلبي وياك دائما"), {})
    cv2.imwrite(str(tmp_path / "logo.png"), cv2.cvtColor(logo(), cv2.COLOR_RGBA2BGRA))
    tl, notes = direct(p, a, cta={"headline": "Mfs"})
    L = tl["layers"][-1]
    act = {q["text"]: q.get("act") for q in L["words"]}
    assert L["hook"] and act["هذا"] == "burst" and act["غالي"] == "heavy" and act["صورة"] == "snap" and act["قلبي"] == "beat" and L["words"][0]["from"] == 0
    assert [q["form"] for q in L["signs"]] == ["camera", "heart"] and {"boom", "impact", "click", "draw_line"} <= {q["name"] for q in tl["audio"]["sfx"]} and any("The thread draws" in n for n in notes)
    assert S.problems(L) == []
    L = direct(p, a, journey={"lively": False, "hook": False})[0]["layers"][-1]
    assert not L["hook"] and "signs" not in L and not any("act" in q for q in L["words"])
    L = direct(p, a, journey={"lines": [{"text": "سعر غالي", "act": "shake", "on": "سعر", "sign": "coin"}, {"text": "صورة", "act": "no", "sign": "no"}], "hook": False})[0]["layers"][-1]
    assert [q.get("act") for q in L["words"]][:3] == ["shake", None, None] and [q["form"] for q in L["signs"]] == ["coin"]
    with pytest.raises(StudioError, match="Unknown act 'dance'"):
        direct(p, a, journey={"lines": [{"text": "سعر", "act": "dance"}]})
    p.add_asset("logo", tmp_path / "logo.png")
    tl, _ = direct(p, a, cta={"headline": "Mfs"}, journey={})
    q = tl["layers"][-1]["signs"][-1]
    assert q["form"] == "mark" and q["asset"] == "logo" and q["t"] < tl["layers"][-1]["words"][-1]["t"]


@pytest.mark.slow
def test_a_song_becomes_one_flight(tmp_path):
    sf.write(tmp_path / "song.wav", synth.music("cinematic", 7)[0], synth.SR)
    assert cli.main(["new", str(tmp_path / "p"), "--voice", str(tmp_path / "song.wav")]) == 0
    p = Project(tmp_path / "p")
    p.data["brief"] = {"style": "journey", "journey": {"places": ["river", {"place": "clouds", "at": 3.4}], "lines": [{"text": "ليل|هادئ", "at": [.6, 1.1]}, {"text": "فوك الغيم", "at": [3.4, 3.8]}], "sound": "whole"}}
    p.data["settings"] = {"render": {"workers": 2, "preview_height": 480}}
    p.save()
    pipeline.analyze(p)
    tl, notes = pipeline.edit(p)
    assert tl["audio"]["voice"] == {"enabled": False} and tl["layers"][-1].get("hits") and any("permission" in n for n in notes)
    out, report = pipeline.preview(p)
    assert report["ok"], [i for i in report["items"] if i["level"] == "fail"]
