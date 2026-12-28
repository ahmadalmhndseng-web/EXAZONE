"""Covers and carousel: the plan is checked, words stay readable and uncropped, slides join, and the film's own people and pictures are used."""
import json
import runpy
from pathlib import Path

import numpy as np
import pytest
import skia
from mfs_core import cli, social
from mfs_core.errors import StudioError
from mfs_render import art as A
from mfs_render import social as S

COLORS = {"main": "#087f79", "hot": "#ff5a3c", "light": "#e6f1ee", "ink": "#0d3a40", "deep": "#04403f", "soft": "#b9f3e6"}
PIC = {"asset": "box"}
SLIDES = [{"kind": "cover", "headline": "أكو شي|*ناقص؟", "pictures": [PIC]}, {"kind": "word", "headline": "نقطة *وحدة", "line": "تكمّلها إلك"},
          {"kind": "grid", "headline": "مستلزمات", "items": [{"text": "جهاز ضغط", "picture": PIC}, {"text": "محرار", "picture": PIC}, {"text": "سماعة", "picture": PIC}]},
          {"kind": "steps", "headline": "شلون تطلب؟", "items": [{"text": "إنت بس اطلب", "picture": PIC}, "والباقي علينا"]},
          {"kind": "list", "headline": "ذاكرة", "items": [{"text": "16GB و24GB و36GB", "line": "الرام"}, "كل الموديلات"]},
          {"kind": "picture", "headline": "أقرب إلك", "pictures": [PIC] * 3}, {"kind": "end", "headline": "النقطة", "button": "اطلب هسه", "contact": ["@noon"], "pictures": [PIC] * 5}]


def plan(**kw):
    return {"brand": "نون", "logo": None, "colors": COLORS, "fonts": {"display": "almarai:800", "body": "almarai:400"}, "carousel": SLIDES,
            "thumbnails": [{"headline": "شنو|*ناقص؟", "pictures": [PIC]}, {"headline": "كل شي *طبي", "tone": "light", "size": "youtube", "pictures": [PIC] * 5}], **kw}


class Shelf:
    """Stands in for a project: every picture is a grey box."""
    tl = {"layers": []}

    def get(self, q, colours):
        px = np.zeros((300, 400, 4), np.uint8)
        px[20:, 20:-20] = (90, 90, 90, 255)
        return {"image": skia.Image.fromarray(px, skia.kRGBA_8888_ColorType), "cut": True}


def test_plan_is_checked_in_words():
    ok = lambda **kw: S.problems(plan(**kw), ["box"], ["laptop"], 15)
    assert ok() == []
    bad = lambda q: " ".join(ok(carousel=[q, SLIDES[1]]))
    assert "needs a headline" in bad({"kind": "word"})
    assert "unknown kind 'poster'" in bad({"kind": "poster", "headline": "x"})
    assert "unknown asset 'car'" in bad({"headline": "x", "pictures": [{"asset": "car"}]})
    assert "outside the film" in bad({"headline": "x", "pictures": [{"film": 99}]})
    assert "stands alone" in bad({"headline": "x", "pictures": [{"person": 2}, PIC]})
    assert "2 to 6 items" in bad({"kind": "grid", "headline": "x", "items": [{"text": "a"}]})
    assert "colors has no 'hot'" in ok(colors={k: v for k, v in COLORS.items() if k != "hot"})
    assert ok(carousel=[], thumbnails=[]) == ["give thumbnails, a carousel, or both"]
    assert ok(thumbnails=[{"pictures": [{"film": 3}]}]) == []  # the frame has words of its own


@pytest.mark.parametrize("i", range(len(SLIDES)))
def test_every_kind_of_slide_is_readable(i):
    for tone in S.TONES:
        p = plan(carousel=[{**q, "tone": tone} for q in SLIDES])
        B = S.slide(p, i, Shelf())
        assert B.pixels().shape == (1350, 1080, 3)
        assert [r for r in S.check(B, S.slide(p, i, Shelf(), False).pixels(), "x", (20, 20, 1060, 1330)) if r["level"] != "pass"] == []


@pytest.mark.parametrize("i", [0, 1])
def test_cover_keeps_its_words_in_the_part_a_profile_shows(i):
    B = S.cover(plan(), plan()["thumbnails"][i], Shelf())
    assert (B.W, B.H) == [(1080, 1920), (1920, 1080)][i]
    if i == 0:
        assert min(s["box"][1] for s in B.said) >= 240 and max(s["box"][3] for s in B.said) <= 1680


def test_trouble_is_reported():
    B = S.Board((1080, 1350), plan(), Shelf(), "main")
    B.ground()
    clean = B.pixels()
    B.write("طويل", (0, 0, 500, 200), place="top", align="left")
    B.write("صغير", (300, 600, 340, 620))
    B.write("نفس اللون", (100, 900, 900, 1100), on="light", tone="ink", key="key", big=100)
    said = " ".join(r["message"] for r in S.check(B, clean, "x", (20, 20, 1060, 1330)))
    assert "cropped" in said and "small" in said and "hard to read" in said


def test_neighbouring_slides_join_both_ways():
    p = plan(carousel=[{**q, "tone": "light"} for q in SLIDES[1:4]])
    a, b = (S.slide(p, i, Shelf(), False).pixels()[1150:].astype(int) for i in (0, 1))
    assert abs(a[:, -1] - b[:, 0]).max() < 26 and abs(b[:, -1] - a[:, 0]).max() < 26  # the dots of the line meet at one height


def test_a_list_of_amounts_reads_from_the_right():
    B = S.Board((1080, 1350), plan(), Shelf(), "main")
    B.write("16GB و24GB و36GB", (50, 300, 1000, 500), "cairo:900 / inter-tight:800", 60)
    xs = [s["box"][0] for s in B.said]
    assert xs == sorted(xs, reverse=True)


ART = [{"halftone": [1080, 1350, 200, 200]}, {"rays": [540, 700]}, {"puff": "نون", "box": [140, 100, 940, 560], "color": "white", "dots": "hot", "fat": 12}, {"pic": PIC, "box": [-100, 560, 300, 860], "turn": 9},
       {"type": "النقطة اللي ناقصتك", "box": [330, 590, 1000, 690], "color": "white"}, {"sticker": "اطلب هسه", "at": [800, 790], "size": 50}, {"sticker": "جديد", "at": [170, 1190], "shape": "burst", "fill": "hot", "color": "white"},
       {"chat": [{"me": "أحتاج محرار"}, {"them": "..."}], "box": [320, 860, 1000, 1160], "size": 52}, {"search": "محرار", "box": [320, 1190, 1000, 1310]}, {"ring": [60, 60, 30]}, {"ball": [1000, 60, 30]},
       {"arrow": [80, 900, 200, 1050]}, {"tube": [[60, 1150], [160, 1080], [280, 1150]], "wide": 30, "color": "soft"}, {"scribble": [360, 700, 940, 720], "color": "soft"}]


def art_slide(*layers, **kw):
    p = plan(carousel=[{"ground": ["main", "deep"], "layers": list(layers), **kw}, SLIDES[1]])
    assert S.problems(p, ["box"], ["laptop"], 15) == []
    B = S.slide(p, 0, Shelf())
    return B, [r for r in S.check(B, None, "x", (20, 20, 1060, 1330)) if r["level"] != "pass"]


def test_a_free_composition_with_every_kind_of_layer():
    assert {k for x in ART for k in A.KINDS if k in x} == set(A.KINDS)
    B, found = art_slide(*ART)
    assert found == [] and len(B.places["نون"]) == 2


def test_the_dots_of_letters_are_balls_and_one_can_be_missing():
    puff = {"puff": "نون", "box": [100, 300, 980, 1000], "color": "white", "dots": "hot"}
    red = lambda B: int(((B.pixels()[..., 0] > 200) & (B.pixels()[..., 2] < 110)).sum())
    two, one = (red(art_slide({**puff, **q})[0]) for q in ({}, {"missing": 0, "ghost": False}))
    assert two > 3000 and 0.4 < one / two < 0.6
    assert len(art_slide({**puff, "puff": "ناقصك"})[0].places["ناقصك"]) == 3  # the sign inside the kaf is no dot
    assert len(art_slide({**puff, "puff": "شي", "fat": 30})[0].places["شي"]) == 5  # neither do swollen dots grow together


def test_a_covered_dot_or_letter_is_noticed():
    puff = {"puff": "نون", "box": [100, 300, 980, 1000], "color": "white", "dots": "hot"}
    x, y, r = art_slide(puff)[0].places["نون"][0]
    assert "covered" in art_slide(puff, {"ball": [x, y, 1.2 * r], "color": "main"})[1][0]["message"]
    assert "cropped" in art_slide({"type": "طويل", "box": [-60, 300, 700, 600], "color": "white"})[1][0]["message"]
    assert "hard to read" in art_slide({"type": "طويل", "box": [200, 300, 700, 600], "color": "#10847e"})[1][0]["message"]


def test_a_composition_is_checked_in_words():
    bad = lambda x, **kw: " ".join(S.problems(plan(carousel=[{"layers": [x], **kw}, SLIDES[1]]), ["box"], [], 15))
    assert "a layer is one of" in bad({"text": "x"})
    assert "box needs 4 numbers" in bad({"puff": "x"})
    assert "unknown colour 'pink'" in bad({"ball": [1, 2, 3], "color": "pink"}) and "unknown colour 'sky'" in bad({"ball": [1, 2, 3]}, ground="sky")
    assert "unknown asset 'car'" in bad({"pic": {"asset": "car"}, "box": [0, 0, 9, 9]})
    assert "strokes of گ" in bad({"puff": "گعدت", "box": [0, 0, 9, 9]})
    assert "2 or more points" in bad({"tube": [[1, 2]]}) and "unknown colour 'pink'" in bad({"tube": [[1, 2], [3, 4]], "color": "pink"})
    assert "a message is" in bad({"chat": [{"you": "x"}], "box": [0, 0, 9, 9]})


def test_a_hose_runs_on_from_slide_to_slide_and_lies_over_itself():
    line = [[-60, 900], [0, 900], [300, 900]]
    a, b = (S.slide(plan(carousel=[{"ground": g, "layers": [{"tube": t, "wide": 60}]}] * 2), 0, Shelf()).pixels()[:, :].astype(int)
            for g, t in (("light", [*line, [540, 700], [800, 900], [1080, 900], [1140, 900]]), ("soft", [*line, [1080, 900], [1140, 900]])))
    assert abs(a[874:926, -1] - b[874:926, 0]).max() < 14 and abs(b[874:926, -1] - a[874:926, 0]).max() < 14
    x = A._hose(((100, 200), (300, 200), (400, 100), (300, 40), (200, 100), (200, 160), (200, 240), (200, 310), (200, 380)), 20, "#ff5a3c", "#04403f", (500, 400)).astype(int)
    assert x[100, 495, 3] == 0 and x[330, 200, 3] == 255 and x[300, 60, 3] == 0
    assert abs(x[200, 200, :3] - x[330, 200, :3]).max() < 12  # the later part lies on top, unbroken
    assert x[200, 172, :3].sum() < x[200, 130, :3].sum()  # and throws a shadow on the earlier one


def test_half_a_ball_waits_on_both_sides_of_a_composed_slide():
    p = plan(seam={"y": 1100, "r": 90}, carousel=[{"ground": g, "layers": [{"type": "نون", "box": [300, 300, 800, 500], "color": "ink"}]} for g in ("light", "soft")])
    a, b = (S.slide(p, i, Shelf()).pixels()[1030:1170].astype(int) for i in (0, 1))
    for left, right in ((a, b), (b, a)):
        assert abs(left[:, -1] - right[:, 0]).max() < 14


def test_a_post_needs_no_film(tmp_path, capsys):
    root, pic = tmp_path / "post", tmp_path / "box.png"
    skia.Image.fromarray(np.full((80, 120, 4), 255, np.uint8), skia.kRGBA_8888_ColorType).save(str(pic))
    run = lambda *a: cli.main([str(x) for x in a])
    assert run("new", root, "--post", "--brand", "نون") == 0 and run("add", root, pic, "--as", "box") == 0
    capsys.readouterr()
    assert run("social", root) == 0
    d = json.loads(capsys.readouterr().out)
    assert d["brand"] == "نون" and d["pictures_there_are"] == [PIC] and "said" not in d and d["thumbnails"] == d["carousel"] == []
    file = tmp_path / "plan.json"
    draw = lambda **kw: (file.write_text(json.dumps({**d, **kw}, ensure_ascii=False), encoding="utf-8"), run("social", root, "--load", file))[1]
    slide = {"ground": "main", "layers": [{"pic": PIC, "box": [300, 700, 800, 1000]}, {"type": "قيس صح", "box": [200, 300, 880, 500], "color": "white"}]}
    assert draw(carousel=[slide, slide], caption="احفظ البوست") == 0
    assert (root / "renders/social/caption.txt").read_text(encoding="utf-8") == "احفظ البوست\n" and (root / "renders/social/carousel-02.png").exists()
    assert draw(carousel=[slide, {"layers": [{"pic": {"film": 1}, "box": [0, 0, 9, 9]}]}]) == 1 and "has no film" in capsys.readouterr().err
    assert run("save", root, "--to", tmp_path / "post.mfs") == 0 and run("open", tmp_path / "post.mfs", tmp_path / "again") == 0
    assert run("new", tmp_path / "x", "a.mp4", "--post") == 1 and not (tmp_path / "x").exists()


EXAMPLE = Path(__file__).parents[1] / ".claude/skills/motionforge-studio/scripts/post_example.py"


@pytest.mark.skipif(not EXAMPLE.exists(), reason="the studio inside the skill comes without the skill")
def test_the_example_of_the_skill_can_be_drawn():
    example = runpy.run_path(str(EXAMPLE))["PLAN"]
    assert S.problems(example, [], [], None) == []
    for i in range(len(example["carousel"])):
        assert [r for r in S.check(S.slide(example, i, Shelf()), None, "x", (34, 20, 1046, 1330)) if r["level"] != "pass"] == []


def test_what_is_said_is_cut_into_sentences():
    w = lambda t, s: {"w": t, "s": s, "e": s + 0.3}
    got = social.sentences([w("أكو", 0), w("شي؟", 0.3), w("نقطة", 0.6), w("وحدة", 0.9), w("نون", 2.0)])
    assert [g["text"] for g in got] == ["أكو شي؟", "نقطة وحدة", "نون"]


def test_a_broken_plan_file_is_explained(tmp_path):
    (tmp_path / "p.json").write_text("{", encoding="utf-8")
    with pytest.raises(StudioError, match="no valid JSON"):
        social.load(tmp_path / "p.json")


@pytest.mark.slow
def test_from_a_film_to_its_covers_and_carousel(tmp_path, capsys):
    import cv2
    import e2e
    from mfs_core import pipeline
    p = e2e.fresh(tmp_path, headline="سر|التسويق", style="viral", brand="سر", colors="#0b3a7a")
    pipeline.edit(p)
    before = {f: p.path(f).read_bytes() for f in ("project.json", "timeline.json")}
    capsys.readouterr()
    assert cli.main(["social", str(p.root)]) == 0
    d = json.loads(capsys.readouterr().out)
    assert d["said"] and d["good_faces"] and d["thumbnails"] == d["carousel"] == []
    d["thumbnails"] = [{"headline": "*السر", "pictures": [{"person": d["good_faces"][0]}]}, {"headline": "السر", "size": "youtube", "pictures": [{"film": 1.5, "words": False}]}, {"pictures": [{"film": 1.5}]},
                       {"ground": "main", "layers": [{"puff": "السر؟", "box": [80, 300, 1000, 640], "fat": 12}, {"pic": {"person": d["good_faces"][0]}, "box": [0, 760, 1080, 1920], "place": "bottom"}]}]
    d["carousel"] = [{"kind": "cover", "headline": "السر", "pictures": [{"person": d["good_faces"][0]}]}, {"kind": "end", "headline": "التصوير", "button": "راسلنا", "pictures": [{"film": 2.0, "words": False}]}]
    (tmp_path / "plan.json").write_text(json.dumps(d), encoding="utf-8")
    assert cli.main(["social", str(p.root), "--load", str(tmp_path / "plan.json")]) == 0
    e2e.keep_mattes(p)
    out = p.path("renders", "social")
    assert {f.name for f in out.iterdir()} == {"thumbnail-1.png", "thumbnail-2.png", "thumbnail-3.png", "thumbnail-4.png", "carousel-01.png", "carousel-02.png", "sheet-thumbnails.jpg", "sheet-carousel.jpg"}
    assert [cv2.imread(str(out / f"thumbnail-{i}.png")).shape[:2] for i in (1, 2, 3)] == [(1920, 1080), (1080, 1920), (1920, 1080)]
    person = cv2.imread(str(out / "thumbnail-1.png")).astype(int)
    assert abs(person[1900, 200:900] - np.array([0x7a, 0x3a, 0x0b])).sum(1).mean() > 60  # the figure runs out of the lower edge
    assert before == {f: p.path(f).read_bytes() for f in before}
    d["thumbnails"][0]["headline"] = "التصوير"
    (tmp_path / "plan.json").write_text(json.dumps(d), encoding="utf-8")
    assert cli.main(["social", str(p.root), "--load", str(tmp_path / "plan.json"), "--only", "thumbnails"]) == 0
    assert (out / "carousel-02.png").exists() and json.loads(p.path("social.json").read_text(encoding="utf-8"))["carousel"]
