# A new object

Write `<project>/objects.py`. It is read after the ready ones, and everything from `scripts/stage.py` is there without an import.

```python
@thing('cup', 2.0)   # a hot drink: the cup lands, the steam rises
def _():
    g = group(); steam = []
    def parts():
        cyl(.75, 1.5, (0, 0, .85), P, r2=1.0, bev=.06)          # the cup, wider at the top
        cyl(.9, .04, (0, 0, 1.58), DK, bev=.01)                 # the drink
        tor(.42, .11, (1.12, 0, .95), P, (pi/2, 0, 0))          # the handle
        cyl(1.35, .1, (0, 0, .06), W, bev=.04)                  # the saucer
    into(g, parts)
    def upd(t):
        clear(steam); steam.clear()
        g.location.z = 4 * (1 - bounce(ph(t, 0, .55)))
        k = ph(t, 1.5*B, .8)
        if k > 0:
            for s in (-.35, .1, .5):
                steam.extend(made(lambda: tube([(s + .14*sin(i*.9 + t*4 + s*5), 0, 1.75 + i*.14*k) for i in range(9)], .06, W if DARK else PL)))
    return upd
```

* `@thing(name, pose)`: `pose` is the second of the movement that makes the slide, and the moment the reel starts with if the
  object is the cover.
* The function builds once and returns `upd(t)`, which places everything for the second `t`. Same `t`, same picture: no state
  from the last call; random numbers at the start, or from `random.Random(int(t*15))`.
* Space: the podium is z = 0, the camera looks along +y, the front is at negative y. Good are 2.5 to 3.2 high and up to 3.5
  wide. In the reel the ribbon covers the right from about x = 0 and z = 2.9 upwards: put the part that matters left or lower.
* `B` is one beat in seconds. Land, hit and change on beats. Easing: `ph(t, start, length)` gives 0 to 1, then `bounce` to
  fall, `back` to pop, `out` to slow down.
* Shapes: `box cyl sph bowl tor tube shape`, `text` for Latin letters and numbers, `label(i, width, place)` for
  `args.labels[i]` with Arabic joined, `decal` for a picture. Put parts in a group with `into(g, lambda: (...))`, give a group
  inside another `parent=g`.
* Colours: `P` main, `PL` soft, `W` white, `DK` dark, `CH` chrome, `GL` glass, `GLOW` shining; `mat('#rrggbb')` for another.
  On dark slides white and main show best, on light ones main and dark. Chrome in small amounts makes it look costly.
* Things made anew on every call (steam, sparks): `clear(list); list.clear(); list.extend(made(lambda: ...))`.
* Round edges make it look real: `bev` at least 0.03. Two faces at the same height flicker: 0.01 apart.
* With glass set `"glass": true` in the scene.

Look with `make.py look --only N`, then `make.py moves --only N`. Sounds for it go in the scene as `sfx`.

What the thing looks like in one second counts, not how exact it is: three or four clear shapes, one of them very large, one
detail that tells the joke. Brand names and characters of others are not drawn.
