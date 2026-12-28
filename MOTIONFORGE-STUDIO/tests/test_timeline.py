import xml.etree.ElementTree as ET

import pytest

import media as M
from mfs_core import jsonio
from mfs_core.errors import StudioError
from mfs_project.project import Project
from mfs_timeline import timeline as T
from mfs_timeline import xmeml


FR = {"crop": [100, 100], "frame_keys": [[0, 50, 50]]}


def sample():
    tl = T.new(1080, 1920, 30, "viral")
    tl["segments"] = [{"source": "s1", "in": 0, "out": 60, "start": 0, **FR}, {"source": "s1", "in": 90, "out": 120, "start": 60, **FR}]
    tl["duration_frames"] = 90
    txt = {"type": "text", "text": "x", "font": "cairo:900", "size": 100, "x": 540, "y": 500, "start": 0, "end": 2}
    tl["layers"] = [{"id": "footage", "type": "video"}, {"id": "person", "type": "subject"}, {**txt, "id": "a"}, {**txt, "id": "b"}]
    return tl


def test_moving_text_behind_the_person_is_a_reorder():
    tl = T.validate(sample())
    assert T.behind(tl) == []
    t2 = T.reorder(tl, "b", "behind-subject")
    assert [x["id"] for x in t2["layers"]] == ["footage", "b", "person", "a"] and T.behind(t2) == ["b"]
    assert [x["id"] for x in tl["layers"]] == ["footage", "person", "a", "b"]  # the input is untouched
    assert T.behind(T.reorder(t2, "b", "front")) == []
    assert [x["id"] for x in T.reorder(tl, "b", "below", "a")["layers"]] == ["footage", "person", "b", "a"]
    with pytest.raises(StudioError):
        T.reorder(tl, "person", "front")


@pytest.mark.parametrize("change,message", [
    (lambda t: t["segments"][1].update(start=50), "back to back"),
    (lambda t: t["segments"][1].update(out=500), "past the end"),
    (lambda t: t["layers"][2].update(end=9), "outside"),
    (lambda t: t["layers"][2].pop("font"), "missing font"),
    (lambda t: t["layers"][2].update(type="hologram"), "unknown type"),
    (lambda t: t["layers"][2].update(id="b"), "unique"),
    (lambda t: t["layers"].insert(0, t["layers"].pop()), "first layer"),
    (lambda t: t["audio"]["sfx"].append({"t": 99, "name": "pop"}), "outside the video"),
])
def test_broken_timelines_are_refused_with_a_reason(change, message):
    tl = sample()
    change(tl)
    with pytest.raises(StudioError, match=message):
        T.validate(tl, {"s1": 200}, set())


def test_an_end_rounded_to_the_millisecond_is_inside():
    tl = sample()
    tl["duration_frames"], tl["segments"][1]["out"] = 71, 101
    tl["layers"][2].update(start=1.0, end=2.367)  # 71 frames are 2.36667 s
    T.validate(tl)


def test_edit_save_undo(tmp_path):
    p = Project.create(tmp_path / "p")
    p.data["sources"].append({"id": "s1"})
    jsonio.save(p.path("analysis", "s1.json"), {"info": {"frames": 200}})
    d = T.Document(p)
    tl = sample()
    assert d.save(tl)
    h = T.content_hash(tl)
    t2 = T.set_value(tl, "a", "stroke.color", "#ff0000")
    assert t2["layers"][2]["stroke"] == {"color": "#ff0000"} and T.content_hash(t2) != h
    assert d.save(t2, "red") and not d.save(t2)
    d.undo()
    assert T.content_hash(d.load()) == h
    with pytest.raises(StudioError, match="Nothing to undo"):
        d.undo()
    with pytest.raises(StudioError):
        T.set_value(tl, "a", "type", "video")
    with pytest.raises(StudioError):
        T.set_value(tl, "nope", "x", 1)
    with pytest.raises(StudioError, match="missing"):
        d.save(T.set_value(tl, "a", "font", None))


def test_xml_export_lists_layers_bottom_to_top(tmp_path):
    f = tmp_path / "t.xml"
    xmeml.export("My video", {"w": 1080, "h": 1920, "fps": 30}, 90,
                 [("plate", "layers/01_plate.mov", 0, 90), ("نص خلفي", "layers/02 نص.mov", 15, 60)], [("voice", "audio/voice.wav")], f)
    r = ET.parse(f).getroot()
    tracks = r.findall(".//video/track")
    assert [t.find("clipitem/name").text for t in tracks] == ["plate", "نص خلفي"]
    c = tracks[1].find("clipitem")
    assert (c.find("start").text, c.find("end").text, c.find("out").text) == ("15", "60", "45")
    assert " " not in c.find("file/pathurl").text
    assert len(r.findall(".//audio/track")) == 2
