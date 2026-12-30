"""Style 31, "documentary in depth": every scene is a small world of pictures standing at different depths, and one camera flies through it.

It begins on a detail and falls back fast, a scene turns out to be a photo in an old file, words pile up in the dark, a red light opens. Drawn by the depth tool
of the skill; the speech, the pictures and the music are handed over as for styles 29 and 30 (see reel.py), and only the first draft of the film is another.
In the brief:
  colors  "#main,#second": the main colour is on name plates, lines and the last light, the second is the marker
  depth   {"objects": [{"say": "a word", "photo": "name of a picture"}, ..], "sound": "whole" | "voice", "music": false}
"""
import json

from . import reel
from .reel import PUNCT, brand, contrast, light, shade

NAME = FOLDER = "depth"
MAIN, SECOND = "#d8232a", "#ffe14a"


def colours(brief):
    """The two of the brand, or this style's own red and marker yellow."""
    return brand(brief) if reel.HEX.search(str(brief.get("colors") or "")) else [MAIN, SECOND]


def dark(color):
    """The brand colour as the wall of a dark room."""
    return next(c for k in range(0, 100, 4) if contrast(c := shade(color, -k / 100), "#f6ecd8") >= 11 or k > 95)


def marker(color):
    """A marker lies over black letters: it has to be light."""
    return next(c for k in range(0, 100, 5) if light(c := shade(color, k / 100)) and contrast(c, "#1d1712") >= 8 or k > 90)


def scenes(said, plans):
    """What each line becomes. No two neighbours alike: few words pile up as a column, a longer line is read in the file, what has a picture stands in a room."""
    out = []
    for i, (line, s) in enumerate(zip(said, plans)):
        want = ["room"] if not i else ["light" if i == len(said) - 1 else "room"] if s["photo"] else ["column", "file"] if len(line) <= 4 else ["file", "column"]
        want += ["file", "room", "column"]
        out.append(next(k for k in want if not out or k != out[-1] and not (k == "column" and len(line) > 6)))
    return out


def _on(n, line, w):
    """w(line,'word',which time) in reel.js: the second a word is said."""
    name = w[0].strip(PUNCT)
    nth = [q[0].strip(PUNCT) for q in line[:line.index(w)]].count(name)
    return f"w({n},{json.dumps(name, ensure_ascii=False)}" + (f",{nth})" if nth else ")")


def _rows(line, most=22):
    """A sentence in lines of a file."""
    out = []
    for w in (q[0] for q in line):
        if out and len(out[-1]) + len(w) < most:
            out[-1] += " " + w
        else:
            out.append(w)
    return out[:4]


def draft(said, brief, photos, logo=None):
    """A first reel.js: rooms, files, columns and a last light, each on its words. Made to be gone through: every line still needs the world it happens in.
    logo: the colour of its own ground, or "" when it is cut out."""
    (main, second), plans = colours(brief), reel.plan(said, brief, photos)
    wall, pen, plate = dark(main), marker(second), main if contrast(main, "#ffffff") >= 3 else shade(main, -.35)
    kinds, N = scenes(said, plans), len(said)
    out = ["// The first draft, made by the studio: a world for every line, and a camera that falls back from a detail. Now build each world for what its line says: see GUIDE.md, step 4.",
           f"const N={N},go=n=>n>N?{'END' if logo is None else 'lineEnd(N)+.35'}:n<2?0:L[n]-.12;          // a scene begins just before its first word",
           f"const END=lineEnd(N)+{'1.1' if logo is None else '2.6'};let prev=null;"]
    q = json.dumps
    for i, (line, s, kind) in enumerate(zip(said, plans, kinds)):
        n, big, side = i + 1, s["big"], (1, -1)[i % 2]
        name = big[0].strip(PUNCT)
        a, b = f"go({n})", f"go({n + 1})"
        out += ["", f"// ===== {n}  {' '.join(w[0] for w in line)}", "{"]
        if kind == "file":
            rows = _rows(line)
            hit = next(j for j, r in enumerate(rows) if name in r or j == len(rows) - 1)
            words = " ".join(w[0] for x in said for w in x)
            out += [f"const s=scene({a},{b},{{bg:'#120b08',ap:22,look:{{con:1.1,bloom:.3,vg:.55}}}});",
                    f"put(wallTx('{shade(wall, -.35)}',{{light:0}}),{{w:3700,z:-80}});",
                    f"const sheet=put(page({{over:{q(str(n))},head:{q(rows, ensure_ascii=False)},body:{q(words, ensure_ascii=False)},w:1400,h:2000,at:[60,{640 + 170 * (len(rows) - 1)},720,1080]}}),{{w:1500,x:CX,y:CY+40,z:0,sh:.55,sz:40,sb:34}});",
                    f"const P={{x:CX-305,y:CY+{190 + 90 * (len(rows) - 1)},w:700,z:3}},ph=portal(prev,null,{{...P,wide:.8,fn:(t,o)=>{{o.sat=1-sm((t-{a}-.15)/.4)}}}}),c0=portalStart(ph);     // the scene before is a photo on the page. shape('name') cuts it to the outline of a picture",
                    f"s.cam=pull({{t:{a},from:{{x:c0.x,y:c0.y,d:c0.d}},to:{{x:0,y:30,d:2080,r:{-.04 * side}}},k:4.6,drift:{{d:-60,r:.012}}{"" if n < N and kinds[n] == "file" else f",leave:{{t:{b},d:700,b:10}}"}}});",
                    f"marker(sheet,{hit},{_on(n, line, big)}-.05,{{c:'{pen}'}});fx('whoosh',{a},.9);S('deep',{a}+.1,1);prev=s;"]
        elif kind == "column":
            out += [f"prev=scene({a},{b},{{bg:'#080808',ap:40,enter:{{kind:'sheet',d:.42}},look:{{dust:.8,vg:.6}},cam:pull({{t:{a},from:{{d:700,r:{.1 * side},b:18}},to:{{d:1500}},k:4,drift:{{d:-70}}}})}});",
                    f"put(wallTx('{wall}',{{light:.13}}),{{w:2900,z:-700}});",
                    f"column([{','.join(f'[{q(w[0], ensure_ascii=False)},{_on(n, line, w)}]' for w in line)}],{{y:{min(1260, 960 + 100 * (len(line) - 1))},fs:{230 if len(line) > 4 else 270},face:'i',col:'#f6ecd8',max:900}});fx('whoosh',{a},.7);"]
        else:
            red, last = kind == "light", n == N
            enter = f",enter:{{kind:'iris',d:.5,glow:'{plate}'}}" if red else ",enter:{kind:'ink',d:.5}" if i and kinds[i - 1] == "column" else ""
            leave = "" if not last and kinds[i + 1] == "file" else f",leave:{{t:END,d:900,b:16,for:.4}}" if last and logo is None else f",leave:{{t:{b},d:760,b:10}}"
            out += [f"const hit={_on(n, line, big)}-.04,A=pull({{t:{a},from:{{d:{240 if not i else 480},x:{-60 * side},y:120,b:22}},to:{{d:2000}},k:3.4,drift:{{d:-45}}}}),B=pull({{t:hit,from:{{d:820,x:{90 * side},r:{.1 * side},b:10}},to:{{d:1500,y:60}},k:4.2,drift:{{d:28,yaw:{.03 * side}}}{leave}}});",
                    f"prev=scene({a},{b},{{bg:'#080606',cam:t=>t<hit?A(t):B(t){enter},look:{{dust:.8,bloom:.8,vg:.55{',dcol:[1,.5,.35]' if red else ''}}}}});jolt(hit,{{con:1.2}},.6);",
                    f"put(wallTx('{shade(wall, -.3) if red else wall}',{{light:{0 if red else .16}}}),{{w:4200,z:-900}});put(glowTx('{plate if red else '#ffdfae'}',{.75 if red else .5}),{{w:2600,y:760,z:-700,mode:'add'}});"]
            if s["photo"]:
                out += [f"img('{s['photo']}',{{w:900,x:CX,y:1060,z:0,sh:.5,sx:70,sy:90,sz:160,sb:50,fn:(t,o)=>{{o.rz=.02*Math.sin(t*1.4)}}}});",
                        f"img('{s['photo']}',{{w:1500,x:CX{'+-'[side < 0]}900,y:1500,z:560,gain:.25,sat:.4}});            // the same thing once more, dark and close to the lens: put something else of its world here"]
            else:
                out.append(f"put(wordTx({q(name[:1], ensure_ascii=False)},{{fs:900,face:'i',col:'{plate}'}}),{{w:900,x:CX,y:900,z:-200}});            // no picture yet: the thing this line is about stands here")
            out.append(f"tag({q(name, ensure_ascii=False)},hit+.05,{{x:CX,y:1640,z:200,rz:{-.04 * side},fs:130,bg:'{plate}'}});S('deep',{a}+.12,1.1);S('deep',hit,1.2);fx('thump',hit,1);")
        out.append("}")
    if logo is not None:
        ground = logo or ("#f4ead8" if light(main) else wall)
        out += ["", "// ===== the brand", f"scene(lineEnd(N)+.35,END,{{bg:'{ground}',enter:{{kind:'iris',d:.5,glow:'{plate}'}},look:{{dust:.3,bloom:.1,vg:.25,con:1}},cam:pull({{t:lineEnd(N)+.35,from:{{d:700,b:14}},to:{{d:1500}},k:4,drift:{{d:-40}}}})}});",
                "img('logo',{w:680,x:CX,y:900,flat:1});S('suck',lineEnd(N)+.5,1);fx('thump',lineEnd(N)+.6,1);"]
    return "\n".join([*out, "start(END);", ""])


def hand_over(p, analyses, say=lambda m: None):
    """Write the speech, the pictures and, if there is none yet, a draft into <project>/depth. Returns (folder, notes)."""
    return reel.hand_over(p, analyses, say, NAME, FOLDER, draft)


def picture(p, analyses, width):
    """The style's picture with this film's own first words on a name plate."""
    return reel.picture(p, analyses, width, NAME, strips=("#d8232a", "#ffffff"))
