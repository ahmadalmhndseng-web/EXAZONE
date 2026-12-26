from mfs_core import jsonio
from mfs_core.media import read_audio

from . import speech, visual
from .conform import conform


def analyze(project, ident, say=lambda m: None):
    """Conform and analyse one source. Writes analysis/<id>.json."""
    cfg = project.config
    src = project.path(project.source(ident)["file"])
    video, audio = project.path("work", f"{ident}.mp4"), project.path("work", f"{ident}.wav")
    say(f"{ident}: making a working copy")
    info = conform(src, video, audio, cfg["project"]["fps"], cfg["project"]["max_source_height"], cfg["audio"]["sample_rate"])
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
