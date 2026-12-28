"""What is said, put in order: repetitions found, the hook chosen, the plan read back, the cuts between words."""
import media as M
import numpy as np
import pytest
import soundfile as sf
from mfs_core import director, jsonio, speech_cut
from mfs_core.errors import StudioError
from mfs_project.project import Project


def talk(*parts, each=0.3, src="s1"):
    """Words with times: 'text' or a silence in seconds."""
    out, t = [], 0.5
    for p in parts:
        if isinstance(p, (int, float)):
            t += p
            continue
        for w in p.split():
            out.append({"w": w, "s": round(t, 3), "e": round(t + each, 3), "src": src})
            t += each + 0.02
    return out


def dropped(ws, what="drop"):
    return " ".join(ws[k]["w"] for k, v in sorted(speech_cut.repeats(ws).items()) if v[0] == what)


def test_a_sentence_begun_twice_keeps_the_last_take():
    ws = talk("اليوم راح نحكي عن", 1.0, "اليوم راح نحكي عن اختيار اللابتوب")
    assert dropped(ws) == "اليوم راح نحكي عن" and sorted(speech_cut.repeats(ws)) == [0, 1, 2, 3]


def test_said_three_times_is_left_once():
    ws = talk("هذا أحسن سعر", 0.6, "هذا احسن سعر", 0.6, "هذا أحسن سعر بالسوق")
    assert sorted(speech_cut.repeats(ws)) == list(range(6))


def test_stutter_filler_and_a_broken_word_go():
    ws = talk("احنا احنا اممم عدنا عرو عروض قوية")
    assert dropped(ws) == "احنا اممم" and dropped(ws, "ask") == "عرو"
    assert dropped(talk("احنا عدنا عرو", 0.5, "احنا عدنا عروض قوية")) == "احنا عدنا عرو"


def test_repeated_on_purpose_stays():
    assert not speech_cut.repeats(talk("السعر كلش كلش حلو و16 16 جيجا"))
    assert not speech_cut.repeats(talk("شنو يشربون شنو ياكلون شلون يحتفلون"))


def test_a_similar_sentence_is_a_question_not_a_cut():
    ws = talk("عندنا أفضل أسعار اللابتوبات ببغداد", 0.8, "عندنا أفضل أسعار الأجهزة ببغداد كلها")
    assert not dropped(ws) and dropped(ws, "ask")


def test_nothing_is_dropped_from_a_clean_speech():
    assert not speech_cut.repeats(talk(M.AR, 0.5, M.EN))


def test_sentences_follow_stops_and_silences():
    ws = talk("السر الأول هو المحتوى.", "السر الثاني هو التصوير", 0.8, "وهذا كل شي")
    assert [ws[a]["w"] + "/" + ws[b - 1]["w"] for a, b in speech_cut.sentences(ws)] == ["السر/المحتوى.", "السر/التصوير", "وهذا/شي"]


def test_the_hook_is_what_makes_one_stop():
    s = lambda t: speech_cut.hook_score(talk(t))[0]
    assert s("هل تعرف شنو أكبر غلط قبل ما تشتري لابتوب؟") > s("أكبر غلط إنك تشوف السعر بس") > s("هذا الجهاز لونه رمادي وخفيف") > s("السلام عليكم شباب اليوم وياكم أخوكم")


@pytest.fixture
def project(tmp_path):
    """A project whose speech is known: tones where words are, silence between them."""
    ws = talk("السلام عليكم شباب", 1.0, "اليوم راح نحكي عن", 1.0, "اليوم راح نحكي عن اللابتوب المناسب.", 1.2,
              "بس هل تعرف شنو أكبر غلط قبل ما تشتري؟", 1.0, "تواصلوا ويانا وننصحكم.")
    clip = tmp_path / "clip.mp4"
    M.synthetic_clip(clip, 64, 36, frames=20 * 30)
    p = Project.create(tmp_path / "p", "tidy")
    p.add_source(clip)
    x = np.zeros(20 * 16000, np.float32)
    for w in ws:
        a, b = int(w["s"] * 16000), int(w["e"] * 16000)
        x[a:b] = 0.3 * np.sin(np.arange(b - a) * 0.2) * np.hanning(b - a) ** 0.3
    p.path("work").mkdir(exist_ok=True)
    sf.write(p.path("work", "s1.wav"), x, 16000)
    plain = [{k: v for k, v in w.items() if k != "src"} for w in ws]
    jsonio.save(p.path("analysis", "s1.json"), {"id": "s1", "info": {"duration": 20.0, "frames": 600, "width": 320, "height": 180, "fps": 30}, "scan": {"cuts": []}, "faces": [],
                                                "speech": {"language": "ar", "vad": [[ws[0]["s"], ws[-1]["e"]]], "words": plain}})
    return p


def film(p):
    a = jsonio.load(p.path("analysis", "s1.json"))
    segs = director.cut([a], director.styles()["viral"], p.data["brief"], (1080, 1920), 30, None)
    return segs, director.words_on_timeline(segs, [a], 30)


def test_the_plan_opens_with_the_hook_and_loses_the_first_take(project):
    plan = speech_cut.propose(project)
    rows = [r for r in plan.splitlines() if not r.startswith("#")]
    assert rows[0].startswith(">") and "[بس] هل تعرف" in rows[0] and sum(r.startswith("x") for r in rows) == 1
    said, sec, filmed, doubt = speech_cut.apply(project, plan)
    assert said[0].startswith("هل تعرف") and len(said) == 4 and sec < 10 < filmed and not doubt
    segs, words = film(project)
    assert " ".join(w["w"] for w in words) == " ".join(said)  # every word once, whole, in the new order
    assert max(b["s"] - a["e"] for a, b in zip(words, words[1:])) < 0.45
    assert abs(sum(s["out"] - s["in"] for s in segs) / 30 - sec) < 0.4


def test_a_changed_plan_is_followed(project):
    rows = [r for r in speech_cut.propose(project).splitlines() if not r.startswith("#")]
    last = rows.pop()
    speech_cut.apply(project, "\n".join([last.replace("ويانا", "[ويانا]"), "x" + rows[0].lstrip(">"), *rows[1:]]))
    assert [w["w"] for w in film(project)[1]][:3] == ["تواصلوا", "وننصحكم.", "السلام"]


def test_a_cut_between_two_words_does_not_touch_them(project):
    rows = [r for r in speech_cut.propose(project).splitlines() if "نحكي" in r and r[0] not in "x#"]
    speech_cut.apply(project, rows[0].replace("راح", "[راح]"))
    (_, _, b), (_, a, _) = project.data["brief"]["order"]
    ws = [w for w in jsonio.load(project.path("analysis", "s1.json"))["speech"]["words"] if w["s"] > 4.5]
    assert ws[0]["e"] - 0.03 <= b <= ws[1]["s"] + 0.03 and ws[1]["e"] - 0.03 <= a <= ws[2]["s"] + 0.03


@pytest.mark.parametrize("bad, why", [("  s1 0.40-1.50 | كلام ما انقال", "not said there"), ("  s1 hello", "should look like"), ("x s1 0.40-1.50 | السلام", "leaves nothing"),
                                      ("> s1 0.40-0.90 | السلام\n> s1 0.40-0.90 | السلام", "Only one line")])
def test_a_wrong_plan_says_what_is_wrong(project, bad, why):
    with pytest.raises(StudioError, match=why):
        speech_cut.apply(project, bad)


def test_a_word_too_short_to_be_true_is_named(project):
    f = project.path("analysis", "s1.json")
    a = jsonio.load(f)
    a["speech"]["words"][2]["s"] = a["speech"]["words"][2]["e"] - 0.05
    jsonio.save(f, a)
    assert "شباب" in " ".join(speech_cut.apply(project, speech_cut.propose(project))[3])


def test_footage_that_is_gone_is_noticed(project):
    project.data["brief"]["order"] = [["s9", 0, 2]]
    with pytest.raises(StudioError, match="s9"):
        film(project)
