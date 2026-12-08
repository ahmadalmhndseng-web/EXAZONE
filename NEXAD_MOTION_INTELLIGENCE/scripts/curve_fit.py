#!/usr/bin/env python3
"""47.4 MOTION CURVE RECONSTRUCTION - easing family + cubic-Bezier fitting.

Library used by analyze_motion.py / analyze_typography.py, and a CLI:

  python3 curve_fit.py --values "0,0.05,0.2,..."        # equally spaced samples
  python3 curve_fit.py --csv track.csv --col x           # column of a CSV (t,x,...)

Input is any 1-D property sampled over time (position, scale, rotation,
opacity). It is normalised to progress p(u), u in [0,1], p(0)=0 and
p(end)=1 (the settled value), then compared against easing families.

What is MEASURED: the samples, peak velocity time, overshoot amount,
settle time. What is ESTIMATED: the easing family and Bezier control points
(a best fit of a model to sampled data - not the original keyframes).
"""
from __future__ import annotations

import argparse
import json
import math
import sys

import numpy as np


# ----------------------------------------------------------------- families
def _in_pow(p):
    return lambda u: u ** p


def _out_pow(p):
    return lambda u: 1 - (1 - u) ** p


def _inout_pow(p):
    return lambda u: np.where(u < 0.5, 0.5 * (2 * u) ** p, 1 - 0.5 * (2 * (1 - u)) ** p)


def _sine_inout(u):
    return 0.5 - 0.5 * np.cos(np.pi * u)


def _expo_out(u):
    return np.where(u >= 1, 1.0, 1 - 2 ** (-10 * u))


def _expo_in(u):
    return np.where(u <= 0, 0.0, 2 ** (10 * u - 10))


def _expo_inout(u):
    return np.where(u < 0.5, 2 ** (20 * u - 10) / 2, (2 - 2 ** (-20 * u + 10)) / 2)


def _back_out(s=1.70158):
    return lambda u: 1 + (s + 1) * (u - 1) ** 3 + s * (u - 1) ** 2


def _back_in(s=1.70158):
    return lambda u: (s + 1) * u ** 3 - s * u ** 2


def _elastic_out(u):
    c4 = (2 * np.pi) / 3
    return np.where(u <= 0, 0, np.where(u >= 1, 1, 2 ** (-10 * u) * np.sin((u * 10 - 0.75) * c4) + 1))


FAMILIES = {
    "linear": (lambda u: u, "linear", "Linear"),
    "easeInQuad": (_in_pow(2), "cubic-bezier(0.11, 0, 0.5, 0)", "Ease In"),
    "easeInCubic": (_in_pow(3), "cubic-bezier(0.32, 0, 0.67, 0)", "Ease In"),
    "easeInQuart": (_in_pow(4), "cubic-bezier(0.5, 0, 0.75, 0)", "Ease In"),
    "easeInExpo": (_expo_in, "cubic-bezier(0.7, 0, 0.84, 0)", "Exponential"),
    "easeOutQuad": (_out_pow(2), "cubic-bezier(0.5, 1, 0.89, 1)", "Ease Out"),
    "easeOutCubic": (_out_pow(3), "cubic-bezier(0.33, 1, 0.68, 1)", "Ease Out"),
    "easeOutQuart": (_out_pow(4), "cubic-bezier(0.25, 1, 0.5, 1)", "Ease Out"),
    "easeOutExpo": (_expo_out, "cubic-bezier(0.16, 1, 0.3, 1)", "Exponential"),
    "easeInOutSine": (_sine_inout, "cubic-bezier(0.37, 0, 0.63, 1)", "Ease In Out"),
    "easeInOutQuad": (_inout_pow(2), "cubic-bezier(0.45, 0, 0.55, 1)", "Ease In Out"),
    "easeInOutCubic": (_inout_pow(3), "cubic-bezier(0.65, 0, 0.35, 1)", "Ease In Out"),
    "easeInOutQuart": (_inout_pow(4), "cubic-bezier(0.76, 0, 0.24, 1)", "Ease In Out"),
    "easeInOutExpo": (_expo_inout, "cubic-bezier(0.87, 0, 0.13, 1)", "Exponential"),
    "easeOutBack": (_back_out(), "cubic-bezier(0.34, 1.56, 0.64, 1)", "Back"),
    "easeInBack": (_back_in(), "cubic-bezier(0.36, 0, 0.66, -0.56)", "Back"),
    "easeOutElastic": (_elastic_out, None, "Elastic"),
}

GSAP_NAMES = {
    "linear": "none", "easeInQuad": "power1.in", "easeInCubic": "power2.in",
    "easeInQuart": "power3.in", "easeInExpo": "expo.in", "easeOutQuad": "power1.out",
    "easeOutCubic": "power2.out", "easeOutQuart": "power3.out", "easeOutExpo": "expo.out",
    "easeInOutSine": "sine.inOut", "easeInOutQuad": "power1.inOut",
    "easeInOutCubic": "power2.inOut", "easeInOutQuart": "power3.inOut",
    "easeInOutExpo": "expo.inOut", "easeOutBack": "back.out(1.7)", "easeInBack": "back.in(1.7)",
    "easeOutElastic": "elastic.out(1, 0.3)",
}


def spring(u, zeta, omega):
    """Damped spring step response normalised to settle at 1 over u in [0,1]."""
    t = u
    if zeta < 1:
        wd = omega * math.sqrt(1 - zeta ** 2)
        return 1 - np.exp(-zeta * omega * t) * (np.cos(wd * t) + zeta * omega / wd * np.sin(wd * t))
    return 1 - np.exp(-omega * t) * (1 + omega * t)


# ----------------------------------------------------------------- bezier
def bezier_eval(u: np.ndarray, x1, y1, x2, y2) -> np.ndarray:
    """CSS cubic-bezier(x1,y1,x2,y2) evaluated at progress-of-time u."""
    u = np.clip(np.asarray(u, float), 0, 1)
    lo = np.zeros_like(u)
    hi = np.ones_like(u)

    def bx(s):
        return 3 * (1 - s) ** 2 * s * x1 + 3 * (1 - s) * s ** 2 * x2 + s ** 3

    for _ in range(40):  # bisection on parameter s (x(s) monotone for x in [0,1])
        mid = (lo + hi) / 2
        m = bx(mid) < u
        lo = np.where(m, mid, lo)
        hi = np.where(m, hi, mid)
    s = (lo + hi) / 2
    return 3 * (1 - s) ** 2 * s * y1 + 3 * (1 - s) * s ** 2 * y2 + s ** 3


def _nelder_mead(f, x0, step=0.1, iters=300, tol=1e-7):
    n = len(x0)
    pts = [np.array(x0, float)]
    for i in range(n):
        p = np.array(x0, float)
        p[i] += step
        pts.append(p)
    vals = [f(p) for p in pts]
    for _ in range(iters):
        order = np.argsort(vals)
        pts = [pts[i] for i in order]
        vals = [vals[i] for i in order]
        if abs(vals[-1] - vals[0]) < tol:
            break
        c = np.mean(pts[:-1], axis=0)
        xr = c + (c - pts[-1])
        fr = f(xr)
        if fr < vals[0]:
            xe = c + 2 * (c - pts[-1])
            fe = f(xe)
            pts[-1], vals[-1] = (xe, fe) if fe < fr else (xr, fr)
        elif fr < vals[-2]:
            pts[-1], vals[-1] = xr, fr
        else:
            xc = c + 0.5 * (pts[-1] - c)
            fc = f(xc)
            if fc < vals[-1]:
                pts[-1], vals[-1] = xc, fc
            else:
                for i in range(1, len(pts)):
                    pts[i] = pts[0] + 0.5 * (pts[i] - pts[0])
                    vals[i] = f(pts[i])
    i = int(np.argmin(vals))
    return pts[i], vals[i]


def fit_bezier(u: np.ndarray, p: np.ndarray):
    def clampx(v):
        return [min(1, max(0, v[0])), v[1], min(1, max(0, v[2])), v[3]]

    def cost(v):
        v = clampx(v)
        return float(np.mean((bezier_eval(u, *v) - p) ** 2))

    best = None
    for x1 in (0.1, 0.3, 0.5, 0.7):
        for y1 in (0.0, 0.5, 1.0, 1.5):
            for x2 in (0.3, 0.5, 0.7, 0.9):
                for y2 in (0.0, 0.5, 1.0):
                    c = cost([x1, y1, x2, y2])
                    if best is None or c < best[1]:
                        best = ([x1, y1, x2, y2], c)
    v, c = _nelder_mead(cost, best[0], step=0.08)
    v = clampx(v)
    return [round(float(x), 3) for x in v], math.sqrt(cost(v))


# ----------------------------------------------------------------- analysis
def normalise(values: np.ndarray):
    """Map samples to progress 0..1 (start -> 0, settled end -> 1)."""
    v = np.asarray(values, float)
    n = len(v)
    start = float(v[0])
    tail = v[max(1, int(n * 0.9)):] if n >= 10 else v[-1:]
    rough_span = float(v[-1] - start) or 1e-9
    # settled tail (flat) -> robust median; still-moving tail -> last sample
    end = float(np.median(tail)) if np.ptp(tail) < 0.03 * abs(rough_span) else float(v[-1])
    span = end - start
    if abs(span) < 1e-9:
        return None, 0.0
    return (v - start) / span, span


def describe_progress(u: np.ndarray, p: np.ndarray) -> dict:
    vel = np.gradient(p, u)
    peak_i = int(np.argmax(np.abs(vel)))
    over = float(np.max(p) - 1.0)
    under = float(-np.min(p))
    settle_u = None
    outside = np.where(np.abs(p - 1) > 0.02)[0]
    if len(outside):
        last = outside[-1]
        settle_u = float(u[min(last + 1, len(u) - 1)])
    return {
        "peak_velocity_at": round(float(u[peak_i]), 3),
        "peak_velocity_rel": round(float(np.abs(vel[peak_i])), 3),
        "overshoot": round(over, 4) if over > 0.01 else 0.0,
        "anticipation": round(under, 4) if under > 0.01 else 0.0,
        "settle_at": round(settle_u, 3) if settle_u is not None else None,
        "accel_fraction": round(float(u[peak_i]), 3),
        "decel_fraction": round(1 - float(u[peak_i]), 3),
    }


def fit_curve(values, times=None, min_samples: int = 5) -> dict | None:
    v = np.asarray(values, float)
    if len(v) < min_samples:
        return None
    if times is None:
        u = np.linspace(0, 1, len(v))
    else:
        t = np.asarray(times, float)
        u = (t - t[0]) / max(1e-9, t[-1] - t[0])
    p, span = normalise(v)
    if p is None:
        return None
    scores = []
    for name, (fn, css, family) in FAMILIES.items():
        rmse = float(np.sqrt(np.mean((np.asarray(fn(u), float) - p) ** 2)))
        scores.append((rmse, name, css, family))
    # damped spring grid
    best_spring = None
    for zeta in (0.15, 0.25, 0.35, 0.5, 0.7, 0.9):
        for omega in (6, 8, 10, 12, 15, 20, 25):
            rmse = float(np.sqrt(np.mean((spring(u, zeta, omega) - p) ** 2)))
            if best_spring is None or rmse < best_spring[0]:
                best_spring = (rmse, zeta, omega)
    scores.append((best_spring[0], "dampedSpring", None, "Damped Spring" if best_spring[1] < 1 else "Spring"))
    scores.sort(key=lambda s: s[0])
    bez, bez_rmse = fit_bezier(u, p)
    shape = describe_progress(u, p)
    best = scores[0]
    # Prefer the simpler named family if the difference is tiny
    gap = scores[1][0] - best[0]
    conf = "high" if best[0] < 0.02 and gap > 0.004 else ("medium" if best[0] < 0.05 else "low")
    out = {
        "evidence": "estimated (model fit to measured samples)",
        "samples": int(len(v)),
        "span": round(float(span), 4),
        "best_family": best[1],
        "family_group": best[3],
        "family_rmse": round(best[0], 4),
        "runner_up": [{"name": s[1], "rmse": round(s[0], 4)} for s in scores[1:4]],
        "css": best[2],
        "gsap": GSAP_NAMES.get(best[1]),
        "bezier_fit": {"cubic_bezier": bez, "rmse": round(bez_rmse, 4),
                       "css": f"cubic-bezier({bez[0]}, {bez[1]}, {bez[2]}, {bez[3]})"},
        "shape": shape,
        "confidence": conf,
    }
    if best[1] == "dampedSpring":
        out["spring"] = {"damping_ratio": best_spring[1], "omega_rel": best_spring[2],
                         "note": "omega relative to normalised duration"}
    if shape["overshoot"] > 0.01:
        out["note"] = ("overshoot present - a single cubic-bezier with y>1 or a spring/back ease "
                       "reproduces it; check bezier rmse before choosing.")
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--values", help="comma-separated samples")
    ap.add_argument("--csv")
    ap.add_argument("--col", default=None)
    a = ap.parse_args()
    times = None
    if a.values:
        vals = [float(x) for x in a.values.split(",")]
    elif a.csv:
        import csv
        with open(a.csv) as fh:
            rows = list(csv.DictReader(fh))
        col = a.col or [k for k in rows[0] if k not in ("t", "time")][0]
        vals = [float(r[col]) for r in rows]
        if "t" in rows[0]:
            times = [float(r["t"]) for r in rows]
    else:
        ap.error("give --values or --csv")
    print(json.dumps(fit_curve(vals, times), indent=2))


if __name__ == "__main__":
    main()
