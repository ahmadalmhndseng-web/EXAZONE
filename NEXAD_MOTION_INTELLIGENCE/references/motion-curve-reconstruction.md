# Motion Curve Reconstruction (47.4)

## Inputs
Per-frame samples (measured) of position, scale, rotation, opacity/contrast or text reveal fraction, with source timestamps.

## Method (`scripts/curve_fit.py`)
1. Normalise to 0..1 progress (start = first sample; end = settled tail median if the tail is flat, else final sample).
2. Fit named families (linear; Quad/Cubic/Quart/Expo/Sine in/out/inOut; Back; Elastic) and a damped-spring grid -> best family + runner-up with RMSE.
3. Free cubic-Bezier fit (Nelder-Mead) -> `cubic-bezier(x1, y1, x2, y2)` with RMSE.
4. Shape descriptors: peak-velocity time, overshoot, anticipation, settle time.

```
python3 scripts/curve_fit.py --values "0,0.05,0.2,0.5,0.8,0.95,1"
python3 scripts/curve_fit.py --csv track.csv --col x      # columns t,x,...
```

## Reading the result
- RMSE < 0.02 with a clear runner-up gap -> high confidence; neighbouring powers (Quad vs Cubic) are often within noise - treat the **family group** (ease-in-out, ease-out, overshoot) as the reliable part.
- Overshoot > 0.05 -> Back or spring; oscillation -> Elastic / spring.
- Short moves (< 8 samples) -> low confidence.
- Fits describe the *2-D sampled result*, not the original keyframes (an After Effects graph with custom influence can produce any of these).

## Output formats
CSS `cubic-bezier()`, GSAP ease name (`power2.inOut` = easeInOutCubic, `back.out(1.7)`, `expo.out`), AE: convert Bezier handles to influence (x1*100 % outgoing, (1-x2)*100 % incoming).
