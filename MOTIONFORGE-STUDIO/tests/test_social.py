"""Covers and carousel: the plan is checked, words stay readable and uncropped, slides join, and the film's own people and pictures are used."""
import json

import numpy as np
import pytest
import skia
from mfs_core import cli, social
from mfs_core.errors import StudioError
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
    assert d["said"] and d["good_faces"] and S.problems(d, [], [], d["seconds"]) == []
    d["thumbnails"] = [{"headline": "*السر", "pictures": [{"person": d["good_faces"][0]}]}, {"headline": "السر", "size": "youtube", "pictures": [{"film": 1.5, "words": False}]}, {"pictures": [{"film": 1.5}]}]
    d["carousel"] = [{"kind": "cover", "headline": "السر", "pictures": [{"person": d["good_faces"][0]}]}, {"kind": "end", "headline": "التصوير", "button": "راسلنا", "pictures": [{"film": 2.0, "words": False}]}]
    (tmp_path / "plan.json").write_text(json.dumps(d), encoding="utf-8")
    assert cli.main(["social", str(p.root), "--load", str(tmp_path / "plan.json")]) == 0
    e2e.keep_mattes(p)
    out = p.path("renders", "social")
    assert {f.name for f in out.iterdir()} == {"thumbnail-1.png", "thumbnail-2.png", "thumbnail-3.png", "carousel-01.png", "carousel-02.png", "sheet-thumbnails.jpg", "sheet-carousel.jpg"}
    assert [cv2.imread(str(out / f"thumbnail-{i}.png")).shape[:2] for i in (1, 2, 3)] == [(1920, 1080), (1080, 1920), (1920, 1080)]
    person = cv2.imread(str(out / "thumbnail-1.png")).astype(int)
    assert abs(person[1900, 200:900] - np.array([0x7a, 0x3a, 0x0b])).sum(1).mean() > 60  # the figure runs out of the lower edge
    assert before == {f: p.path(f).read_bytes() for f in before}
    d["thumbnails"][0]["headline"] = "التصوير"
    (tmp_path / "plan.json").write_text(json.dumps(d), encoding="utf-8")
    assert cli.main(["social", str(p.root), "--load", str(tmp_path / "plan.json"), "--only", "thumbnails"]) == 0
    assert (out / "carousel-02.png").exists() and json.loads(p.path("social.json").read_text(encoding="utf-8"))["carousel"]
