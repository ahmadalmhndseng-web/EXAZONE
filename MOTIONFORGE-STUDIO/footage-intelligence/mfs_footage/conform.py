"""Turn any camera file into a working copy with constant frame rate, upright pixels and BT.709 colour."""
from mfs_core.media import RGB_TO_709, TAGS, ffmpeg, probe


def filters(info, fps, max_height):
    f = []
    if info["hdr"]:
        # Phones record HLG by default. Without tone mapping it looks grey and flat in an SDR file.
        f += ["zscale=t=linear:npl=203", "format=gbrpf32le", "zscale=p=bt709", "tonemap=hable:desat=0",
              "zscale=t=bt709:m=bt709:r=tv", "format=yuv420p"]
    else:
        matrix = "auto" if info["height"] >= 720 else "bt601"
        src = "" if matrix == "auto" else f"in_color_matrix={matrix}:"
        f.append(f"scale={src}out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd+full_chroma_int")
    if info["height"] > max_height:
        f.append(f"scale=-2:{max_height}:flags=lanczos")
    f += ["crop=trunc(iw/2)*2:trunc(ih/2)*2", "setsar=1", f"fps={fps}", "format=yuv420p"]
    return ",".join(f)


def conform(src, video_out, audio_out, fps, max_height, sr):
    info = probe(src)
    # FFmpeg applies the rotation flag itself while decoding.
    ffmpeg("-i", src, "-map", "0:v:0", "-an", "-vf", filters(info, fps, max_height), "-c:v", "libx264", "-crf", 12,
           "-preset", "veryfast", "-g", max(1, fps // 2), "-bf", 0, *TAGS, "-video_track_timescale", fps * 512, video_out)
    work = probe(video_out)
    dur = work["frames"] / fps
    if info["has_audio"]:
        ffmpeg("-i", src, "-map", "0:a:0", "-af", f"aresample={sr}:async=1:first_pts=0,apad=whole_dur={dur}",
               "-t", f"{dur:.6f}", "-ac", 2, "-c:a", "pcm_s16le", audio_out)
    else:
        ffmpeg("-f", "lavfi", "-i", f"anullsrc=r={sr}:cl=stereo", "-t", f"{dur:.6f}", "-c:a", "pcm_s16le", audio_out)
    return {"original": info, "width": work["width"], "height": work["height"], "frames": work["frames"],
            "fps": fps, "duration": dur, "has_audio": info["has_audio"]}


__all__ = ["conform", "filters", "RGB_TO_709"]
