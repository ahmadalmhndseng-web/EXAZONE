"""mfs: the MotionForge Studio command line."""
import argparse
import json
import sys
import time

from . import jsonio, models, paths
from .errors import StudioError


def _value(text):
    """Numbers, lists and true/false are read as JSON; anything else is text."""
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return text


def _numbers(text):
    v = [float(x) for x in text.split(",")]
    if len(v) != 3:
        raise StudioError(f"Three numbers are needed, not '{text}'")
    return v


def _show(report):
    mark = {"pass": "ok  ", "warn": "WARN", "fail": "FAIL"}
    for i in report["items"]:
        print(f"  {mark[i['level']]} {i['check']}: " + (f"{i['t']:.2f}s  " if "t" in i else "") + i["message"])


def _brief(p, a):
    from . import menu
    b = p.data["brief"]
    if a.brief:
        b.update(jsonio.load(a.brief))
    for k in ("style", "aspect", "headline", "language", "name", "role", "badge", "music", "behind", "place", "colors", "brand", "footer"):
        if (v := getattr(a, k)) is not None:
            b[k] = menu.pick(v)[0][1] if k == "style" and v.isdigit() else v
    if a.keywords:
        b["keywords"] = [k.strip() for k in a.keywords.split(",") if k.strip()]
    if a.max_duration:
        b["max_duration"] = a.max_duration
    cta = {k: v for k, v in (("headline", a.cta), ("button", a.cta_button), ("handle", a.cta_handle)) if v}
    if cta:
        b["cta"] = {**(b.get("cta") or {}), **cta}
    p.save()


def main(argv=None):
    ap = argparse.ArgumentParser(prog="mfs", description="MotionForge Studio: automatic editing with human review")
    sub = ap.add_subparsers(dest="cmd", required=True)
    cmd = lambda n, h: sub.add_parser(n, help=h, description=h)
    c = cmd("setup", "Download and verify the models")
    c.add_argument("--blender", action="store_true", help="also install Blender, which draws style 24 (about 430 MB)")
    cmd("doctor", "Check that everything the studio needs is present")
    cmd("styles", "List the editing styles")
    c = cmd("study", "Take a reference video apart: every frame laid out, shots, transitions, camera, colours, words, sound")
    c.add_argument("video")
    c.add_argument("folder", help="where to write the result")
    c.add_argument("--language", default="auto")
    c = cmd("new", "Create a project from one or more videos")
    c.add_argument("project")
    c.add_argument("videos", nargs="*")
    c.add_argument("--voice", help="a recorded voice as the base: the videos lie under it, without their own sound; with no video the film is made of type, pictures and drawings")
    c.add_argument("--post", action="store_true", help="a project for thumbnails and carousels only, without a film")
    briefed = [c]
    c = cmd("add", "Add a video, or an asset such as music or a logo")
    c.add_argument("project")
    c.add_argument("file")
    c.add_argument("--as", dest="role", help="asset name: music, logo, or your own")
    for n, h in (("analyze", "Study the footage again"), ("status", "Show where the project stands"), ("layers", "List the layers, front to back"),
                 ("preview", "Render a preview, check it and open a review round"), ("undo", "Undo the last timeline change")):
        cmd(n, h).add_argument("project")
    c = cmd("check", "Look at the finished film once more before it is sent: voice and words in time, spelling, transitions, numbers nobody gave, music over the voice")
    c.add_argument("project")
    c.add_argument("--video", help="another MP4 than the newest preview")
    c = cmd("menu", "Show every style on this footage in one numbered picture, before any editing")
    c.add_argument("project")
    c.add_argument("--only", help="some styles, by number or name: 1,4,viral")
    briefed.append(c)
    cmd("screen", "Style 26: hand the tidied speech to the screen tool, as one clip with the second of every word").add_argument("project")
    c = cmd("reel", "Style 29: hand the speech, the pictures and a first draft of the film to the reel tool")
    c.add_argument("project")
    briefed.append(c)
    c = cmd("clippings", "Style 30: hand the speech, the pictures and a first draft of the film to the clippings tool")
    c.add_argument("project")
    briefed.append(c)
    c = cmd("depth", "Style 31: hand the speech, the pictures and a first draft of the film to the depth tool")
    c.add_argument("project")
    briefed.append(c)
    c = cmd("room", "Style 32: hand the speech, the speaker with the mask, the pictures and a first draft of the film to the room tool")
    c.add_argument("project")
    briefed.append(c)
    c = cmd("neon", "Style 33: hand the speech, the speaker with the mask, the pictures, music and a first draft of the film to the neon tool")
    c.add_argument("project")
    briefed.append(c)
    c = cmd("oldbook", "Style 37: hand the speech, the pictures and a first plan of the film to the paper collage kit")
    c.add_argument("project")
    briefed.append(c)
    c = cmd("pageburst", "Style 38: hand the works, the logo and the music of a page to the engine, with a first plan of the film on its beats")
    c.add_argument("project")
    c.add_argument("--library", help="folder with the library's music, for a film without a song of its own")
    briefed.append(c)
    c = cmd("door", "Style 36: hand the speech, the pictures and a first plan of the film to the tool of the two worlds")
    c.add_argument("project")
    briefed.append(c)
    c = cmd("rope", "Style 35: hand the speech, the pictures, music and a first draft of the film to the rope tool")
    c.add_argument("project")
    briefed.append(c)
    c = cmd("glass", "Style 34: hand the speech, the speaker with the mask, the pictures, music and a first draft of the film to the glass tool")
    c.add_argument("project")
    briefed.append(c)
    c = cmd("edit", "Build the timeline automatically (keeps the old one in the undo history)")
    c.add_argument("project")
    briefed.append(c)
    for c in briefed:
        for o in ("style", "aspect", "headline", "keywords", "language", "name", "role", "badge", "cta", "cta-button", "cta-handle", "music", "place", "colors", "brand", "footer"):
            c.add_argument(f"--{o}")
        c.add_argument("--behind", choices=["overlap", "clear"], help="type behind the person: partly covered, or fully separate")
        c.add_argument("--max-duration", type=float)
        c.add_argument("--brief", help="JSON file with any of these")
    c = cmd("cutout", "Cut a picture out of a plain green ground: mfs cutout tooth.jpg tooth.png")
    c.add_argument("picture")
    c.add_argument("out")
    c.add_argument("--several", action="store_true", help="many small or see-through things instead of one figure")
    c = cmd("character", "Make a drawn character speak and blink: adds its pictures to a project and prints the figure for the brief")
    c.add_argument("project")
    c.add_argument("name")
    c.add_argument("picture", help="cut-out PNG of a drawing")
    c.add_argument("--mouth", required=True, help="x,y,half width in pixels of the picture")
    c.add_argument("--eyes", required=True, help="x,y,radius:x,y,radius")
    c.add_argument("--sad", action="store_true")
    c.add_argument("--white", action="store_true", help="a clean, white version of it")
    c = cmd("transcript", "Print the words, or load them corrected: mfs transcript P --load words.txt")
    c.add_argument("project")
    c.add_argument("--load", help="corrected text in the printed format; 256GB{the words as spoken} shows 256GB")
    c.add_argument("--script", help="text file with exactly what was read: used in place of what was recognised")
    c = cmd("tidy", "Put what is said in order: prints a plan without silences and repetitions, with the best sentence first; load it once it reads well")
    c.add_argument("project")
    c.add_argument("--load", help="the plan, changed where needed")
    c.add_argument("--off", action="store_true", help="back to the order it was filmed in")
    c = cmd("set", "Change one setting: mfs set P hero-1 text 'new words'   mfs set P audio music.gain_db -12")
    for a in ("project", "target", "path", "value"):
        c.add_argument(a)
    c = cmd("move", "Restack a layer")
    c.add_argument("project")
    c.add_argument("layer")
    c.add_argument("where", choices=["front", "behind-subject", "above", "below"])
    c.add_argument("other", nargs="?")
    c = cmd("add-layer", "Add a layer given as JSON")
    c.add_argument("project")
    c.add_argument("json")
    c.add_argument("--behind-subject", action="store_true")
    c = cmd("effect", "Put an insert on a spoken word: a ring of pictures around the person, black and white prints, a grid of pictures, a map card, a picture inside a word, or a proof: a real screenshot with a highlighter over the line that counts")
    c.add_argument("project")
    c.add_argument("kind", choices=["ring", "prints", "grid", "map", "word", "proof", "remove"])
    c.add_argument("--word", help="the word or phrase it lands on, as it is said")
    c.add_argument("--nth", type=int, default=1, help="which time, when the word is said more than once")
    c.add_argument("--at", type=float, help="a second of the film, in place of --word")
    c.add_argument("--for", dest="seconds", type=float, help="how long it stays")
    c.add_argument("--pictures", nargs="+", default=[], metavar="FILE", help="pictures or clips: ring 1 to 10, prints 1 to 4, grid 2 to 5, word one (none: marble), map none, or a map of your own, proof the screenshot")
    c.add_argument("--text", help="map: the name of the place; word: what it reads, if not the spoken word")
    c.add_argument("--sub", help="map: a small line under the name, such as the country")
    c.add_argument("--labels", nargs="+", default=[], help="grid: a short label for each picture")
    c.add_argument("--water", choices=["none", "river", "sea"], help="map: what is really there")
    c.add_argument("--look", choices=["night", "day", "sand"], help="map: its colours")
    c.add_argument("--colour", nargs="+", help="map: the pin; word: two or more colours of the marble")
    c.add_argument("--mark", nargs="+", default=[], metavar="X,Y,W,H", help="proof: the lines to mark, as parts of the picture from 0 to 1, such as .08,.42,.80,.07")
    c.add_argument("--hide", nargs="+", default=[], metavar="X,Y,W,H", help="proof: names, faces and numbers that nobody should read")
    c.add_argument("--silent", action="store_true", help="without its sounds")
    c.add_argument("--id", help="remove: which one")
    c = cmd("remove-layer", "Remove a layer")
    c.add_argument("project")
    c.add_argument("layer")
    for n, h, w in (("approve", "Record a person's approval of the latest preview", "--said"), ("changes", "Record a person's change request", "--said")):
        c = cmd(n, h)
        c.add_argument("project")
        c.add_argument("--reviewer", required=True, help="name of the person who decided")
        c.add_argument(w, required=True, help="what they said, in their own words")
    c = cmd("export", "Render the approved version: final MP4 and editable package")
    c.add_argument("project")
    c.add_argument("--no-package", action="store_true")
    c.add_argument("--size", choices=["4k", "hd"], help="4k: short side 2160 (default, set by final_size in config/studio.json); hd: the film's own size, faster and a smaller file")
    c = cmd("social", "Thumbnails and a carousel, as posts of their own or for a finished film: prints what there is, and draws a written plan with --load")
    c.add_argument("project")
    c.add_argument("--load", help="the plan (JSON), with its words written")
    c.add_argument("--only", choices=["thumbnails", "carousel"])
    c = cmd("save", "Put the whole project into one small file, to go on with it later")
    c.add_argument("project")
    c.add_argument("--to", help="where to write it (default: renders/<project>.mfs)")
    c = cmd("open", "Open a project file written by mfs save in a new folder")
    c.add_argument("file")
    c.add_argument("project")
    a = ap.parse_args(argv)
    try:
        return _run(a)
    except (StudioError, ValueError, FileNotFoundError) as e:
        print(f"mfs: {e}", file=sys.stderr)
        return 1


def _run(a):
    t0 = time.time()
    say = lambda m: print(f"[{time.time() - t0:5.0f}s] {m}", flush=True)
    if a.cmd == "setup":
        for n, m in models.REGISTRY.items():
            if n != "whisper-base" and not m.get("later"):
                had = models.is_installed(n)
                models.get(n)
                print(f"{n}: {'present' if had else 'installed'} ({m['use']}, {m['license']})")
        if a.blender:
            from . import blender
            print(f"blender {blender.install(say)}: installed, a program of its own (3D sets of style 24, GPL-3.0)")
        return 0
    if a.cmd == "doctor":
        return _doctor()
    if a.cmd == "styles":
        from . import menu
        for i, n, s in menu.numbered():
            print(f"{i:2} {n:12} {s['label_ar']}  {s['description']}")
        return 0
    if a.cmd == "cutout":
        import cv2

        from mfs_roto.ground import cutout
        im = cv2.imread(a.picture)
        if im is None:
            raise StudioError(f"Cannot read the picture {a.picture}")
        px = cutout(im, a.several)
        cv2.imwrite(a.out, px)
        print(f"{a.out}: {px.shape[1]}x{px.shape[0]}, transparent background")
        return 0
    if a.cmd == "study":
        from pathlib import Path

        from .study import study
        r = study(Path(a.video), Path(a.folder), a.language, say)
        print(f"{r['frames']} frames, {len(r['shots'])} shots, {r['sheets']} sheets: {Path(a.folder) / 'study.md'}")
        return 0
    from mfs_project.project import Project
    from mfs_timeline import timeline as T

    from . import pipeline as P
    if a.cmd == "new":
        if a.post and (a.videos or a.voice):
            raise StudioError("--post makes a project without a film: leave the videos and the voice out")
        if not a.videos and not a.voice and not a.post:
            raise StudioError("Give at least one video, a recorded voice with --voice, or --post for thumbnails and carousels without a film")
        p = Project.create(a.project)
        _brief(p, a)
        if a.post:
            p.data["post"] = True
            p.save()
            print(f"Created {p.root} for posts. Add logo and pictures with mfs add, then: mfs social")
            return 0
        if a.voice:
            P.from_voice(p, a.voice, a.videos, say)
            print(f"Created {p.root} from a voice" + (f" with {len(a.videos)} clip(s) under it." if a.videos else ", without footage.") + " Your originals were copied, not changed.")
            return 0
        for v in a.videos:
            p.add_source(v)
        print(f"Created {p.root} with {len(a.videos)} source file(s). Your originals were copied, not changed.")
        return 0
    if a.cmd == "open":
        p = P.open_saved(a.file, a.project, say)
        print(f"Opened {p.root}: " + ("posts. Go on with mfs social." if p.data.get("post") else f"{p.state}. Go on with mfs layers, set, preview."))
        return 0
    p = Project(a.project)
    doc = T.Document(p)
    if a.cmd == "character":
        print(json.dumps(P.character(p, a.name, a.picture, _numbers(a.mouth), [_numbers(e) for e in a.eyes.split(":")], a.sad, a.white), ensure_ascii=False))
    elif a.cmd == "add":
        if a.role:
            p.add_asset(a.role, a.file)
            print(f"Added {a.role}")
        else:
            print(f"Added source {p.add_source(a.file)}")
    elif a.cmd == "analyze":
        for r in P.analyze(p, say):
            i = r["info"]
            print(f"{r['id']}: {i['width']}x{i['height']}, {i['duration']:.1f}s, {len(r['scan']['cuts'])} shots, face seen {len(r['faces'])} times, {len(r['speech']['words'])} words")
            print(" ".join(w["w"] for w in r["speech"]["words"]))
    elif a.cmd == "transcript":
        from mfs_footage import analyze as A
        if a.script:
            with open(a.script, encoding="utf-8") as f:
                print(f"{A.script(p, f.read())} words of the script timed. Run mfs edit to use them.")
        if a.load:
            with open(a.load, encoding="utf-8") as f:
                print(f"{A.correct(p, f.read())} words timed. Run mfs edit to use them.")
        print(A.transcript(p), end="")
    elif a.cmd == "tidy":
        from . import speech_cut
        if a.off:
            p.data["brief"].pop("order", None)
            p.save()
            print("The speech is back in the order it was filmed in. Run mfs edit to use it.")
        elif a.load:
            with open(a.load, encoding="utf-8") as f:
                said, sec, filmed, doubt = speech_cut.apply(p, f.read())
            print("\n".join(said) + f"\n\n{sec:.0f}s, from {filmed:.0f}s of footage. Run mfs edit to use it.")
            for q in doubt:
                print(f"  !! {q}")
        else:
            print(speech_cut.propose(p), end="")
    elif a.cmd == "menu":
        _brief(p, a)
        out, rows = P.style_menu(p, a.only, say)
        print("\n".join(f"{i}. {n}  {s['label_ar']}" for i, n, s in rows) + f"\nPicture: {out}")
    elif a.cmd == "screen":
        out, notes = P.screen(p, say)
        print("\n".join(notes) + f"\nFolder of the film: {out}")
    elif a.cmd in ("reel", "clippings", "depth", "room", "neon", "glass", "rope", "door", "oldbook"):
        _brief(p, a)
        out, notes = getattr(P, a.cmd)(p, say)
        print("\n".join(notes) + f"\nFolder of the film: {out}")
    elif a.cmd == "pageburst":
        _brief(p, a)
        out, notes = P.pageburst(p, say, a.library)
        print("\n".join(notes) + f"\nFolder of the film: {out}")
    elif a.cmd == "edit":
        _brief(p, a)
        _, notes = P.edit(p, say)
        print("\n".join(notes))
    elif a.cmd == "check":
        rep, sheet = P.check(p, a.video, say)
        _show(rep)
        n = sum(i["level"] != "pass" for i in rep["items"])
        print(f"Checked {rep['film']}: " + (f"{n} to repair or to explain before it is sent." if n else "nothing found. Now watch it yourself."))
        if sheet:
            print(f"Look at the moments: {sheet}")
        return 0 if rep["ok"] else 1
    elif a.cmd == "preview":
        d, rep = P.preview(p, say)
        _show(rep)
        print(f"Review page: {d / 'index.html'}\nVideo: {d / 'preview.mp4'}")
        print("Waiting for a person to approve or ask for changes." if rep["ok"] else "Fix the failures before asking for approval.")
        return 0 if rep["ok"] else 1
    elif a.cmd == "status":
        print(f"{p.data['name']}: {p.state}")
        for e in p.data["log"][-8:]:
            print(f"  {e['at']} {e['state']} {e['note']}")
    elif a.cmd == "layers":
        tl = doc.load()
        behind = set(T.behind(tl))
        for x in reversed(tl["layers"]):
            what = x.get("text") or x.get("headline") or x.get("title") or " / ".join(f"[{i}] {q['text']}" for i, q in enumerate(x.get("words", []))) or ""
            when = f"{x['start']:6.2f}-{x['end']:6.2f}" if "start" in x else " " * 13
            print(f"{x['id']:22} {x['type']:12} {when} {'behind person ' if x['id'] in behind else ''}{'(off) ' if not x.get('enabled', True) else ''}{what}")
    elif a.cmd == "undo":
        left = doc.undo()
        p.advance("edited", "undo")
        print(f"Undone. {left} earlier version(s) left.")
    elif a.cmd in ("set", "move", "add-layer", "remove-layer"):
        fn = {"set": lambda t: T.set_value(t, a.target, a.path, _value(a.value)), "move": lambda t: T.reorder(t, a.layer, a.where, a.other),
              "add-layer": lambda t: T.add_layer(t, json.loads(a.json), a.behind_subject), "remove-layer": lambda t: T.remove_layer(t, a.layer)}[a.cmd]
        note = " ".join(str(v) for k, v in vars(a).items() if k not in ("cmd", "project") and v not in (None, False))[:120]
        print("Changed. Render a new preview to review it." if P.change(p, fn, f"{a.cmd} {note}") else "Nothing to change.")
    elif a.cmd == "effect":
        from . import effects
        if a.kind == "remove":
            if not a.id:
                raise StudioError("Which one? Give --id, such as ring-1")
            P.change(p, effects.remove(a.id), f"effect remove {a.id}")
            print("Taken away, with its sounds.")
        else:
            fn, ident, notes = effects.add(p, a.kind, a.word, a.at, a.nth, a.seconds, a.pictures, a.text, a.sub, a.labels, a.water, a.look, a.colour, not a.silent, effects.areas(a.mark), effects.areas(a.hide))
            P.change(p, fn, f"effect {ident}")
            print("\n".join(notes) + "\nAdded. Render a new preview to review it.")
    elif a.cmd in ("approve", "changes"):
        from mfs_review import review
        e = (review.approve if a.cmd == "approve" else review.request_changes)(p, a.reviewer, a.said)
        print(f"Recorded: {e['decision'].replace('_', ' ')} by {e['reviewer']} ({e['round']})")
    elif a.cmd == "export":
        facts, rep = P.export(p, not a.no_package, say, a.size or p.config["render"]["final_size"])
        _show(rep)
        print(f"Final: {facts['file']}")
        if "package" in facts:
            print(f"Editable package: {p.path('package')} ({len(facts['package']['layers'])} layers)")
    elif a.cmd == "social":
        from . import social
        if not a.load:
            print(json.dumps(social.propose(p), ensure_ascii=False, indent=1))
            return 0
        files, sheets, rep = social.draw(p, social.load(a.load), a.only, say)
        _show({"items": rep})
        print("\n".join([*(f"File: {f}" for f in files), *(f"Look at: {f}" for f in sheets)]))
        return 1 if any(i["level"] == "fail" for i in rep) else 0
    elif a.cmd == "save":
        out = P.save(p, a.to)
        print(f"Saved {out} ({out.stat().st_size / 1e6:.0f} MB). Open it anywhere with: mfs open <file> <new folder>")
    return 0


def _doctor():
    import shutil
    bad = 0

    def row(name, ok, note=""):
        nonlocal bad
        bad += not ok
        print(f"{'ok  ' if ok else 'MISSING'} {name} {note}")
    for t in ("ffmpeg", "ffprobe"):
        row(t, shutil.which(t) is not None)
    if shutil.which("ffmpeg"):
        import subprocess
        enc = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True).stdout
        flt = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout
        for e in ("libx264", "prores_ks", "ffv1"):
            row(f"encoder {e}", e in enc)
        for f in ("zscale", "ebur128", "alimiter", "tonemap"):
            row(f"filter {f}", f" {f} " in flt)
    try:
        import skia
        row("skia", True, skia.__version__)
    except ImportError as e:
        row("skia", False, f"{e}. On Debian or Ubuntu: apt install libegl1 libgl1")
    try:
        from mfs_motion import gl
        c = gl.context()
        row("3D drawing", True, f"OpenGL {c.version_code / 100:.1f}, for styles 20 to 23")
        c.release()
    except (ImportError, StudioError) as e:  # every other style works without it
        print(f"note    3D drawing is not available, so styles 20 (app3d), 21 (poem), 22 (magazine) and 23 (journey) cannot be made here: {e}")
    from . import blender
    if v := blender.version():
        row("Blender", True, f"{v}, for style 24")
    else:
        print("note    Blender is not installed, so style 24 (diorama) cannot be made here. To install it: mfs setup --blender")
    for n, m in models.REGISTRY.items():
        if n != "whisper-base" and not m.get("later"):
            row(f"model {n}", models.is_installed(n), "" if models.is_installed(n) else "run: mfs setup")
    print(f"studio: {paths.ROOT}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
