"""Human review: a page to watch and check, and a record of decisions tied to the exact timeline they were made on."""
import html
import shutil

from mfs_core import jsonio
from mfs_core.errors import ApprovalRequired, StudioError
from mfs_project.project import now
from mfs_timeline import timeline as T

NOT_A_PERSON = {"claude", "ai", "assistant", "auto", "automatic", "bot", "agent", "system", "pipeline", "mfs"}


def _decisions(project):
    p = project.path("approvals.json")
    return jsonio.load(p) if p.exists() else []


def latest(project):
    rounds = sorted(project.path("review").glob("round-*"))
    return rounds[-1] if rounds else None


def open_round(project, tl, preview, sheet, report):
    n = len(list(project.path("review").glob("round-*"))) + 1
    d = project.path("review", f"round-{n:02d}")
    d.mkdir(parents=True)
    shutil.copyfile(preview, d / "preview.mp4")
    shutil.copyfile(sheet, d / "frames.jpg")
    jsonio.save(d / "report.json", report)
    jsonio.save(d / "timeline.json", tl)
    (d / "index.html").write_text(_page(project, tl, report, n), encoding="utf-8")
    project.advance("in_review", f"round {n}")
    return d


def _record(project, decision, reviewer, text):
    if project.state not in ("in_review", "changes_requested", "approved"):
        raise StudioError("There is nothing to decide on. Run: mfs preview <project>")
    if not reviewer.strip() or reviewer.strip().lower() in NOT_A_PERSON:
        raise StudioError("A review decision needs the name of the person who made it")
    if not text.strip():
        raise StudioError("Record what the reviewer said, in their own words")
    d = latest(project)
    seen = jsonio.load(d / "report.json")
    entry = {"at": now(), "round": d.name, "decision": decision, "reviewer": reviewer.strip(), "statement": text.strip(), "timeline_hash": seen["timeline_hash"]}
    jsonio.save(project.path("approvals.json"), [*_decisions(project), entry])
    return entry


def approve(project, reviewer, statement):
    """Approve what was shown in the latest round. Refused if the timeline has moved on since, or a check failed."""
    d = latest(project)
    if d:
        seen = jsonio.load(d / "report.json")
        if seen["timeline_hash"] != T.content_hash(T.Document(project).load()):
            raise StudioError("The timeline was edited after this preview was made. Render a new preview and review that")
        if not seen["ok"]:
            raise StudioError("Quality control failed: " + "; ".join(i["message"] for i in seen["items"] if i["level"] == "fail"))
    e = _record(project, "approved", reviewer, statement)
    project.advance("approved", f"by {e['reviewer']}")
    return e


def request_changes(project, reviewer, notes):
    e = _record(project, "changes_requested", reviewer, notes)
    project.advance("changes_requested", notes)
    return e


def require_approval(project, tl):
    """The latest decision about exactly this timeline must be an approval."""
    h = T.content_hash(tl)
    mine = [d for d in _decisions(project) if d["timeline_hash"] == h]
    if not mine:
        raise ApprovalRequired("This version has not been approved by a person. Any edit after an approval needs a new review")
    if mine[-1]["decision"] != "approved":
        raise ApprovalRequired(f"{mine[-1]['reviewer']} asked for changes to this version: {mine[-1]['statement']}")
    return mine[-1]


def _page(project, tl, report, n):
    e, behind = html.escape, set(T.behind(tl))
    rows = ""
    for x in reversed(tl["layers"]):
        if x["type"] == "video":
            when, what = "whole video", "footage"
        elif x["type"] == "subject":
            when, what = "whole video", "the person, cut out"
        else:
            when = f"{x['start']:.1f} to {x['end']:.1f}s"
            what = x.get("text") or x.get("headline") or x.get("title") or x["type"].replace("_", " ")
        place = "behind the person" if x["id"] in behind else ""
        rows += f"<tr><td><code>{e(x['id'])}</code></td><td dir=auto>{e(str(what))}</td><td>{when}</td><td>{place}</td></tr>"
    checks = "".join(f"<li class={i['level']}><b>{e(i['check'])}</b> <span dir=auto>{e(i['message'])}</span></li>" for i in report["items"])
    history = "".join(f"<li><b>{e(d['reviewer'])}</b> {d['decision'].replace('_', ' ')} ({e(d['round'])}): <span dir=auto>{e(d['statement'])}</span></li>" for d in _decisions(project))
    return f"""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>{e(project.data['name'])}, review round {n}</title>
<style>
:root{{color-scheme:dark}}body{{margin:0;background:#15171b;color:#e9eaec;font:16px/1.5 system-ui,sans-serif}}
main{{max-width:1180px;margin:auto;padding:24px;display:grid;grid-template-columns:minmax(260px,380px) 1fr;gap:32px}}
@media(max-width:800px){{main{{grid-template-columns:1fr}}}}
video,img{{width:100%;border-radius:8px;background:#000}}h1{{font-size:24px;margin:0 0 4px}}h2{{font-size:17px;margin:28px 0 8px}}
table{{width:100%;border-collapse:collapse;font-size:14px}}td{{padding:6px 8px;border-top:1px solid #2c3036;vertical-align:top}}
ul{{list-style:none;padding:0;margin:0}}li{{padding:5px 0 5px 14px;border-left:4px solid #3fa66a;margin:4px 0}}
li.warn{{border-color:#d9a233}}li.fail{{border-color:#e0524d}}code{{color:#9ec5ff}}.wide{{grid-column:1/-1}}p{{margin:4px 0;color:#b9bdc4}}
</style>
<main><section><video src=preview.mp4 controls playsinline></video></section>
<section><h1 dir=auto>{e(project.data['name'])}</h1><p>Review round {n}. Style: {e(tl['style'])}. {T.seconds(tl):.1f} seconds, {len(tl['segments'])} cuts.</p>
<h2>Checks</h2><ul>{checks}</ul>{'<h2>Earlier decisions</h2><ul>' + history + '</ul>' if history else ''}
<h2>Your decision</h2><p>Tell Claude Code either “approved” or what to change, for example “move hero-2 in front” or “make the captions bigger”. Nothing is exported until you approve.</p></section>
<section class=wide><h2>Frames</h2><img src=frames.jpg alt="Frames from the video"><h2>Layers, front to back</h2><table>{rows}</table></section></main></html>"""
