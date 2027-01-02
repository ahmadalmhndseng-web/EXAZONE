"""The numbered picture of styles that a person chooses from before the editing starts."""
import cv2
import pytest

from mfs_core import cli, menu, pipeline
from mfs_core.director import styles
from mfs_core.errors import StudioError


def test_every_style_has_its_own_lasting_number():
    rows = menu.numbered()
    assert [r[0] for r in rows] == list(range(1, len(styles()) + 1)) and {r[1] for r in rows} == set(styles())
    assert (rows[0][1], rows[1][1], rows[11][1], rows[12][1], rows[13][1], rows[14][1], rows[15][1], rows[16][1], rows[17][1], rows[18][1], rows[19][1], rows[20][1], rows[21][1], rows[22][1], rows[23][1], rows[24][1], rows[25][1], rows[26][1], rows[27][1], rows[28][1], rows[29][1], rows[30][1], rows[31][1], rows[32][1], rows[33][1], rows[34][1], rows[35][1], rows[36][1], rows[37][1]) == ("scene", "viral", "retro", "collage", "brand_motion", "app_pop", "space", "agency", "world", "halftone", "app3d", "poem", "magazine", "journey", "diorama", "tower", "screen", "tale", "duo", "reel", "clippings", "depth", "room", "neon", "glass", "rope", "door", "oldbook", "pageburst")


def test_styles_are_picked_by_number_or_name():
    assert [r[1] for r in menu.pick("4, viral")] == ["neon_tech", "viral"]
    for wrong in ("0", "99", "blue"):
        with pytest.raises(StudioError):
            menu.pick(wrong)


def test_the_moment_shown_has_the_most_big_type():
    tl = {"duration_frames": 150, "canvas": {"fps": 30}, "layers": [
        {"id": "hero-1", "start": 0.2, "end": 3.0}, {"id": "hero-2", "start": 1.5, "end": 3.0}, {"id": "hero-3", "start": 3.5, "end": 4.5}]}
    assert menu.best_moment(tl) == pytest.approx(2.6)
    assert 0 < menu.best_moment({**tl, "layers": [{"id": "captions", "start": 0, "end": 5}]}) < 5


@pytest.mark.slow
def test_menu_shows_the_footage_in_each_style_and_changes_nothing(tmp_path, capsys):
    import e2e
    p = e2e.fresh(tmp_path, headline="سر|التسويق", style="minimal")
    pipeline.edit(p)
    before = {f: p.path(f).read_bytes() for f in ("project.json", "timeline.json")}
    assert cli.main(["menu", str(p.root), "--only", "1,2,13"]) == 0
    e2e.keep_mattes(p)
    assert "2. viral" in capsys.readouterr().out
    assert before == {f: p.path(f).read_bytes() for f in before}
    pic = cv2.imread(str(p.path("renders", "styles.jpg")))
    assert pic.shape[1] == 3 * 384 + 24
    a, b, c = (pic[24:660, 1176 - 384 * (i + 1):1176 - 384 * (i + 1) + 360].astype(float) for i in range(3))
    assert min(abs(a - b).mean(), abs(b - c).mean(), abs(a - c).mean()) > 5
