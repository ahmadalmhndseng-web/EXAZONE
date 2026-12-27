"""The stages, in order. Each can be run again; none skips the human decision."""
from mfs_footage.analyze import analyze as analyze_source
from mfs_project.project import Project
from mfs_qc import checks
from mfs_render import render as R
from mfs_review import review
from mfs_timeline import timeline as T

from . import jsonio
from .errors import StudioError


def quiet(_):
    pass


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
    _analyses(p, say)
    out = p.path("renders", "styles.jpg")
    return out, menu.make(p, out, which, say)


def edit(p, say=quiet):
    """Run the auto-director. Replaces the timeline; the old one stays in the undo history."""
    from .director import direct
    tl, notes = direct(p, _analyses(p, say), say)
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


def export(p, package=True, say=quiet):
    """Final MP4 and layered package. Needs an approval of exactly this timeline."""
    tl = T.Document(p).load()
    ok = review.require_approval(p, tl)
    p.verify_sources()
    out = p.path("renders", f"{p.root.name}-final.mp4")
    facts = R.render(p, tl, out, final=True, say=say)
    say("checking")
    report = checks.run(p, tl, out, final=True)
    jsonio.save(p.path("renders", "final-report.json"), report)
    if not report["ok"]:
        raise StudioError("The final failed quality control: " + "; ".join(i["message"] for i in report["items"] if i["level"] == "fail"))
    if package:
        facts["package"] = R.export_package(p, tl, say)
        p.verify_sources()
    p.advance("exported", f"approved by {ok['reviewer']}")
    return facts, report


__all__ = ["Project", "analyze", "style_menu", "edit", "change", "preview", "export"]
