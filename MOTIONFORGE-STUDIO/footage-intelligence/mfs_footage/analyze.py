import re

from mfs_core import jsonio
from mfs_core.errors import StudioError
from mfs_core.media import read_audio

from . import speech, visual
from .conform import conform


def working_copy(project, ident, say=lambda m: None):
    """The source at the project's frame rate, as work/<id>.mp4 and .wav."""
    cfg = project.config
    say(f"{ident}: making a working copy")
    return conform(project.path(project.source(ident)["file"]), project.path("work", f"{ident}.mp4"), project.path("work", f"{ident}.wav"),
                   cfg["project"]["fps"], cfg["project"]["max_source_height"], cfg["audio"]["sample_rate"])


def analyze(project, ident, say=lambda m: None):
    """Conform and analyse one source. Writes analysis/<id>.json."""
    cfg = project.config
    info = working_copy(project, ident, say)
    video, audio = project.path("work", f"{ident}.mp4"), project.path("work", f"{ident}.wav")
    for old in project.path("work").glob(f"mattes/{ident}_*.mkv"):
        old.unlink()  # made from the previous working copy
    say(f"{ident}: scanning shots and faces")
    scan = visual.scan(video, info["fps"])
    faces = visual.track_faces(video, info["width"], info["height"], info["fps"])
    sp = {"language": None, "vad": [], "words": []}
    if info["has_audio"]:
        say(f"{ident}: transcribing speech")
        c = cfg["speech"]
        lang = project.data["brief"].get("language", c["language"])
        sp = speech.transcribe(read_audio(audio, speech.SR, mono=True), c["model"], c["aligner"], lang)
    result = {"id": ident, "info": info, "scan": scan, "faces": faces, "speech": sp}
    jsonio.save(project.path("analysis", f"{ident}.json"), result)
    return result


def transcript(project):
    """The words as editable text, one line per stretch of speech."""
    out = []
    for src in project.data["sources"]:
        sp = jsonio.load(project.path("analysis", f"{src['id']}.json"))["speech"]
        for i, (a, b) in enumerate(sp["vad"]):
            stop = sp["vad"][i + 1][0] if i + 1 < len(sp["vad"]) else float("inf")
            start = a if i else 0
            out.append(f"{src['id']} {a:.2f}-{b:.2f} | " + " ".join(w["w"] for w in sp["words"] if start <= (w["s"] + w["e"]) / 2 < stop))
    return "\n".join(out) + "\n"


def script(project, text):
    """The words of the script that was read, timed on the recording: no recognition, so no wrong names or numbers."""
    if len(project.data["sources"]) != 1:
        raise StudioError("A script belongs to one recording. With several, correct each line: mfs transcript P --load words.txt")
    ident = project.data["sources"][0]["id"]
    f = project.path("analysis", f"{ident}.json")
    if not f.exists():
        raise StudioError("Run mfs analyze first")
    vad = jsonio.load(f)["speech"]["vad"]
    if not vad or not text.split():
        raise StudioError("There is no speech in the recording, or the script is empty")
    return correct(project, f"{ident} {max(0, vad[0][0] - 0.2):.2f}-{vad[-1][1] + 0.3:.2f} | {' '.join(text.split())}")


def correct(project, text):
    """Take a corrected transcript and time its words again. Every later edit uses the corrected words."""
    lines = {}
    for n, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        m = re.fullmatch(r"\s*(\S+)\s+([\d.]+)-([\d.]+)\s*\|(.*)", line)
        if not m or m[1] not in {s["id"] for s in project.data["sources"]} or float(m[2]) >= float(m[3]):
            raise StudioError(f"Line {n} of the transcript should look like 's1 0.50-4.30 | words'")
        lines.setdefault(m[1], []).append((float(m[2]), float(m[3]), m[4]))
    count = 0
    for ident, rows in lines.items():
        f = project.path("analysis", f"{ident}.json")
        data = jsonio.load(f)
        audio = read_audio(project.path("work", f"{ident}.wav"), speech.SR, mono=True)
        words = speech.retime(audio, sorted(rows), project.config["speech"]["aligner"])
        data["speech"].update(words=words, language=speech.guess_language(words), corrected=True)
        jsonio.save(f, data)
        count += len(words)
    return count
