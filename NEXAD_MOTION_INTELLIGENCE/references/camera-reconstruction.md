# Camera Reconstruction (47.3)

## What is measured
Per frame pair, at analysis resolution:
- Lucas-Kanade tracks on `goodFeaturesToTrack` corners, forward-backward checked, initialised by phase correlation.
- RANSAC `estimateAffinePartial2D` -> similarity transform: **tx, ty** (fraction of width/height per second), **scale** (zoom per second), **roll** (deg/s), inlier ratio, grid coverage.
- **Parallax index** = median residual of inliers / median motion. Near 0 = planar motion (pan/tilt/zoom or flat artwork); high = depth (dolly/truck/orbit/real 3-D).
- **Layer speeds**: histogram of per-point speeds normalised to the 90th percentile; separated peaks = discrete 2.5D layers.

## Segmenting moves
Combined edge-speed series -> split at valleys below 35 % of neighbouring peaks -> extend over ease tails to 3 % of peak. A segment is **reliable** only if inliers cover >= 35 % of a 6x6 grid and mean luma > 0.08; otherwise its motion is reported as `element_motion_without_camera` (flat/dark backgrounds where whole-frame motion cannot be measured).

## Labels and how they are distinguished
| Label | Image evidence |
|---|---|
| static / locked-off | |t|, zoom, roll under threshold; any motion is element-only |
| pan / truck (horizontal) | dominant tx. Low parallax -> "pan (or truck on flat subject)"; parallax present -> truck |
| tilt / pedestal (vertical) | dominant ty, same parallax split |
| push in / pull out (dolly) | scale change **with** parallax (near content grows faster) |
| zoom in / out (optical or digital) | scale change **without** parallax. Digital zoom additionally loses detail: falling Laplacian variance at constant subject |
| roll | rotation term; reported as content rotation direction plus the implied camera roll |
| whip pan | very high tx peak with directional blur, often hiding a cut |
| orbit (candidate) | horizontal translation + opposing background/foreground motion + parallax |
| crane | vertical translation + parallax + scale change |
| layer parallax / 2.5D | >= 2 discrete speed layers, each internally planar |
| tracking | ROI (`--track X Y W H T`) stays near frame position while background moves |

**Object motion vs camera motion:** camera = coherent motion of most of the frame (inliers); objects = residual regions (plate difference in locked-off stretches).
**Parallax vs zoom:** zoom scales all depths equally; parallax gives depth-dependent displacement.

## Never claimed
Focal length, sensor size, lens model, camera height, rig type, real-world distances. Speeds are in frame units. Movement names are labelled *estimated*.

## Recreating a move
Use the segment's start/end, displacement (fraction of frame), and easing fit: e.g. "truck right 0.42 W over 2.97 s, easeInOutCubic, 3 layers at 0.15/0.55/0.95 relative speed" -> AE: parent layers to a null with z-depths spaced so the speeds match; Remotion/GSAP: translateX per layer = speed x distance.
