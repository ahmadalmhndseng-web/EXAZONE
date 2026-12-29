"""Style 26, "the screen": a monitor in a room on which the speaker's film is being edited.

The film itself is made by the screen tool that comes with the skill (Node and a browser). The studio does what comes before it: this module
hands the tool the tidied, corrected speech as one clip with the second of every word, and draws the style's picture for `mfs menu`.
"""
import itertools

import cv2
import numpy as np
import skia

from mfs_type.draw import draw_text

from . import jsonio, paths
from .errors import StudioError
from .media import FrameReader, FrameWriter, ffmpeg

NAME = "screen"
FOLDER = ("screen", "film")  # in the project: the tool's work folder, and in it this film's
HOT, PAPER, INK = "#ef5a3c", "#f1eee6", "#1b1614"
SIDE = 1080  # short side of the clip at most: on the screen in the picture it is never larger
# places on shared-assets/styles/screen.jpg, corners from the top left round to the right
POSTER = ((569, 601), (982, 605), (959, 1423), (550, 1381)), 22
SMALL = (((144, 594), (253, 592), (251, 690), (144, 689)), 80), (((278, 829), (316, 830), (315, 872), (277, 873)), 60)
RAW = ((256, 1180), (530, 1205), (528, 1378), (251, 1351)), 12


def sentences(words, pause=0.55, most=16):
    """[[text, start, end], ..] as sentences: a new one after a pause, after a full stop, or when a line grows too long to read."""
    out = []
    for w in words:
        last = out[-1] if out else None
        if last is None or w[1] - last[-1][2] > pause or len(last) >= most or last[-1][0][-1:] in ".!?؟":
            out.append([w])
        else:
            last.append(w)
    return out


# --- the speech, handed over ---------------------------------------------------------------------------------------------------

def hand_over(p, analyses, say=lambda m: None):
    """Write the speech as it was tidied into <project>/screen/film: clip.mp4, transcript.json, transcript.txt. Returns (folder, notes)."""
    from mfs_audio import mix
    from mfs_render.render import Renderer
    from mfs_roto import clean
    from mfs_timeline import timeline as T

    from .director import cut, styles, words_on_timeline
    from .media import read_audio
    if p.blank or not any(a["speech"]["words"] for a in analyses):
        raise StudioError("Style 26 (screen) shows a person who speaks: it needs footage with speech")
    brief, fps = p.data["brief"], p.fps
    segs = cut(analyses, styles()[NAME], brief, (1080, 1920), fps, None)
    words = [[w["w"], round(w["s"], 2), round(w["e"], 2)] for w in words_on_timeline(segs, analyses, fps)]
    if not words:
        raise StudioError("Nothing is left of the speech. Look at the plan of mfs tidy")
    first = next(a["info"] for a in analyses if a["id"] == segs[0]["source"])
    k = min(1.0, SIDE / min(first["width"], first["height"]))
    W, H = (round(first[q] * k / 2) * 2 for q in ("width", "height"))
    tl = T.new(1080, 1920, fps, NAME)
    tl.update(segments=segs, duration_frames=segs[-1]["start"] + T.length(segs[-1]), layers=[{"id": "footage", "type": "video", "clean": brief.get("clean") or []}])
    out = p.path(*FOLDER)
    out.mkdir(parents=True, exist_ok=True)
    old = jsonio.load(out / "transcript.json")["words"] if (out / "transcript.json").exists() else None

    say(f"writing {T.seconds(tl):.1f} s of speech as one clip")
    r, picture, wav = Renderer(p, tl), out / ".picture.mp4", out / ".voice.wav"
    try:
        with FrameWriter(picture, W, H, fps, crf=14, preset="fast") as wr:
            for s in segs:
                i = r.info(s["source"])
                z = max(W / i["width"], H / i["height"])  # other footage fills the first one's frame
                M = np.float32([[z, 0, (W - i["width"] * z) / 2], [0, z, (H - i["height"] * z) / 2]])
                film, titles, who = p.path("work", f"{s['source']}.mp4"), r._clean(s["source"]), itertools.repeat(None)
                if titles:  # the person stays in front of what is put over burned-in titles
                    r.store.ensure(s["source"], film, i, s["in"], s["out"], say)
                    who = r.store.read(s["source"], s["in"], s["out"], i)
                for x, a in zip(FrameReader(film, s["in"], s["out"], fps, i["width"], i["height"]), who):
                    for box, patch in titles:
                        x = clean.put(x, patch, box, a.astype(np.float32) / 255)
                    wr.write(x if x.shape[:2] == (H, W) else cv2.warpAffine(x, M, (W, H), flags=cv2.INTER_AREA if z < 1 else cv2.INTER_CUBIC))
        sounds = {}

        def load(source):
            if source not in sounds:
                sounds[source] = read_audio(p.path("work", f"{source}.wav"), mix.SR)
            return sounds[source]
        mix.sf.write(wav, mix.voice_stem(tl, load, round(T.seconds(tl) * mix.SR)), mix.SR, subtype="PCM_16")
        ffmpeg("-i", picture, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", out / "clip.mp4")
    finally:
        picture.unlink(missing_ok=True)
        wav.unlink(missing_ok=True)

    said, at, starts, lines = sentences(words), 0, [], []
    for q in said:
        starts.append(at)
        lines.append(f"[{at}-{at + len(q) - 1}] {q[0][1]:.1f}s  {' '.join(w[0] for w in q)}")
        at += len(q)
    end = T.seconds(tl)
    jsonio.save(out / "transcript.json", {"clip": str(out / "clip.mp4"), "dur": round(end, 3), "w": W, "h": H, "lang": "ar" if any("\u0600" <= c <= "\u06ff" for w in words for c in w[0]) else "en",
                                          "heard": round(end, 2), "words": words, "starts": starts})
    (out / "transcript.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    filmed = sum(a["info"]["duration"] for a in analyses)
    notes = [*lines, "", f"{filmed:.1f} s filmed, {end:.1f} s left in {len(segs)} pieces: only these numbers belong in the chat on the screen"]
    if old is not None and [w[0] for w in old] != [w[0] for w in words] and (out / "film.js").exists():
        notes.append("The words changed since film.js was written. Its scenes count on the numbers of the words: cut again and go through them")
    return out, notes


# --- the picture of the style --------------------------------------------------------------------------------------------------

def _put(px, pic, place, soft=2.0):
    """Lay `pic` on a place of the photograph, in its perspective and with round corners."""
    quad, r = place
    h, w = pic.shape[:2]
    a = np.zeros((h, w), np.uint8)
    cv2.rectangle(a, (r, 0), (w - r - 1, h - 1), 255, -1)
    cv2.rectangle(a, (0, r), (w - 1, h - r - 1), 255, -1)
    for x in (r, w - r - 1):
        for y in (r, h - r - 1):
            cv2.circle(a, (x, y), r, 255, -1, cv2.LINE_AA)
    M = cv2.getPerspectiveTransform(np.float32([[0, 0], [w, 0], [w, h], [0, h]]), np.float32(quad))
    size = px.shape[1], px.shape[0]
    a = cv2.GaussianBlur(cv2.warpPerspective(a, M, size, flags=cv2.INTER_AREA), (0, 0), soft / 2)[..., None] / 255
    px[:] = np.rint(px * (1 - a) + cv2.warpPerspective(pic, M, size, flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE) * a).astype(np.uint8)


def _fill(pic, w, h, at=(.5, .5)):
    """`pic` over the whole of w x h, `at` in its middle where the edges allow it."""
    k = max(w / pic.shape[1], h / pic.shape[0])
    q = cv2.resize(pic, (max(w, round(pic.shape[1] * k)), max(h, round(pic.shape[0] * k))), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
    x, y = (int(np.clip(c * n - m / 2, 0, n - m)) for c, n, m in ((at[0], q.shape[1], w), (at[1], q.shape[0], h)))
    return q[y:y + h, x:x + w]


def poster(rgb, alpha, face, headline, w=826, h=1640):
    """The film on the screen: the headline, and below it the speaker before a circle. The head never touches the words."""
    c = [int(PAPER[i:i + 2], 16) for i in (1, 3, 5)]
    px = np.dstack([np.full((h, w, 3), c, np.uint8), np.full((h, w), 255, np.uint8)])
    s = skia.Surface.MakeRasterDirect(skia.ImageInfo.Make(w, h, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType), px, w * 4)
    lines = [q.strip() for q in headline.replace("|", " ").split("\n") if q.strip()][:2]
    longest = max((len(q) for q in lines), default=1)
    size = min(132, w * 1.55 / max(longest, 1))
    for i, q in enumerate(lines):
        draw_text(s.getCanvas(), {"text": q, "font": "tajawal:900" if i == len(lines) - 1 else "tajawal:500", "size": size, "x": w / 2, "y": 170 + i * size * 1.25,
                                  "color": HOT if i == len(lines) - 1 else INK, "anim_in": "none", "anim_out": "none"}, 1, 9)
    top = round(170 + max(0, len(lines) - 1) * size * 1.25 + size * .75)
    cv = s.getCanvas()
    cv.drawCircle(w / 2, top + (h - top) * .62, w * .42, skia.Paint(Color=skia.Color(*(int(HOT[i:i + 2], 16) for i in (1, 3, 5))), AntiAlias=True))
    s.flushAndSubmit()
    out = px[..., :3].copy()
    x, y, fw, fh = face
    head = max(0.0, y - .55 * fh)
    k = max(w * .40 / fw, (h - top - 40) / (rgb.shape[0] - head))  # as large as a face should be, and the body reaches the foot of the poster
    M = np.float32([[k, 0, w / 2 - (x + fw / 2) * k], [0, k, top + 40 - head * k]])
    how = cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC
    a = cv2.warpAffine(cv2.resize(alpha, rgb.shape[1::-1], interpolation=cv2.INTER_LINEAR), M, (w, h), flags=how)
    a[:top] = 0
    a = a[..., None] / 255
    return np.rint(out * (1 - a) + cv2.warpAffine(rgb, M, (w, h), flags=how) * a).astype(np.uint8)


def picture(p, analyses, width, store):
    """The style on this footage, 9:16 or, for a wide film, its middle."""
    from .menu import SOURCE, fit
    talk = next((a for a in analyses if a["speech"]["words"] and a["faces"]), None)
    a = talk or analyses[0]
    i, film, n = a["info"], p.path("work", f"{a['id']}.mp4"), 0
    if talk:
        near = [f for f in a["faces"] if f["f"] < min(SOURCE * i["fps"], i["frames"])] or a["faces"][:1]
        face = max(near, key=lambda f: f.get("score", 0) + min(f["f"] / i["fps"], 1))  # clearly seen, and not in the very first moment
        n = min(face["f"], i["frames"] - 1)
    rgb = next(iter(FrameReader(film, n, n + 1, i["fps"], i["width"], i["height"])))
    at = (.5, .5)
    if talk:
        wide = float(np.median([f["box"][2] for f in a["faces"]]))
        store.ensure(a["id"], film, {**i, "face": wide}, n, n + 1)
        x, y, w, h = face["box"]
        at = (x + w / 2) / i["width"], (y + h * .6) / i["height"]
        said = " ".join(w["w"] for w in a["speech"]["words"][:3])
        show = poster(rgb, next(iter(store.read(a["id"], n, n + 1, i))), face["box"], p.data["brief"].get("headline") or said)
    else:
        show = _fill(rgb, 826, 1640)
    px = cv2.imread(str(paths.STYLES / f"{NAME}.jpg"))[..., ::-1].copy()
    _put(px, show, POSTER)
    _put(px, _fill(rgb, 1096, 692, at), (RAW[0], RAW[1] * 4))
    for quad, r in SMALL:
        _put(px, _fill(show, 700, 620, (.5, .62)), (quad, r), 1)
    return fit(px, width)
