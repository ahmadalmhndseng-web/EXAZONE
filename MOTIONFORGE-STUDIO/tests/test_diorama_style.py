"""Style 24, the miniature sets: the plan of the flight, the automatic director, and the pictures Blender makes of it."""
import copy

import cv2
import numpy as np
import pytest
import soundfile as sf

from mfs_audio import synth
from mfs_core import cli
from mfs_core import diorama_director as D
from mfs_core.director import styles
from mfs_core.errors import StudioError
from mfs_core.menu import blender_here, best_moment
from mfs_motion import diorama as S
from mfs_motion import diorama_path as Q
from mfs_motion import diorama_type as W
from mfs_motion import scenes
from mfs_project.project import Project
from mfs_render.render import Renderer
from mfs_timeline import timeline as T

ST, SIZE = styles()["diorama"], (1080, 1920)
C = {k: ST["palette"][k] for k in S.COLOURS}
needs_blender = pytest.mark.skipif(not blender_here(), reason="Blender is not installed (mfs setup --blender)")
WAY = ("shop", "street", "gift", "studio", "screen")


def film(places=WAY, each=2.0, again=True, rows=2, **kw):
    """A word a row in every place, half a second apart."""
    text = "ليش غالي القيمة صورت طلع سعرك حلو شاف".split()
    P = [{"place": p, "start": round(i * each, 2)} for i, p in enumerate(places)]
    words = [{"text": text[(2 * i + r) % 8], "t": round(i * each + .1 + .5 * r, 2), "place": i, "group": 0, "row": r} for i in range(len(P)) for r in range(rows)]
    end = len(P) * each
    if again:
        P.append({"place": "shop", "start": end, "again": True}); end += .5
    return {"id": "film", "type": "diorama", "kind": "film", "start": 0.0, "end": round(end, 3), "font": ST["fonts"]["display"], "small": ST["fonts"]["body"], "colors": C, "words": words, "places": P, **kw}


def eye(l, t, where):
    v, s = Q.along(*Q.way(l["camera"], l["sets"]), t), l["sets"][where]
    return (v[:3] - np.array(s["at"])) / s["size"], (v[3:6] - np.array(s["at"])) / s["size"]


# --- the plan --------------------------------------------------------------------------------------

def test_registered_and_valid():
    assert scenes.of({"type": "diorama"}) is S and S.problems(film()) == [] and S.assets(film(mark="logo", product="bottle")) == ["logo", "bottle"]


def test_problems_in_words():
    say = lambda L: " ".join(S.problems(L))
    L = film()
    assert "no 'gold'" in say({**L, "colors": {k: C[k] for k in ("letters", "main", "second")}}) and "unknown place 'moon'" in say(film(["shop", "moon"]))
    assert "begins in the shop" in say(film(["studio", "screen"])) and "no way from shop to gift" in say(film(["shop", "gift"], again=False)) and "too short" in say(film(each=.6))
    assert "needs places" in say({**L, "places": []}) and "unknown act" in say({**L, "words": [{**L["words"][0], "act": "sing"}]}) and "no place 9" in say({**L, "words": [{**L["words"][0], "place": 9}]})
    assert "present needs words" in say({**L, "words": [w for w in L["words"] if w["place"] != 2]}) and "room for 3" in say({**L, "words": [{**L["words"][-1], "row": r} for r in range(4)] + L["words"][:6]})


@pytest.mark.parametrize("places", [WAY, ("shop", "screen"), ("shop", "studio", "screen"), ("shop", "street", "studio", "screen"), (*WAY, *WAY), ("shop", "screen", "shop", "screen")])
def test_legs_meet_without_a_jump(places):
    """Every frame belongs to one leg; where a leg ends inside a screen the next goes on from the same spot, at the same speed."""
    L = film(places)
    G = S.legs(L, 24)
    frames = [f for l in G for f in range(l["first"], l["last"] + 1)]
    assert frames == list(range(round(L["end"] * 24)))
    glass = 0
    for a, b in zip(G, G[1:]):
        if L["places"][b["places"][0]]["place"] == "studio":  # hidden by light
            assert min(abs(b["first"] / 24 - t) for t in S.flashes(L)) < .05
            continue
        glass += 1
        s = next(i for i in a["where"] if i in b["where"] and L["places"][i]["place"] == "screen")
        for f in (b["first"] - 1.5, b["first"] - .5, b["first"] + .5):
            for u, v in zip(eye(a, f / 24, a["where"][s]), eye(b, f / 24, b["where"][s])):
                assert np.abs(u - v).max() < 1e-3
        at = eye(a, (b["first"] - .5) / 24, a["where"][s])[0]
        assert -2.6 < at[1] < 0, "the frame of the telephone is in the picture, or the eye is behind the glass"
    assert glass == 2 * places.count("screen")


def test_the_eye_is_never_behind_the_glass_of_a_leg():
    for places in (WAY, ("shop", "screen"), (*WAY, *WAY)):
        for l in S.legs(film(places), 24):
            for i, s in enumerate(l["sets"]):
                if s.get("through"):
                    for f in range(l["first"], l["last"] + 1):
                        e = eye(l, f / 24, i)[0]
                        assert e[1] < 0 or abs(e[0]) > 1.6, (places, f)


def test_the_end_is_the_beginning():
    L = film()
    G = S.legs(L, 24)
    a, b = eye(G[0], 0, 0), eye(G[-1], L["end"], G[-1]["where"][5])
    assert np.allclose(a, b, atol=1e-6)
    first, last = ([w for w in l["words"] if w["set"] == l["where"][i]] for l, i in ((G[0], 0), (G[-1], 5)))
    assert first[0]["how"] == "drop" and [(w["text"], w["at"], w["size"]) for w in first[1:]] == [(w["text"], w["at"], w["size"]) for w in last]  # all but the word that falls in again
    assert S.coin(L, 0) == S.coin(L, 5) == 1 and [S.coin(L, i) for i in range(5)] == sorted((S.coin(L, i) for i in range(5)), reverse=True)


@pytest.mark.parametrize("size", [(1080, 1920), (1080, 1350), (1080, 1080), (1920, 1080)])
def test_words_are_seen(size):
    for rows in (1, 2, 3):
        L = film(rows=rows, each=2.4)
        for k, w in enumerate(L["words"]):
            assert S.seen(L, k, size) >= .3, (rows, w)


def test_words_in_a_row_stand_beside_each_other():
    L = film(["shop"], again=False)
    L["words"] = [{"text": x, "t": .5 + i, "place": 0, "group": 0, "row": 0} for i, x in enumerate(["ما", "شاف", "القيمة"])]
    q = [w for _, w in S.lay(L)]
    side = sorted((w["at"][0] + W.pieces(w["text"], w["font"])["box"][0] * w["size"], w["at"][0] + W.pieces(w["text"], w["font"])["box"][2] * w["size"], w["text"]) for w in q)
    assert [s[2] for s in side] == ["القيمة", "شاف", "ما"] and all(a[1] < b[0] for a, b in zip(side, side[1:]))  # read from right to left


def test_every_part_of_a_letter_is_there():
    for text, n in (("وبثانيتين", 3), ("القيمة", 2), ("sale", 4), ("غالي؟", 3)):
        q = W.pieces(text, ST["fonts"]["display"])
        assert len(q["pieces"]) == n, (text, len(q["pieces"]))
        a, ink = W.Y.ink(text, ST["fonts"]["display"])[0], 0.
        for p in q["pieces"]:
            ink += abs(sum(cv2.contourArea(np.array(l, np.float32), True) for l in p["lines"]))
        assert ink == pytest.approx((np.asarray(a, float) / a.max()).sum() / W.Y.EM ** 2, rel=.04), text


# --- the director ----------------------------------------------------------------------------------

SAID = "ليش الزبون يكول غالي؟ | مو لأن سعرك غالي، | لأن ما شاف القيمة. | صورت حلو، ونشرت، | وبثانيتين طلع من الفيديو."


def spoken(text, t=.1, step=.42):
    out = []
    for w in text.split():
        if w == "|":
            t += .35
        else:
            out.append({"w": w, "s": round(t, 2), "e": round(t + step * .85, 2)})
            t += step
    return out


def recording(tmp_path, words, tail=1.0):
    n = int(synth.SR * (words[-1]["e"] + tail))
    x = np.zeros(n)
    for w in words:
        a, b = int(w["s"] * synth.SR), int(w["e"] * synth.SR)
        x[a:b] = .2 * np.sin(2 * np.pi * 190 * np.arange(b - a) / synth.SR)
    sf.write(tmp_path / "v.wav", x, synth.SR)
    assert cli.main(["new", str(tmp_path / "p"), "--voice", str(tmp_path / "v.wav")]) == 0
    p, d = Project(tmp_path / "p"), n / synth.SR
    p.data["brief"] = {"style": "diorama", "language": "ar"}
    return p, {"id": "s1", "info": {"duration": d, "frames": int(d * 30), "width": 1080, "height": 1920, "fps": 30}, "speech": {"words": words, "corrected": True}, "faces": [], "scan": []}


def direct(p, a, size=SIZE, **brief):
    p.data["brief"] = {"style": "diorama", "language": "ar", **brief}
    notes = []
    return D.direct(p, [a], ST, "diorama", size, {"mood": "cinematic", "gain_db": -15}, notes, lambda m: None)


def test_a_voice_becomes_a_film_that_closes(tmp_path):
    p, a = recording(tmp_path, spoken(SAID))
    tl, notes = direct(p, a)
    T.validate(tl, {"s1": a["info"]["frames"]})
    L = tl["layers"][-1]
    assert [q["place"] for q in L["places"]] == [*WAY, "shop"] and L["places"][-1]["again"] and S.problems(L) == []
    assert [w["text"] for w in L["words"]] == [w.strip("،.") for w in SAID.split() if w != "|"]
    assert next(w for w in L["words"] if w["text"] == "غالي")["act"] == "fall" and all(S.seen(L, k, fps=30) >= .3 for k in range(len(L["words"])))
    fx = {e["name"] for e in tl["audio"]["sfx"]}
    assert {"boom", "whoosh", "click", "tick", "impact", "shimmer"} <= fx and any("round and round" in n for n in notes) and any("hours for the final" in n for n in notes)
    assert best_moment(tl) == pytest.approx(L["words"][3]["t"] + .3)


def test_the_brief_is_followed(tmp_path):
    p, a = recording(tmp_path, spoken(SAID))
    tl, _ = direct(p, a, cta={"headline": "متجر النور", "handle": "@demo"}, colors="#ffffff,#0a7a5a", diorama={"places": ["shop", "studio", "screen"], "bag": False, "quick": True})
    L = tl["layers"][-1]
    assert [q["place"] for q in L["places"]] == ["shop", "studio", "screen", "shop"] and [w["text"] for w in L["words"]][-2:] == ["متجر النور", "@demo"] and L["words"][-1]["place"] == 3
    assert L["colors"]["main"] == "#0a7a5a" and L["bag"] is False and L["quick"] and not S.loops(L) and all(not l["bag"] for l in S.legs(L, 30))
    tl, _ = direct(p, a, diorama={"places": ["shop", {"place": "screen", "say": "لأن"}], "lines": ["ليش الزبون|يكول غالي؟", {"text": "لأن ما|شاف", "at": 5.0, "act": "leave"}, "صورت حلو"], "loop": False})
    L = tl["layers"][-1]
    assert [w["row"] for w in L["words"][:4]] == [0, 0, 1, 1] and next(w for w in L["words"] if w["text"] == "شاف")["act"] == "leave" and len(L["places"]) == 2
    for bad, why in (({"places": ["shop", "gift"]}, "no way from shop to gift"), ({"places": ["studio"]}, "begins in the shop"), ({"places": ["shop", "mars"]}, "Unknown place"), ({"places": ["shop", "street"]}, "End diorama.places with screen"),
                     ({"lines": [{"text": "ليش", "at": 0, "act": "sing"}]}, "Unknown act"), ({"places": ["shop", {"place": "screen", "say": "بطيخ"}]}, "was not heard")):
        with pytest.raises(StudioError, match=why):
            direct(p, a, diorama=bad)
    with pytest.raises(StudioError, match="not a colour"):
        direct(p, a, colors="red")
    with pytest.raises(StudioError, match="no place for a cta"):
        direct(p, a, cta={"headline": "x"}, diorama={"loop": True})


def test_long_and_short_voices(tmp_path):
    p, a = recording(tmp_path, spoken("ليش غالي؟"))
    for n in (0, 3, 12):  # the plan is made from the words alone, so one short recording stands for all
        words = spoken(" | ".join([SAID] * n) if n else "ليش غالي؟")
        d = words[-1]["e"] + 1
        b = {**a, "info": {**a["info"], "duration": d, "frames": int(d * 30)}, "speech": {"words": words, "corrected": True}}
        tl, _ = direct(p, b)
        L = tl["layers"][-1]
        assert S.problems(L) == [] and L["places"][0]["place"] == "shop" and len(L["words"]) == max(2, 19 * n)
        G = S.legs(L, 30)
        assert [f for l in G for f in range(l["first"], l["last"] + 1)] == list(range(tl["duration_frames"]))


def test_a_product_becomes_a_body(tmp_path):
    px = np.zeros((300, 200, 4), np.uint8)
    cv2.ellipse(px, (110, 160), (50, 120), 0, 0, 360, (40, 90, 230, 255), -1)
    cv2.imwrite(str(tmp_path / "b.png"), px)
    q = S.outline(str(tmp_path / "b.png"))
    v = np.array(q["lines"][0])
    assert v[:, 1].min() == pytest.approx(0, abs=.01) and v[:, 1].max() == pytest.approx(1, abs=.02) and abs(v[:, 0].min() + v[:, 0].max()) < .02
    sx, sy, x, y = q["map"]
    assert (sx * v[:, 0].max() + x) * 200 == pytest.approx(160, abs=2.5) and (sy * v[:, 1].max() + y) * 300 == pytest.approx(260, abs=2.5)


def test_without_blender_it_says_how(monkeypatch, tmp_path):
    monkeypatch.setenv("MFS_BLENDER", str(tmp_path / "none"))
    with pytest.raises(StudioError, match="mfs setup --blender"):
        S.shoot(S.jobs(film(), 24, tmp_path), [0], 90, 160, "preview")
    from mfs_core import menu
    assert not menu.blender_here() and menu.sample("diorama", 360).shape == (640, 360, 3) and menu.sample("diorama", 560).shape == (315, 560, 3)


# --- the pictures -------------------------------------------------------------------------------------

@needs_blender
@pytest.mark.slow
def test_blender_draws_every_place_and_what_is_made_stays(tmp_path, monkeypatch):
    monkeypatch.setitem(S.QUALITY, "preview", (6, .2))
    L = film(product="b", mark="b")
    px = np.zeros((300, 300, 4), np.uint8); cv2.circle(px, (150, 150), 120, (40, 200, 40, 255), -1); cv2.imwrite(str(tmp_path / "b.png"), px)
    files = {"b": str(tmp_path / "b.png")}
    J = S.jobs(L, 24, tmp_path / "w", files)
    want = [0, 40, 70, 120, 160, 210, 251]  # shop, street, present, studio, screen .. and the shop again
    assert S.shoot(J, want, 90, 160, "preview") == len(want) and S.shoot(J, want, 90, 160, "preview") == 0
    pics = [S.picture(L, f, 24, 90, 160, tmp_path / "w", files) for f in want]
    assert all(p.shape == (160, 90, 3) and p.std() > 12 for p in pics)
    for a, b in zip(pics[:5], pics[1:]):
        assert np.abs(a.astype(int) - b).mean() > 12
    soft = [cv2.GaussianBlur(p.astype(np.float32), (0, 0), 3)[60:] for p in pics]  # so few rays leave grain
    far = [np.abs(soft[0] - q).mean() for q in soft]
    assert far[-1] < 14 < 25 < min(far[1:-1]), far  # the end is the beginning, but for the word that falls in and what the telephone shows
    assert S.picture(L, 40, 24, 60, 106, tmp_path / "w", files).shape == (106, 60, 3) and S.shoot(J, want, 60, 106, "preview") == 0  # a smaller picture is made from a larger one
    M = copy.deepcopy(L)  # another word: only its own leg is made again
    M["words"][-1]["text"] = "نبدي"
    K = S.jobs(M, 24, tmp_path / "w", files)
    assert [a["folder"] == b["folder"] for a, b in zip(J, K)][:1] == [True] and not all(a["folder"] == b["folder"] for a, b in zip(J, K))


@needs_blender
@pytest.mark.slow
def test_the_renderer_and_the_voice(tmp_path, monkeypatch):
    monkeypatch.setitem(S.QUALITY, "preview", (4, .3))
    p, a = recording(tmp_path, spoken("ليش غالي؟"))
    tl, _ = direct(p, a, diorama={"loop": False})
    r = Renderer(p, tl, 90)
    f = int(best_moment(tl) * 30)
    x = r.scene(r.scenes[0], f)
    assert x.shape == (160, 90, 3) and .02 < x.mean() < .9 and list(p.path("work", "diorama").glob("*/90/*.jpg"))
