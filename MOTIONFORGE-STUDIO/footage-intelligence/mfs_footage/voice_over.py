"""A recorded voice as the base of a film: silent clips are laid under it, or nothing, for a film made of type and drawings alone."""
from mfs_core.errors import StudioError
from mfs_core.media import TAGS, ffmpeg, probe

BLANK = "0x101318"


def shares(lengths, total, words, longest=None):
    """How the clips fill `total` seconds, in the order they were given: [(clip, start in clip, seconds)].

    Clips that are long enough together each show once, for a part of the time that fits their length. Otherwise they come round
    again. A clip gives way to the next between two words, at the longest pause near its time.
    """
    gaps = [((p["e"] + q["s"]) / 2, q["s"] - p["e"]) for p, q in zip(words, words[1:])]
    scale = min(1.0, total / sum(lengths))
    out, t, i, used = [], 0.0, 0, [0.0] * len(lengths)
    while total - t > 0.02:
        k = i % len(lengths)
        if lengths[k] - used[k] < 1.5:  # as good as shown to its end: from the start again
            used[k] = 0.0
        room = lengths[k] - used[k]
        want = room * scale if i < len(lengths) else room
        near = [(3 * min(g, 0.4) - abs(c - t - want), c - t) for c, g in gaps if 0.6 < c - t <= room and abs(c - t - want) < 1.2]
        long = max(near)[1] if near else want
        if i == len(lengths) - 1 and scale < 1 and total - t <= room:  # the last one stays to the end
            long = total - t
        if total - t - long < 0.6 and total - t <= room:
            long = total - t
        long = min(long, room, total - t)
        out.append((k, round(used[k], 3), round(long, 3)))
        used[k] += long
        t += long
        i += 1
    return out


def plate(clips, voice, out, words, size, fps):
    """Write the film that lies under the voice. Returns what it is made of."""
    total = probe(voice)["duration"]
    w, h = size
    if not clips:
        ffmpeg("-f", "lavfi", "-i", f"color=c={BLANK}:s={w}x{h}:r={fps}", "-i", voice, "-t", f"{total:.3f}", "-map", "0:v", "-map", "1:a",
               "-c:v", "libx264", "-crf", 18, "-preset", "veryfast", "-pix_fmt", "yuv420p", *TAGS, "-c:a", "pcm_s16le", out)
        return []
    infos = [probe(c) for c in clips]
    for c, i in zip(clips, infos):
        if not i["has_video"] or i["duration"] < 0.7:
            raise StudioError(f"{c.name} is too short to lie under a voice")
    parts = shares([i["duration"] - 0.05 for i in infos], total, words)
    cmd, chain, at = [], [], 0
    for n, (k, start, long) in enumerate(parts):
        frames = round((sum(p[2] for p in parts[:n + 1])) * fps) - at  # counted from the start, so that rounding does not add up
        at += frames
        cmd += ["-ss", f"{start:.3f}", "-i", clips[k]]
        chain.append(f"[{n}:v:0]scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{h},setsar=1,fps={fps},"
                     f"tpad=stop_mode=clone:stop=3,trim=end_frame={frames},setpts=PTS-STARTPTS,format=yuv420p[v{n}]")
    chain.append("".join(f"[v{n}]" for n in range(len(parts))) + f"concat=n={len(parts)}:v=1[v]")
    ffmpeg(*cmd, "-i", voice, "-filter_complex", ";".join(chain), "-map", "[v]", "-map", f"{len(parts)}:a:0",
           "-c:v", "libx264", "-crf", 12, "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le", out)
    return parts

