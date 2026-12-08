#!/usr/bin/env python3
"""Generate the five Module-47 test references with exact ground truth.

These are ORIGINAL synthetic clips built for testing - they imitate the
*genre* of each test case (fast product commercial, luxury spot, kinetic
typography, 2.5D parallax, continuous camera) with no third-party brand,
footage or artwork. Because every camera move, cut, easing curve, text
reveal and sound event is generated from code, the analysis output can be
scored against known values instead of guessed accuracy.

  A  fast product commercial   720x1280  30 fps  MP4  (H.264/AAC)
  B  luxury brand spot         1280x720  24 fps  MOV  (H.264/AAC)
  C  kinetic typography        960x960   30 fps  MKV  (H.264/AAC)
  D  2.5D parallax             1280x720  30 fps  AVI  (MPEG-4/MP3 or PCM)
  E  continuous camera         1280x720  30 fps  MP4  (H.264/AAC)
  A_vfr  variable-frame-rate derivative of A (probe test)

Usage: python3 make_test_videos.py OUT_DIR [--only A,B]
"""
from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
import wave
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from curve_fit import FAMILIES  # noqa: E402

SR = 44100
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"


def ease(name, u):
    u = min(1.0, max(0.0, u))
    return float(FAMILIES[name][0](np.array(u)))


def prog(t, t0, t1, name):
    if t <= t0:
        return 0.0
    if t >= t1:
        return 1.0
    return ease(name, (t - t0) / (t1 - t0))


# ----------------------------------------------------------------- art
def make_world(w, h, seed, palette, density=1.0):
    rng = np.random.default_rng(seed)
    img = np.zeros((h, w, 3), np.float32)
    c0, c1 = np.array(palette[0], np.float32), np.array(palette[1], np.float32)
    yy = np.linspace(0, 1, h)[:, None, None]
    xx = np.linspace(0, 1, w)[None, :, None]
    img[:] = c0 * (1 - yy) + c1 * yy
    img += 25 * np.sin(xx * 9 + yy * 5)
    for _ in range(int(900 * density * w * h / 4e6)):
        col = tuple(float(x) for x in palette[rng.integers(2, len(palette))])
        x, y = int(rng.integers(0, w)), int(rng.integers(0, h))
        r = int(rng.integers(6, 60))
        k = rng.integers(0, 3)
        if k == 0:
            cv2.circle(img, (x, y), r, col, -1, cv2.LINE_AA)
        elif k == 1:
            cv2.rectangle(img, (x, y), (x + r, y + int(r * rng.uniform(0.4, 2))), col, -1)
        else:
            cv2.line(img, (x, y), (x + int(rng.integers(-90, 90)), y + int(rng.integers(-90, 90))), col,
                     int(rng.integers(2, 6)), cv2.LINE_AA)
    img += rng.normal(0, 6, img.shape).astype(np.float32)
    return np.clip(cv2.GaussianBlur(img, (3, 3), 0), 0, 255)


def camera_view(world, out_w, out_h, cx, cy, zoom=1.0, rot_deg=0.0):
    """Affine world->screen. cx,cy = world point at screen centre."""
    th = math.radians(rot_deg)
    a, b = zoom * math.cos(th), zoom * math.sin(th)
    R = np.array([[a, -b], [b, a]])
    t = np.array([out_w / 2, out_h / 2]) - R @ np.array([cx, cy])
    M = np.hstack([R, t[:, None]]).astype(np.float32)
    return cv2.warpAffine(world, M, (out_w, out_h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def product_sprite(w=220, h=400, body=(30, 160, 230), seed=1):
    spr = np.zeros((h, w, 4), np.float32)
    cv2.rectangle(spr, (20, 30), (w - 20, h - 30), (*body, 255), -1)
    cv2.ellipse(spr, (w // 2, 30), (w // 2 - 20, 22), 0, 0, 360, (220, 220, 230, 255), -1)
    cv2.ellipse(spr, (w // 2, h - 30), (w // 2 - 20, 22), 0, 0, 360, (*body, 255), -1)
    for k, yy in enumerate(range(90, h - 60, 46)):
        col = (255, 255, 255, 255) if k % 2 == 0 else (250, 200, 40, 255)
        cv2.rectangle(spr, (20, yy), (w - 20, yy + 16), col, -1)
    cv2.circle(spr, (w // 2, h // 2), 40, (255, 90, 60, 255), -1, cv2.LINE_AA)
    cv2.circle(spr, (w // 2, h // 2), 18, (255, 255, 255, 255), -1, cv2.LINE_AA)
    return spr


def text_sprite(text, size, font=FONT_BOLD, color=(255, 255, 255), tracking=0):
    f = ImageFont.truetype(font, size)
    widths = [f.getlength(ch) for ch in text]
    total = sum(widths) + tracking * (len(text) - 1)
    asc, desc = f.getmetrics()
    im = Image.new("RGBA", (int(total) + 8, asc + desc + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x = 4
    for ch, cw in zip(text, widths):
        d.text((x, 4), ch, font=f, fill=(*color, 255))
        x += cw + tracking
    return np.array(im).astype(np.float32)


def char_sprites(text, size, font=FONT_BOLD, color=(255, 255, 255)):
    f = ImageFont.truetype(font, size)
    out = []
    x = 0.0
    for ch in text:
        cw = f.getlength(ch)
        if ch.strip():
            asc, desc = f.getmetrics()
            im = Image.new("RGBA", (int(cw) + 8, asc + desc + 8), (0, 0, 0, 0))
            ImageDraw.Draw(im).text((4, 4), ch, font=f, fill=(*color, 255))
            out.append((ch, x + cw / 2, np.array(im).astype(np.float32)))
        x += cw
    return out, x


def place(frame, spr, cx, cy, scale=1.0, rot=0.0, opacity=1.0, clip=None):
    if opacity <= 0.001 or scale <= 0.001:
        return
    h, w = spr.shape[:2]
    H, W = frame.shape[:2]
    th = math.radians(rot)
    a, b = scale * math.cos(th), scale * math.sin(th)
    R = np.array([[a, -b], [b, a]])
    t = np.array([cx, cy]) - R @ np.array([w / 2, h / 2])
    M = np.hstack([R, t[:, None]]).astype(np.float32)
    lay = cv2.warpAffine(spr, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    al = lay[..., 3:4] / 255.0 * opacity
    if clip is not None:
        x0, y0, x1, y1 = clip
        m = np.zeros((H, W, 1), np.float32)
        m[max(0, int(y0)):int(y1), max(0, int(x0)):int(x1)] = 1
        al = al * m
    frame[:] = frame * (1 - al) + lay[..., :3] * al


# ----------------------------------------------------------------- audio
def kick(t):
    f = 45 + 80 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)


def noise_band(n, lo, hi, rng):
    x = rng.normal(0, 1, n)
    X = np.fft.rfft(x)
    fr = np.fft.rfftfreq(n, 1 / SR)
    X[(fr < lo) | (fr > hi)] = 0
    y = np.fft.irfft(X, n)
    return y / (np.abs(y).max() + 1e-9)


class Track:
    def __init__(self, dur, seed=0):
        self.n = int(dur * SR)
        self.y = np.zeros(self.n)
        self.rng = np.random.default_rng(seed)

    def add(self, t0, sig, gain=1.0):
        i = int(t0 * SR)
        if i >= self.n:
            return
        j = min(self.n, i + len(sig))
        self.y[i:j] += gain * sig[: j - i]

    def kick(self, t0, g=0.9):
        t = np.arange(int(0.35 * SR)) / SR
        self.add(t0, kick(t), g)

    def hat(self, t0, g=0.25):
        n = int(0.05 * SR)
        self.add(t0, noise_band(n, 6000, 14000, self.rng) * np.exp(-np.arange(n) / SR * 80), g)

    def clap(self, t0, g=0.5):
        n = int(0.15 * SR)
        self.add(t0, noise_band(n, 900, 3500, self.rng) * np.exp(-np.arange(n) / SR * 25), g)

    def whoosh(self, t0, t1, g=0.5):
        n = int((t1 - t0) * SR)
        env = np.hanning(n) ** 1.5
        self.add(t0, noise_band(n, 1500, 9000, self.rng) * env, g)

    def impact(self, t0, g=0.9):
        n = int(0.8 * SR)
        t = np.arange(n) / SR
        boom = np.sin(2 * np.pi * 52 * t) * np.exp(-t * 5)
        crack = noise_band(n, 200, 6000, self.rng) * np.exp(-t * 60)
        self.add(t0, boom + 0.7 * crack, g)

    def note(self, t0, f, dur=1.6, g=0.3):
        n = int(dur * SR)
        t = np.arange(n) / SR
        s = sum(np.sin(2 * np.pi * f * k * t) / k ** 1.5 for k in range(1, 6))
        self.add(t0, s * np.exp(-t * 2.5) * np.minimum(1, t * 200), g)

    def pad(self, t0, t1, freqs, g=0.08):
        n = int((t1 - t0) * SR)
        t = np.arange(n) / SR
        env = np.minimum(1, t / 1.5) * np.minimum(1, (t[-1] - t) / 1.5)
        self.add(t0, sum(np.sin(2 * np.pi * f * t) for f in freqs) * env, g)

    def speech_like(self, t0, t1, g=0.35):
        n = int((t1 - t0) * SR)
        t = np.arange(n) / SR
        f0 = 120 + 15 * np.sin(2 * np.pi * 0.7 * t)
        ph = 2 * np.pi * np.cumsum(f0) / SR
        formant_sets = [(700, 1200, 2500), (300, 2300, 3000), (500, 900, 2400), (400, 1900, 2600)]
        sig = np.zeros(n)
        syl = 0.2
        for k in range(1, 30):
            fk = k * 120
            amp = np.zeros(n)
            for si in range(int((t1 - t0) / syl) + 1):
                F = formant_sets[si % 4]
                a = sum(np.exp(-((fk - Fi) / 150) ** 2) for Fi in F) + 0.05
                m = (t >= si * syl) & (t < (si + 1) * syl)
                amp[m] = a
            sig += amp * np.sin(k * ph) / k ** 0.5
        am = 0.5 - 0.5 * np.cos(2 * np.pi * t / syl)
        self.add(t0, sig / np.abs(sig).max() * am, g)

    def write(self, path):
        y = self.y / max(1.0, np.abs(self.y).max() / 0.89)
        with wave.open(str(path), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes((y * 32767).astype(np.int16).tobytes())


# ----------------------------------------------------------------- encode
def encode(render, W, H, fps, dur, wav, out, vcodec="libx264", acodec="aac", shutter=0.5, subs=5):
    n = int(round(dur * fps))
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(fps), "-i", "-", "-i", str(wav), "-map", "0:v", "-map", "1:a", "-c:v", vcodec]
    if vcodec == "libx264":
        cmd += ["-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-g", str(fps * 2)]
    else:
        cmd += ["-q:v", "3", "-pix_fmt", "yuv420p"]
    cmd += ["-c:a", acodec, "-shortest", str(out)]
    if acodec == "aac":
        cmd[-2:-2] = ["-b:a", "160k"]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(n):
        t = i / fps
        acc = np.zeros((H, W, 3), np.float32)
        for k in range(subs):
            acc += render(t + (k / subs - 0.5) * shutter / fps * (1 if subs > 1 else 0))
        p.stdin.write(np.clip(acc / subs, 0, 255).astype(np.uint8).tobytes())
    p.stdin.close()
    p.wait()
    if p.returncode:
        raise SystemExit(f"encode failed: {out}")


# ================================================================= TEST A
def test_a(od):
    W, H, fps, dur = 720, 1280, 30, 8.0
    rng_worlds = [make_world(2600, 2000, s, pal) for s, pal in enumerate([
        [(250, 120, 40), (200, 40, 80), (255, 230, 90), (40, 40, 60), (255, 255, 255)],
        [(20, 30, 70), (60, 20, 90), (255, 90, 160), (90, 220, 255), (250, 250, 250)],
        [(240, 240, 235), (200, 210, 225), (30, 160, 230), (250, 200, 40), (40, 40, 40)],
        [(15, 15, 20), (60, 60, 70), (255, 80, 40), (250, 250, 250), (90, 220, 120)],
        [(255, 200, 60), (255, 120, 40), (255, 255, 255), (30, 30, 30), (200, 40, 80)],
    ])]
    prod = product_sprite()

    def render(t):
        if t < 1.5:  # S1 product slides in, static camera
            f = camera_view(rng_worlds[0], W, H, 1300, 1000)
            x = -0.3 * W + prog(t, 0.1, 0.7, "easeOutBack") * 0.8 * W
            place(f, prod, x, H * 0.55)
            return f
        if t < 3.0:  # S2 pan (camera right) then whip out
            p = prog(t, 1.5, 2.6, "easeInOutCubic") * 0.6 * W
            whip = prog(t, 2.75, 3.0, "easeInQuad") * 1.6 * W
            return camera_view(rng_worlds[1], W, H, 900 + p + whip, 1000)
        if t < 4.5:  # S3 whip in + product scale pop
            whip = (1 - prog(t, 3.0, 3.25, "easeOutQuad")) * 1.6 * W
            f = camera_view(rng_worlds[2], W, H, 1300 - whip, 1000)  # camera keeps moving right
            place(f, prod, W / 2, H / 2, scale=prog(t, 3.3, 3.8, "easeOutBack") * 1.3)
            return f
        if t < 6.0:  # S4 push-in (flat zoom)
            z = 1 + 0.3 * prog(t, 4.5, 5.7, "easeOutExpo")
            return camera_view(rng_worlds[3], W, H, 1300, 1000, zoom=z)
        f = camera_view(rng_worlds[4], W, H, 1300, 1000)  # S5 product rises
        y = H * 0.8 - prog(t, 6.2, 7.0, "easeInOutQuad") * H * 0.35
        place(f, prod, W / 2, y, scale=1.1)
        return f

    tr = Track(dur, 1)
    for k in range(16):
        tr.kick(k * 0.5)
        tr.hat(k * 0.5 + 0.25)
    tr.whoosh(2.7, 3.3)
    tr.impact(3.3)
    tr.write(od / "A.wav")
    encode(render, W, H, fps, dur, od / "A.wav", od / "A_product_commercial.mp4")
    return {
        "file": "A_product_commercial.mp4", "genre": "fast-paced product commercial",
        "fps": fps, "size": [W, H], "duration": dur, "container": "mp4",
        "hard_cuts": [1.5, 4.5, 6.0],
        "transitions": [{"type": "whip pan transition", "start": 2.75, "end": 3.25, "hidden_cut": 3.0,
                         "content_direction": "left", "camera_direction": "right"}],
        "camera": [
            {"type": "pan", "camera_direction": "right", "start": 1.5, "end": 2.6, "easing": "easeInOutCubic"},
            {"type": "push in (flat zoom, no parallax)", "start": 4.5, "end": 5.7, "easing": "easeOutExpo",
             "zoom_factor": 1.3},
        ],
        "static_scenes": [1, 5],
        "objects": [
            {"desc": "product slides in from left", "start": 0.1, "end": 0.7, "easing": "easeOutBack",
             "property": "x", "direction": "right"},
            {"desc": "product scale pop", "start": 3.3, "end": 3.8, "easing": "easeOutBack", "property": "scale"},
            {"desc": "product rises", "start": 6.2, "end": 7.0, "easing": "easeInOutQuad", "property": "y",
             "direction": "up"},
        ],
        "blur": {"shutter": 0.5, "subsamples": 5, "fast_blur_windows": [[2.75, 3.25]],
                 "direction": "horizontal"},
        "audio": {"bpm": 120, "beat_times": [k * 0.5 for k in range(16)], "impacts": [3.3],
                  "whooshes": [[2.7, 3.3]], "silence": []},
        "sync": {"cuts_on_beats": [1.5, 3.0, 4.5, 6.0], "impact_with_visual": 3.3},
    }


# ================================================================= TEST B
def test_b(od):
    W, H, fps, dur = 1280, 720, 24, 12.0
    w1 = make_world(2400, 1500, 11, [(18, 16, 14), (40, 32, 24), (180, 150, 90), (90, 70, 50), (230, 210, 170)], 0.6)
    w2 = make_world(2400, 1500, 12, [(30, 26, 22), (14, 12, 10), (200, 170, 110), (120, 100, 70), (240, 230, 210)], 0.6)
    title = "AURELIA"

    def render(t):
        if t < 6.0:
            z = 1 + 0.12 * prog(t, 0.5, 4.8, "easeInOutSine")
            f1 = camera_view(w1, W, H, 1200, 750, zoom=z)
            # title: fades in with tracking expansion, fades out
            op = prog(t, 1.5, 2.3, "easeOutCubic") * (1 - prog(t, 4.0, 4.5, "easeInCubic"))
            if op > 0:
                trk = 6 + 22 * prog(t, 1.5, 3.8, "easeOutCubic")
                spr = text_sprite(title, 84, FONT_SERIF, (236, 220, 180), tracking=trk)
                place(f1, spr, W / 2, H / 2, opacity=op)
            f1 *= min(1.0, t / 0.75)  # fade in from black
        if t < 5.0:
            return f1
        p2 = prog(t, 6.0, 10.0, "easeInOutSine")
        f2 = camera_view(w2, W, H, 1200 - p2 * 0.15 * W, 750)
        if t < 6.0:
            a = (t - 5.0) / 1.0
            return f1 * (1 - a) + f2 * a
        fade = 1 - prog(t, 10.5, 11.25, "linear")
        return f2 * fade

    tr = Track(dur, 2)
    tr.pad(0.0, 11.2, [110, 164.8, 220, 277.2])
    for t0, f in [(0.5, 220), (2.0, 330), (5.5, 247), (8.0, 294)]:
        tr.note(t0, f)
    tr.write(od / "B.wav")
    encode(render, W, H, fps, dur, od / "B.wav", od / "B_luxury_spot.mov")
    return {
        "file": "B_luxury_spot.mov", "genre": "premium luxury advertisement", "fps": fps, "size": [W, H],
        "duration": dur, "container": "mov",
        "hard_cuts": [],
        "transitions": [{"type": "cross dissolve", "start": 5.0, "end": 6.0},
                        {"type": "fade from black", "start": 0.0, "end": 0.75},
                        {"type": "fade to black", "start": 10.5, "end": 11.25}],
        "camera": [
            {"type": "push in (flat zoom, no parallax)", "start": 0.5, "end": 4.8, "easing": "easeInOutSine",
             "zoom_factor": 1.12},
            {"type": "pan", "camera_direction": "left", "start": 6.0, "end": 10.0, "easing": "easeInOutSine",
             "distance_frame_widths": 0.15},
        ],
        "typography": [{"text": title, "role": "brand-style title (fictional)", "appear": 1.5, "full": 2.3,
                        "exit_start": 4.0, "gone": 4.5, "entry": "opacity fade + tracking expansion",
                        "reveal_unit": "whole word", "font_category": "serif",
                        "easing": "easeOutCubic"}],
        "blur": {"shutter": 0.5, "subsamples": 5, "fast_blur_windows": []},
        "audio": {"bpm": None, "onsets": [0.5, 2.0, 5.5, 8.0], "impacts": [], "whooshes": [],
                  "silence": [[11.3, 12.0]]},
        "sync": {"text_with_note": 2.0},
    }


# ================================================================= TEST C
def test_c(od):
    W, H, fps, dur = 960, 960, 30, 8.0
    bg1, bg2 = (20, 20, 28), (240, 70, 60)
    t1_chars, t1_w = char_sprites("MOVE FAST", 110)
    stagger = 0.05
    t2 = text_sprite("BUILD", 170)
    l1 = text_sprite("DESIGN", 120, color=(20, 20, 28))
    l2 = text_sprite("WITH", 120, color=(20, 20, 28))

    def render(t):
        if t < 4.0:
            f = np.zeros((H, W, 3), np.float32) + np.array(bg1, np.float32)
            if t < 2.4:
                x0 = W / 2 - t1_w / 2
                exit_y = prog(t, 2.0, 2.4, "easeInCubic") * 160
                for k, (ch, cx, spr) in enumerate(t1_chars):
                    ts = 0.5 + k * stagger
                    p = prog(t, ts, ts + 0.3, "easeOutCubic")
                    if p <= 0:
                        continue
                    place(f, spr, x0 + cx, H * 0.4 + (1 - p) * 60 - exit_y, opacity=p,
                          clip=(0, 0, W, H * 0.4 + 70))
            if t >= 2.5:
                place(f, t2, W / 2, H * 0.62, scale=prog(t, 2.5, 2.9, "easeOutBack"))
            return f
        f = np.zeros((H, W, 3), np.float32) + np.array(bg2, np.float32)
        for k, (spr, ts) in enumerate(((l1, 4.0), (l2, 4.5))):
            p = prog(t, ts, ts + 0.4, "easeOutCubic")
            yb = H * 0.35 + k * 150
            if p > 0 and t < 6.5:
                place(f, spr, W / 2, yb + (1 - p) * 140, clip=(0, yb - 75, W, yb + 75))
        if t >= 6.5:
            trk = 30 * prog(t, 6.5, 7.5, "easeOutQuart")
            spr = text_sprite("RHYTHM", 120, color=(255, 255, 255), tracking=trk)
            place(f, spr, W / 2, H / 2, opacity=prog(t, 6.5, 6.8, "linear"))
        return f

    tr = Track(dur, 3)
    for k in range(16):
        tr.kick(k * 0.5)
        if k % 2:
            tr.clap(k * 0.5)
    tr.write(od / "C.wav")
    encode(render, W, H, fps, dur, od / "C.wav", od / "C_kinetic_type.mkv")
    return {
        "file": "C_kinetic_type.mkv", "genre": "kinetic typography", "fps": fps, "size": [W, H],
        "duration": dur, "container": "mkv",
        "hard_cuts": [4.0], "transitions": [], "camera": [],
        "typography": [
            {"text": "MOVE FAST", "appear": 0.5, "full": 0.5 + 7 * stagger + 0.3, "exit_start": 2.0, "gone": 2.4,
             "reveal_unit": "character", "stagger_s": stagger, "entry": "rise + fade per character",
             "exit": "slide up behind mask", "easing": "easeOutCubic", "font_category": "sans-serif bold"},
            {"text": "BUILD", "appear": 2.5, "full": 2.9, "exit_start": 4.0, "gone": 4.0, "reveal_unit": "word",
             "entry": "scale pop with overshoot", "easing": "easeOutBack", "font_category": "sans-serif bold"},
            {"text": "DESIGN / WITH", "appear": 4.0, "full": 4.9, "exit_start": 6.5, "gone": 6.5,
             "reveal_unit": "line", "stagger_s": 0.5, "entry": "line slides up inside mask",
             "easing": "easeOutCubic", "font_category": "sans-serif bold"},
            {"text": "RHYTHM", "appear": 6.5, "full": 6.8, "exit_start": None, "gone": 8.0, "reveal_unit": "word",
             "entry": "fade + tracking expansion", "easing": "easeOutQuart", "font_category": "sans-serif bold"},
        ],
        "audio": {"bpm": 120, "beat_times": [k * 0.5 for k in range(16)], "impacts": [], "whooshes": [],
                  "silence": []},
        "sync": {"cuts_on_beats": [4.0], "type_on_beats": [0.5, 2.5, 4.0, 4.5, 6.5]},
    }


# ================================================================= TEST D
def test_d(od):
    W, H, fps, dur = 1280, 720, 30, 8.0
    rng = np.random.default_rng(4)
    sky = make_world(5200, 1400, 40, [(40, 70, 140), (130, 170, 220), (250, 250, 255), (200, 220, 250)], 0.5)

    def layer(seed, col, hrange, kind):
        L = np.zeros((1400, 5200, 4), np.float32)
        r = np.random.default_rng(seed)
        for _ in range(70 if kind == "hills" else 45):
            x = int(r.integers(0, 5200))
            if kind == "hills":
                rad = int(r.integers(120, 300))
                cv2.circle(L, (x, int(r.integers(*hrange))), rad, (*col, 255), -1, cv2.LINE_AA)
                for _k in range(6):
                    cv2.circle(L, (x + int(r.integers(-rad, rad)), int(r.integers(*hrange)) - rad // 2),
                               int(r.integers(8, 20)), (250, 250, 240, 255), -1, cv2.LINE_AA)
            else:
                w = int(r.integers(30, 70))
                cv2.rectangle(L, (x, int(r.integers(*hrange))), (x + w, 1400), (*col, 255), -1)
                for yy in range(int(hrange[0]), 1400, 40):
                    cv2.rectangle(L, (x + 6, yy), (x + w - 6, yy + 12), (240, 200, 80, 255), -1)
        return L

    mid = layer(41, (60, 110, 70), (850, 1000), "hills")
    fg = layer(42, (35, 30, 40), (700, 1050), "pillars")
    sky2 = make_world(3000, 1800, 43, [(250, 220, 200), (240, 150, 120), (60, 40, 80), (255, 255, 255)], 0.8)

    def comp(sx, sy, z=1.0):
        f = camera_view(sky, W, H, 1300 + sx * 0.2, 700 + sy * 0.2, zoom=z)
        for L, k in ((mid, 0.5), (fg, 1.0)):
            lay = camera_view(L, W, H, 1300 + sx * k, 700 + sy * k, zoom=z)
            al = lay[..., 3:4] / 255
            f = f * (1 - al) + lay[..., :3] * al
        return f

    def render(t):
        if t < 4.7:
            sx = prog(t, 0.3, 4.0, "easeInOutCubic") * W
            z = 1 + 3 * prog(t, 4.4, 4.7, "easeInExpo")
            return comp(sx, 0, z)
        z = 1 + 1.5 * (1 - prog(t, 4.7, 5.3, "easeOutExpo"))
        sy = -prog(t, 5.5, 7.5, "easeInOutSine") * 0.5 * H
        f = camera_view(sky2, W, H, 1500, 900 + sy * 0.2, zoom=z)
        for L, k in ((mid, 0.5), (fg, 1.0)):
            lay = camera_view(L, W, H, 2600 + 0, 700 + sy * k, zoom=z)
            al = lay[..., 3:4] / 255
            f = f * (1 - al) + lay[..., :3] * al
        return f

    tr = Track(dur, 5)
    tr.pad(0, 8, [146.8, 220, 293.7], 0.06)
    tr.whoosh(4.3, 4.75, 0.6)
    tr.impact(4.7)
    tr.write(od / "D.wav")
    encode(render, W, H, fps, dur, od / "D.wav", od / "D_parallax.avi", vcodec="mpeg4", acodec="pcm_s16le")
    return {
        "file": "D_parallax.avi", "genre": "2.5D parallax motion graphics", "fps": fps, "size": [W, H],
        "duration": dur, "container": "avi",
        "hard_cuts": [],
        "transitions": [{"type": "zoom transition (zoom in)", "start": 4.4, "end": 5.3, "hidden_cut": 4.7}],
        "camera": [
            {"type": "truck with layer parallax (2.5D)", "camera_direction": "right", "start": 0.3, "end": 4.0,
             "easing": "easeInOutCubic", "layer_speeds": [0.2, 0.5, 1.0]},
            {"type": "pedestal/crane with layer parallax", "camera_direction": "up", "start": 5.5, "end": 7.5,
             "easing": "easeInOutSine", "layer_speeds": [0.2, 0.5, 1.0]},
        ],
        "blur": {"shutter": 0.5, "subsamples": 5, "fast_blur_windows": [[4.4, 5.0]], "direction": "radial"},
        "audio": {"bpm": None, "impacts": [4.7], "whooshes": [[4.3, 4.75]], "silence": []},
        "sync": {"impact_with_visual": 4.7},
    }


# ================================================================= TEST E
def test_e(od):
    W, H, fps, dur = 1280, 720, 30, 10.0
    world = make_world(4200, 3000, 50, [(230, 225, 215), (180, 190, 200), (30, 30, 35), (200, 60, 50),
                                         (40, 120, 200), (240, 190, 50)], 0.9)

    def cam(t):
        cx = 2100 + prog(t, 0.3, 2.3, "easeInOutCubic") * 0.5 * W
        cy = 1500 + prog(t, 2.6, 4.2, "easeInOutQuad") * 0.4 * H
        z = 1 + 0.5 * prog(t, 4.5, 6.5, "easeInOutSine")
        r = -15 * prog(t, 6.8, 8.3, "easeOutCubic")
        return cx, cy, z, r

    def render(t):
        cx, cy, z, r = cam(t)
        return camera_view(world, W, H, cx, cy, z, r)

    tr = Track(dur, 6)
    tr.pad(0, 9.2, [130.8, 196, 261.6], 0.07)
    tr.speech_like(1.0, 3.4)
    tr.impact(4.5)
    tr.write(od / "E.wav")
    encode(render, W, H, fps, dur, od / "E.wav", od / "E_continuous_camera.mp4")
    return {
        "file": "E_continuous_camera.mp4", "genre": "continuous camera movement advertisement", "fps": fps,
        "size": [W, H], "duration": dur, "container": "mp4", "hard_cuts": [], "transitions": [],
        "camera": [
            {"type": "pan", "camera_direction": "right", "start": 0.3, "end": 2.3, "easing": "easeInOutCubic"},
            {"type": "tilt", "camera_direction": "down", "start": 2.6, "end": 4.2, "easing": "easeInOutQuad"},
            {"type": "push in (flat zoom, no parallax)", "start": 4.5, "end": 6.5, "easing": "easeInOutSine",
             "zoom_factor": 1.5},
            {"type": "roll", "content_rotation": "counter-clockwise", "start": 6.8, "end": 8.3,
             "easing": "easeOutCubic", "degrees": 15},
        ],
        "static_after": 8.3,
        "audio": {"bpm": None, "impacts": [4.5], "whooshes": [], "speech_like": [[1.0, 3.4]],
                  "silence": [[9.2, 10.0]]},
        "sync": {"impact_with_visual": 4.5},
    }


def make_vfr(od):
    src = od / "A_product_commercial.mp4"
    out = od / "A_vfr.mkv"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-vf",
                    "select='lt(mod(n\\,10)\\,7)'", "-fps_mode", "vfr", "-c:v", "libx264", "-crf", "20",
                    "-an", str(out)], check=True)
    return {"file": out.name, "expect_vfr": True}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--only")
    a = ap.parse_args()
    od = Path(a.out)
    od.mkdir(parents=True, exist_ok=True)
    gens = {"A": test_a, "B": test_b, "C": test_c, "D": test_d, "E": test_e}
    sel = a.only.split(",") if a.only else list(gens)
    gt_path = od / "ground_truth.json"
    gt = json.loads(gt_path.read_text()) if gt_path.exists() else {}
    for k in sel:
        print(f"rendering test {k} ...", flush=True)
        gt[k] = gens[k](od)
    if "A" in sel:
        gt["A_vfr"] = make_vfr(od)
    for w in od.glob("*.wav"):
        w.unlink()
    gt_path.write_text(json.dumps(gt, indent=2))
    print(f"-> {gt_path}")


if __name__ == "__main__":
    main()
