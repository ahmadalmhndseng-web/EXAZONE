"""Export the layered package as Final Cut Pro 7 XML, which Premiere Pro and DaVinci Resolve import."""
import xml.etree.ElementTree as ET
from urllib.parse import quote


def _el(parent, tag, text=None, **attr):
    e = ET.SubElement(parent, tag, attr)
    if text is not None:
        e.text = str(text)
    return e


def _rate(parent, fps):
    r = _el(parent, "rate")
    _el(r, "timebase", fps)
    _el(r, "ntsc", "FALSE")


def export(name, canvas, frames, video, audio, path):
    """video: bottom to top [(clip name, file relative to the XML, start, end)]; audio: [(name, file)], full length."""
    fps, w, h = canvas["fps"], canvas["w"], canvas["h"]
    root = ET.Element("xmeml", version="4")
    seq = _el(root, "sequence", id="sequence-1")
    _el(seq, "name", name)
    _el(seq, "duration", frames)
    _rate(seq, fps)
    tc = _el(seq, "timecode")
    _rate(tc, fps)
    for k, v in (("string", "00:00:00:00"), ("frame", 0), ("displayformat", "NDF")):
        _el(tc, k, v)
    media = _el(seq, "media")
    vid = _el(media, "video")
    ch = _el(_el(vid, "format"), "samplecharacteristics")
    _rate(ch, fps)
    for k, v in (("width", w), ("height", h), ("anamorphic", "FALSE"), ("pixelaspectratio", "square"), ("fielddominance", "none")):
        _el(ch, k, v)
    n = 0

    def clip(track, label, file, start, end, kind, channel=None):
        nonlocal n
        n += 1
        c = _el(track, "clipitem", id=f"clipitem-{n}")
        _el(c, "name", label)
        _el(c, "enabled", "TRUE")
        _el(c, "duration", end - start)
        _rate(c, fps)
        for k, v in (("start", start), ("end", end), ("in", 0), ("out", end - start)):
            _el(c, k, v)
        if kind == "video":
            _el(c, "alphatype", "none" if label == "plate" else "straight")
        f = _el(c, "file", id=f"file-{n}")
        _el(f, "name", file.rsplit("/", 1)[-1])
        _el(f, "pathurl", quote(file))
        _rate(f, fps)
        _el(f, "duration", end - start)
        m = _el(_el(f, "media"), kind)
        s = _el(m, "samplecharacteristics")
        if kind == "video":
            _rate(s, fps)
            _el(s, "width", w)
            _el(s, "height", h)
        else:
            _el(s, "depth", 32)
            _el(s, "samplerate", 48000)
            _el(m, "channelcount", 2)
            src = _el(c, "sourcetrack")
            _el(src, "mediatype", "audio")
            _el(src, "trackindex", channel)

    for label, file, a, b in video:
        clip(_el(vid, "track"), label, file, a, b, "video")
    aud = _el(media, "audio")
    _el(aud, "numOutputChannels", 2)
    for label, file in audio:
        for channel in (1, 2):
            clip(_el(aud, "track"), label, file, 0, frames, "audio", channel)
    ET.indent(root)
    with open(path, "wb") as f:
        f.write(b'<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE xmeml>\n' + ET.tostring(root, encoding="utf-8"))
