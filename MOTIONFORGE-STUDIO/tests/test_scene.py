"""Camera moves, type that belongs to the scene, transitions made from the picture, and the editor that uses them."""
import numpy as np
import pytest

from mfs_comp import effects, stack
from mfs_core import scene_director as D
from mfs_core.director import styles
from mfs_core.errors import StudioError
from mfs_timeline import timeline as T

SEG = {"source": "s1", "in": 0, "out": 60, "start": 0, "crop": [540, 960], "frame_keys": [[0, 270, 480]],
       "camera": [{"f": 0, "z": 1.0, "x": 270, "y": 480}, {"f": 20, "z": 1.0, "x": 270, "y": 480}, {"f": 32, "z": 1.6, "x": 300, "y": 400}]}


def at(f, seg=SEG):
    return stack.crop_matrix(seg, f, 540, 960, 1080, 1920)[0]


def test_camera_rests_moves_and_arrives():
    assert np.allclose(at(0), at(20)) and np.allclose(at(32), at(59))
    assert at(0)[0, 0] == pytest.approx(2.0) and at(32)[0, 0] == pytest.approx(3.2)
    z = [at(f)[0, 0] for f in range(20, 33)]
    assert all(b >= a for a, b in zip(z, z[1:])) and z[6] - z[5] > 3 * (z[1] - z[0])  # soft start, fast middle


def test_camera_never_leaves_the_footage():
    for f in range(60):
        m = at(f, {**SEG, "camera": [{"f": 0, "z": 0.5, "x": -900, "y": 9000}, {"f": 30, "z": 2, "x": 900, "y": -50}]})
        x0, y0 = -m[0, 2] / m[0, 0], -m[1, 2] / m[1, 1]
        assert x0 >= -1e-2 and y0 >= -1e-2 and x0 + 1080 / m[0, 0] <= 540.01 and y0 + 1920 / m[1, 1] <= 960.01


def test_attached_type_keeps_its_place_in_the_scene():
    """A point of the scene and a point of the type that lie together when the camera rests stay together."""
    spot = np.array([310, 420, 1.0])  # source pixels
    rest = at(40) @ spot
    for f in (0, 22, 26, 30, 50):
        v = stack.View(("s1", at(f)), lambda t: ("s1", at(40)), None)
        p = v.matrix(1.33).mapXY(float(rest[0]), float(rest[1]))
        assert np.allclose([p.x(), p.y()], at(f) @ spot, atol=0.05)
    assert stack.View(("s2", at(0)), lambda t: ("s1", at(40)), None).matrix(1).isIdentity()


def test_adaptive_type_is_dark_on_light_and_light_on_dark():
    plate = np.zeros((480, 270, 3), np.float32)
    plate[:, 135:] = 0.95
    L = {"id": "a", "type": "text", "text": "سسسسسسسسس", "font": "cairo:900", "size": 220, "x": 540, "y": 960, "width": 2000, "start": 0, "end": 2, "anim_in": "none", "anim_out": "none",
         "adaptive": {"light": "#e0d0f0", "dark": "#203040", "glass": 0}}
    c = stack.Canvas(270, 480, 1080)
    px = c.draw([L], 1.0, {}, stack.View(("s1", at(0)), lambda t: ("s1", at(0)), plate))
    solid = px[..., 3] > 250
    left, right = px[:, :100][solid[:, :100]][:, :3].mean(0), px[:, 170:][solid[:, 170:]][:, :3].mean(0)
    assert np.allclose(left, (0xe0, 0xd0, 0xf0), atol=6) and np.allclose(right, (0x20, 0x30, 0x40), atol=6)


@pytest.mark.parametrize("kind", [k for k in effects.KINDS if k not in ("silhouette", "card", "print", "swing")])  # test_agency_style.py has those
def test_picture_transitions_touch_only_their_own_time(kind):
    rng = np.random.default_rng(1)
    pic = np.repeat(np.repeat(rng.random((32, 18, 3)), 15, 0), 15, 1).astype(np.float32)
    L = {"kind": kind, "start": 1.0, "at": 1.2, "end": 1.4}
    assert effects.apply(pic, L, 0.99, 30) is pic and effects.apply(pic, L, 1.4, 30) is pic
    near, far = (np.abs(effects.apply(pic, L, t, 30) - pic).mean() for t in (1.19, 1.02))
    assert near > 0.1 and near > 4 * far
    rgba = np.dstack([pic * 0.5, np.full(pic.shape[:2], 0.5, np.float32)])
    out = effects.apply(rgba, L, 1.15, 30)
    assert out.shape == rgba.shape and (out[..., :3] <= out[..., 3:] + 1e-3).all()


def test_background_treatment_follows_its_keyframes():
    fx = {"darken": 0, "blur": 0, "keyframes": {"darken": [[1, 0], [2, 0.4, "linear"]]}}
    assert stack.fx_at(fx, 0.5) is None and stack.fx_at(fx, 1.5)["darken"] == pytest.approx(0.2)
    assert stack.fx_at({"darken": 0.3}, 9) == {"darken": 0.3}


def test_picture_transition_must_be_above_the_person():
    tl = T.new(1080, 1920, 30, "scene")
    tl["segments"], tl["duration_frames"] = [SEG], 60
    v, p, fx = {"id": "v", "type": "video"}, {"id": "p", "type": "subject"}, {"id": "f", "type": "fx", "kind": "burn", "start": 0, "end": 1}
    T.validate({**tl, "layers": [v, p, fx]})
    with pytest.raises(StudioError, match="above"):
        T.validate({**tl, "layers": [v, fx, p]})


def said(text, gap=0.45):
    return [{"w": w, "s": round(i * gap, 3), "e": round(i * gap + 0.4, 3)} for i, w in enumerate(text.split())]


TALK = said("ماك بوك برو وماك بوك إير بأنسب سعر تلقوها بـM-ONE بكل الموديلات وكل الألوان هسه موجود بذاكرة 256GB 512GB 1TB وحتى 2TB وهمينه برام 16GB 24GB و36GB "
            "هسه تقدرون تتواصلون ويانا على مود تستفسرون عن الأسعار عنواننا بختياري توين تاور", 0.7)
BRIEF = {"headline": "ماك بوك|برو وإير\nبأنسب|سعر", "keywords": ["كل|الموديلات", "كل|الألوان", "بختياري|توين تاور"], "call": {"title": "زبون يتصل"},
         "cta": {"headline": "M-ONE"}, "products": [{"body": "#d9dce1", "screen": ["#2a5bd7", "#e9d5ff"]}] * 5}


def test_spoken_lists_of_amounts_are_found():
    a, b = D.amounts(TALK)
    assert [i["text"] for i in a["items"]] == ["256GB", "512GB", "1TB", "2TB"] and a["label"][0] == "ذاكرة"
    assert [i["text"] for i in b["items"]] == ["16GB", "24GB", "36GB"] and b["label"][0] == "رام"
    assert D.amounts(said("عندي 3 أولاد و 256GB فقط")) == []


def test_every_moment_starts_on_its_word_and_moments_do_not_collide():
    end = TALK[-1]["e"] + 0.5
    shots = D.moments(TALK, BRIEF, styles()["scene"], end)
    when = lambda word: next(w["s"] for w in TALK if w["w"] == word)
    m = {x["kind"]: x for x in shots}
    assert m["steps"]["a"] == when("256GB") and abs(m["call"]["a"] - when("تتواصلون")) < 0.1 and abs(m["key"]["a"] - when("بختياري")) < 0.1
    alone = [x for x in shots if not (x["kind"] == "key" and x["where"] == "chest")]
    assert all(a["b"] <= b["a"] + 1e-6 for a, b in zip(alone, alone[1:])) and all(0 <= x["a"] < x["b"] <= end for x in shots)
    assert [x["kind"] for x in alone] == ["headline", "neon", "products", "steps", "title", "pills", "call", "key"]
    chest = [x for x in shots if x["kind"] == "key" and x["where"] == "chest"]
    assert [x["heavy"] for x in chest] == ["الموديلات", "الألوان"] and chest[0]["keep_thin"] and chest[0]["b"] == chest[1]["late"] > chest[1]["a"]


def test_thin_word_never_crosses_the_heavy_one():
    from mfs_type.draw import text_layout
    F = styles()["scene"]["fonts"]
    for thin, heavy in (("بأنسب", "سعر"), ("ماك بوك", "برو وإير"), ("new", "Colours")):
        H = {"text": heavy, "font": F["display"], "size": 200, "x": 540, "y": 900, "line_height": 1.0}
        t = {"text": thin, "font": F["thin"], "line_height": 1.0, **D._above(thin, F["thin"], D._bounds(H), 200, 1080, True)}
        assert D._bounds(t)[3] < D._bounds(H)[1] and D._bounds(t)[0] >= 0 and text_layout(t).lines


def test_camera_plan_changes_often_and_only_on_words_or_cuts():
    st, end = styles()["scene"], TALK[-1]["e"]
    shots = D.moments(TALK, {}, st, end)
    plan = D.plan_camera(shots, TALK, end, st, [6.0])
    t = [p[0] for p in plan]
    assert t == sorted(t) and max(b - a for a, b in zip(t, t[1:])) < 6
    assert all(any(abs(x - w["s"]) < 0.2 for w in TALK) or x in (0.0, 6.0) for x in t)


def test_music_waits_for_its_drop_and_skips_a_beat():
    from mfs_audio import synth
    from scipy.signal import butter, sosfilt
    x, beats = synth.music("house", 9, drop=4.1, gaps=[6.0])
    low = np.abs(sosfilt(butter(4, 90, "lowpass", fs=synth.SR, output="sos"), x.mean(1)))
    level = lambda a, b: np.sqrt((low[int(a * synth.SR):int(b * synth.SR)] ** 2).mean())
    beat = 60 / 122
    assert len(x) == 9 * synth.SR and min(abs(beats - 4.1)) < 0.001
    assert level(4.1, 5.5) > 4 * level(1, 3.9)
    k = round((6.0 - 4.1) / beat) * beat + 4.1
    assert level(k + 0.05, k + beat - 0.05) < 0.6 * level(k + beat, k + 2 * beat)


@pytest.mark.slow
def test_layers_of_a_scene_edit_restack_to_the_same_picture(tmp_path):
    """Camera-attached and adaptive type and picture transitions are inside the exported layers."""
    import e2e
    from mfs_core import pipeline
    from mfs_render.render import Renderer, _layer
    p = e2e.fresh(tmp_path, style="scene", headline="سر|التسويق", max_duration=2)
    tl, _ = pipeline.edit(p)
    n = tl["duration_frames"]
    person = [x["type"] for x in tl["layers"]].index("subject")
    tl["layers"][person]["shadow"] = 0  # the shadow on the type is documented as not being in the layers
    tl["layers"].insert(person + 1, {"id": "whip", "type": "fx", "kind": "whip", "start": 1.0, "at": 1.2, "end": 1.4})
    assert any(x.get("adaptive") for x in tl["layers"]) and any(x.get("attach") is not None for x in tl["layers"])
    r = Renderer(p, tl)
    r.prepare(everything=True)
    e2e.keep_mattes(p)
    frames = {24: r.still(24), 33: r.still(33)}
    out = {f: None for f in frames}
    for ident in ["plate", *("subject" if x["type"] == "subject" else x["id"] for x in tl["layers"][1:] if x["type"] != "fx")]:
        a, b = _layer(p.root, tl, ident, tmp_path / "x.mov")
        for f in frames:
            if a <= f < b:
                x = e2e.rgba(tmp_path / "x.mov", f - a, 1080, 1920)
                out[f] = x[..., :3] if ident == "plate" else out[f] * (1 - x[..., 3:]) + x[..., :3] * x[..., 3:]
    for f, floor in ((24, 34), (33, 28)):  # blurring layers one by one is not quite blurring their sum
        psnr = -10 * np.log10(np.mean((out[f] - frames[f] / 255.0) ** 2))
        print(f"\nframe {f} of {n}: {psnr:.1f} dB")
        assert psnr > floor


@pytest.mark.slow
def test_scene_style_works_without_speech_and_in_landscape(tmp_path):
    import media as M
    from mfs_core import pipeline
    from mfs_core.media import ffmpeg
    from mfs_project.project import Project
    ffmpeg("-ss", 5, "-i", M.footage("face-demographics-walking.mp4"), "-t", 6, "-an", tmp_path / "walk.mp4")
    p = Project.create(tmp_path / "p")
    p.add_source(tmp_path / "walk.mp4")
    p.data["brief"] = {"aspect": "16:9", "style": "scene", "max_duration": 3, "headline": "new|COLLECTION"}
    p.data["settings"] = {"render": {"workers": 2, "preview_height": 480}}
    p.save()
    pipeline.analyze(p)
    tl, _ = pipeline.edit(p)
    _, report = pipeline.preview(p)
    assert report["ok"], report["items"]
    assert any(x["id"].startswith("hero") for x in tl["layers"])
