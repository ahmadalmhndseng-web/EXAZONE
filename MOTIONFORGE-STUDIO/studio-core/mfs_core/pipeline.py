"""The stages, in order. Each can be run again; none skips the human decision."""
from mfs_footage.analyze import analyze as analyze_source
from mfs_footage.analyze import working_copy
from mfs_project import bundle
from mfs_project.project import Project
from mfs_qc import checks
from mfs_render import render as R
from mfs_review import review
from mfs_timeline import timeline as T

from . import jsonio
from .errors import StudioError


def quiet(_):
    pass


def from_voice(p, voice, clips, say=quiet):
    """Start a project from a recorded voice, with clips to lie under it or without any footage."""
    from mfs_footage import speech, voice_over

    from .director import ASPECT
    from .media import read_audio
    aspect = p.data["brief"].get("aspect", "9:16")
    if aspect not in ASPECT:
        raise StudioError(f"Unknown aspect '{aspect}'. Available: {', '.join(ASPECT)}")

    def plate(files, sound, out):
        words = []
        if files:
            say("listening for the pauses, so that the clips change between words")
            c = p.config["speech"]
            words = speech.transcribe(read_audio(sound, speech.SR, mono=True), c["model"], c["aligner"], p.data["brief"].get("language", c["language"]))["words"]
        return voice_over.plate(files, sound, out, words, ASPECT[aspect], p.fps)
    p.add_voice(voice, clips, plate)
    if clips:
        p.data["brief"].setdefault("pauses", "keep")  # a cut in the voice would be a jump in the clip under it
        p.save()


def character(p, name, picture, mouth, eyes, sad=False, white=False):
    """Add a drawn character that speaks. Returns the figure to put into the brief."""
    import tempfile
    from pathlib import Path

    import cv2

    from mfs_motion import speaker
    im = cv2.imread(str(picture), cv2.IMREAD_UNCHANGED)
    if im is None or im.ndim != 3 or im.shape[2] != 4:
        raise StudioError(f"{picture} is no picture with a transparent background: mfs cutout makes one")
    names = {}
    with tempfile.TemporaryDirectory(dir=p.path("work")) as d:
        for part, pics in zip(("frames", "blink"), speaker.faces(speaker.whiter(im) if white else im, mouth, eyes, sad)):
            names[part] = [f"{name}-{part[0]}{i}" for i in range(len(pics))]
            for n, px in zip(names[part], pics):
                f = Path(d) / f"{n}.png"
                cv2.imwrite(str(f), px)
                p.add_asset(n, f)
    return {"asset": names["frames"][0], **names, "act": "ache" if sad else "talk"}


def analyze(p, say=quiet):
    if not p.data["sources"]:
        raise StudioError("Add footage first: mfs add <project> <video>")
    p.verify_sources()
    out = [analyze_source(p, s["id"], say) for s in p.data["sources"]]
    p.advance("analyzed", f"{len(out)} sources")
    return out


def _analyses(p, say):
    files = [p.path("analysis", f"{s['id']}.json") for s in p.data["sources"]]
    if not files or not all(f.exists() for f in files):
        analyze(p, say)
    return [jsonio.load(f) for f in files]


def style_menu(p, which=None, say=quiet):
    """All styles on this footage in one picture. The timeline and the brief stay as they are."""
    from . import menu
    if p.blank:
        raise StudioError("There is no footage to show the styles on. A film from a voice alone is made in style 14 (brand_motion), 15 (app_pop), 18 (world), 20 (app3d), 21 (poem), 22 (magazine), 23 (journey), 24 (diorama), 25 (tower) or 27 (tale): mfs edit, in style 29 (reel): mfs reel, in style 30 (clippings): mfs clippings, in style 31 (depth): mfs depth, in style 32 (room): mfs room, in style 33 (neon): mfs neon, in style 34 (glass): mfs glass, or in style 35 (rope): mfs rope")
    _analyses(p, say)
    out = p.path("renders", "styles.jpg")
    return out, menu.make(p, out, which, say)


def screen(p, say=quiet):
    """Hand the tidied speech to the screen tool (style 26)."""
    from . import screen as S
    return S.hand_over(p, _analyses(p, say), say)


def reel(p, say=quiet):
    """Hand the speech, the pictures and a first draft to the reel tool (style 29)."""
    from . import reel as R29
    return R29.hand_over(p, _analyses(p, say), say)


def clippings(p, say=quiet):
    """The same for the clippings tool (style 30)."""
    from . import clippings as C30
    return C30.hand_over(p, _analyses(p, say), say)


def depth(p, say=quiet):
    """The same for the depth tool (style 31)."""
    from . import depth as D31
    return D31.hand_over(p, _analyses(p, say), say)


def room(p, say=quiet):
    """The same for the room tool (style 32), with the speaker if there is footage."""
    from . import room as R32
    return R32.hand_over(p, _analyses(p, say), say)


def neon(p, say=quiet):
    """The same for the neon tool (style 33)."""
    from . import neon as N33
    return N33.hand_over(p, _analyses(p, say), say)


def glass(p, say=quiet):
    """The same for the glass tool (style 34)."""
    from . import glass as G34
    return G34.hand_over(p, _analyses(p, say), say)


def edit(p, say=quiet):
    """Run the auto-director. Replaces the timeline; the old one stays in the undo history."""
    from .director import direct
    tl, notes = direct(p, _analyses(p, say), say)
    b = p.data["brief"] or {}
    if tl["segments"] and tl["style"] not in ("poem", "journey", "tower") and not b.get("order") and b.get("pauses") != "keep" and any(a["speech"]["words"] for a in _analyses(p, say)):
        notes.append("What is said is in the order it was filmed, with every repetition: mfs tidy puts it in order")
    if titles := (p.data["brief"] or {}).get("clean"):  # titles burned into the footage, to be taken off
        tl["layers"][0]["clean"] = titles
    T.Document(p).save(tl, "automatic edit")
    p.advance("edited", tl["style"])
    return tl, notes


def change(p, fn, note):
    """Apply one manual edit to the timeline."""
    d = T.Document(p)
    if d.save(fn(d.load()), note):
        p.advance("edited", note)
        return True
    return False


def preview(p, say=quiet):
    """Render, check and open a review round."""
    tl = T.Document(p).load()
    out = p.path("renders", "preview.mp4")
    R.render(p, tl, out, say=say)
    say("checking")
    report = checks.run(p, tl, out)
    sheet = p.path("renders", "frames.jpg")
    R.contact_sheet(p, tl, sheet)
    return review.open_round(p, tl, out, sheet, report), report


def export(p, package=True, say=quiet, size="hd"):
    """Final MP4, `hd` or `4k`, and layered package. Needs an approval of exactly this timeline."""
    tl = T.Document(p).load()
    ok = review.require_approval(p, tl)
    p.verify_sources()
    out = p.path("renders", f"{p.root.name}-final.mp4")
    facts = R.render(p, tl, out, final=True, say=say, size=size)
    say("checking")
    report = checks.run(p, tl, out, final=True, width=R.final_width(tl["canvas"], size))
    jsonio.save(p.path("renders", "final-report.json"), report)
    if not report["ok"]:
        raise StudioError("The final failed quality control: " + "; ".join(i["message"] for i in report["items"] if i["level"] == "fail"))
    if package:
        facts["package"] = R.export_package(p, tl, say)
        p.verify_sources()
    p.advance("exported", f"approved by {ok['reviewer']}")
    return facts, report


def save(p, out=None):
    """The whole project in one small file, to go on with it later: see open_saved."""
    return bundle.pack(p, out or p.path("renders", f"{p.root.name}.mfs"))


def open_saved(file, root, say=quiet):
    """Open a file written by save. The footage is made ready again; edits, cut-outs and approvals are as they were."""
    return bundle.unpack(file, root, lambda p, ident: working_copy(p, ident, say))


def rope(p, say=quiet):
    """The same for the rope tool (style 35)."""
    from . import rope as R35
    return R35.hand_over(p, _analyses(p, say), say)


__all__ = ["Project", "analyze", "style_menu", "screen", "reel", "clippings", "depth", "room", "neon", "glass", "rope", "edit", "change", "preview", "export", "save", "open_saved"]
