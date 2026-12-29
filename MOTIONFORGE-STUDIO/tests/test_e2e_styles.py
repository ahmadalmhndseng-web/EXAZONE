import numpy as np
import pytest

import e2e
import media as M
from mfs_audio import synth
from mfs_comp.grade import LOOKS
from mfs_core import pipeline
from mfs_core.director import ASPECT, styles
from mfs_motion.graphics import GRAPHICS
from mfs_project.project import Project
from mfs_timeline import timeline as T
from mfs_type import animate, fonts

BRIEF = {"headline": "سر التسويق", "name": "أحمد علي", "role": "خبير تسويق", "badge": "خصم 50%", "cta": {"headline": "ابدأ اليوم", "button": "راسلنا", "handle": "@demo"}}


@pytest.mark.parametrize("name", sorted(styles()))
def test_style_definition_refers_only_to_things_that_exist(name):
    s = styles()[name]
    assert s["look"] in LOOKS and s["music"]["mood"] in synth.MOODS
    for spec in s["fonts"].values():
        assert fonts.stack(spec)
    assert {s["hero"]["anim_in"], s["hero"]["anim_out"], s["captions"]["anim_in"]} <= set(animate.ANIMATIONS)
    assert {v for v in s["sfx"].values() if v} <= set(synth.SFX)
    assert set(s["graphics"]) <= set(GRAPHICS) | {"dust", "sparks", "confetti", "border", "corners"}


def test_automatic_keywords_and_caption_breaks():
    from mfs_core.director import group_words, pick_keywords
    text = "السر الأول هو المحتوى القوي السر الثاني هو التصوير".split()
    words = [{"w": w, "s": i * 0.6 + (0.35 if i >= 5 else 0), "e": i * 0.6 + 0.55 + (0.35 if i >= 5 else 0)} for i, w in enumerate(text)]
    assert [w["w"] for w in pick_keywords(words, 2)] == ["المحتوى", "التصوير"]
    groups = [[w["w"] for w in g["words"]] for g in group_words(words, 5)]
    assert sum(groups, []) == text
    assert ["المحتوى", "القوي", "السر"] not in [g[-3:] for g in groups] and any(g[0] == "السر" and "الثاني" in g for g in groups)


def test_length_limit_ends_after_a_whole_word():
    from mfs_core.director import cut
    words = [{"w": "w", "s": i * 0.5 + 0.1, "e": i * 0.5 + 0.45} for i in range(12)]
    a = {"id": "s1", "info": {"width": 1080, "height": 1920, "duration": 7.0, "frames": 210}, "faces": [], "scan": {}, "speech": {"words": words, "vad": []}}
    segs = cut([a], styles()["documentary"], {"max_duration": 3}, (1080, 1920), 30, None)
    end, length = segs[-1]["out"] / 30, sum(s["out"] - s["in"] for s in segs) / 30
    assert 2.4 < length <= 3.0 and not any(w["s"] < end < w["e"] for w in words)


@pytest.mark.slow
@pytest.mark.parametrize("name", sorted(styles()))
def test_style_edits_renders_and_passes_quality_control(name, tmp_path):
    p = e2e.fresh(tmp_path, style=name, **BRIEF)
    p.data["settings"] = {"render": {"workers": 2, "preview_height": 640}}
    p.save()
    tl, _ = pipeline.edit(p)
    _, report = pipeline.preview(p)
    e2e.keep_mattes(p)
    assert report["ok"], [i for i in report["items"] if i["level"] == "fail"]
    warned = {i["check"] for i in report["items"] if i["level"] == "warn"}
    print(f"\n{name}: {len(tl['layers'])} layers, warnings: {sorted(warned)}")
    assert "face covered" not in warned
    ids = {x["id"] for x in tl["layers"]}
    if styles()[name].get("directing") == "app3d":  # few words on a phone and in space; the footage only gives its voice
        L = tl["layers"][-1]
        assert L["type"] == "app3d" and set("السر المحتوى التصوير".split()) & {q["text"] for q in L["words"]}
        return
    if styles()[name].get("directing") == "poem":  # drawn places with a few words; the footage only gives its voice
        L = tl["layers"][-1]
        assert L["type"] == "poem" and L["scenes"] and set("السر المحتوى التصوير".split()) & {q["text"] for q in L["words"]}
        return
    if styles()[name].get("directing") == "journey":  # every word stands in a drawn place; the footage only gives its voice
        L = tl["layers"][-1]
        assert L["type"] == "journey" and L["places"] and not L.get("calm") and L["words"][-1]["text"] == "@demo"
        assert set("السر الأول المحتوى القوي الثاني التصوير".split()) <= {q["text"] for q in L["words"]}
        return
    if styles()[name].get("directing") == "magazine":  # every word on its page; the last page is the end card
        L = tl["layers"][-1]
        assert L["type"] == "magazine" and {"person", "footage"} <= ids and L["pages"][-1]["show"] == "end" and L["pages"][0]["show"] == "person"
        assert set("السر الأول المحتوى القوي الثاني التصوير".split()) <= set(" ".join(q["text"] for q in L["words"]).split())
        return
    assert {"end-card", "person", "footage"} <= ids
    if styles()[name].get("directing") in ("collage", "brand_motion", "app_pop", "world", "halftone"):  # its scenes carry the words
        shown = " ".join(q["text"] for x in tl["layers"] if x["type"] in ("collage", "motion", "pop", "world", "halftone") for q in x["words"]).split()
        assert set("السر الأول المحتوى القوي الثاني التصوير".split()) <= set(shown)
    elif styles()[name].get("directing") in ("space", "agency"):  # its words and its captions share what is said
        from mfs_motion import agency, space
        shown = " ".join([q[0] for m in (space, agency) for x in tl["layers"] if x["type"] in m.LAYERS for q in m.words(x, (1080, 1920))]
                         + [w["w"] for x in tl["layers"] if x["type"] == "captions" for g in x["groups"] for w in g["words"]]).split()
        assert set("السر الأول المحتوى الثاني التصوير".split()) <= set(shown)
    else:
        assert "captions" in ids


@pytest.mark.slow
@pytest.mark.parametrize("aspect", sorted(ASPECT))
def test_silent_footage_in_every_shape_cuts_on_the_beat(aspect, tmp_path):
    clip = M.footage("face-demographics-walking.mp4")
    p = Project.create(tmp_path / "p")
    from mfs_core.media import ffmpeg
    ffmpeg("-ss", 5, "-i", clip, "-t", 12, "-an", tmp_path / "walk.mp4")
    p.add_source(tmp_path / "walk.mp4")
    p.data["brief"] = {"aspect": aspect, "style": "luxury", "max_duration": 4, "headline": "New Collection"}
    p.data["settings"] = {"render": {"workers": 2, "preview_height": 480}}
    p.save()
    pipeline.analyze(p)
    tl, _ = pipeline.edit(p)
    _, report = pipeline.preview(p)
    assert report["ok"], report["items"]
    assert (tl["canvas"]["w"], tl["canvas"]["h"]) == ASPECT[aspect]
    beat = 60 / synth.MOODS["luxury"][0]
    cuts = [s["start"] / 30 for s in tl["segments"][1:]]
    assert cuts and max(abs(c / beat - round(c / beat)) * beat for c in cuts) < 0.02
    assert T.seconds(tl) <= 4.05 and np.isfinite(tl["duration_frames"])
