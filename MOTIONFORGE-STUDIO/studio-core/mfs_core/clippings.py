"""Style 30, "documentary clippings": real photographs and old paintings cut out on bold colour, and a big change on a spoken word every half second.

Snap zooms, a camera shutter, a print that falls away, a flash on the word that matters, words on strips of colour. Drawn by the clippings tool of the
skill, which shares its engine room with style 29: the speech, the pictures and the music are handed over in the same way (see reel.py), and only the
first draft of the film is another.
In the brief:
  colors     "#main,#second" of the brand
  clippings  {"objects": [{"say": "a word", "photo": "name of a picture"}, ..], "sound": "whole" | "voice", "music": false}
"""
import colorsys
import json

from . import reel
from .reel import PUNCT, brand, contrast, shade

NAME = FOLDER = "clippings"
MAIN, SECOND, NIGHT, CREAM = "#ff7426", "#1d3f8c", "#0a1738", "#f6ead2"


def colours(brief):
    """The two of the brand, or this style's own orange and blue."""
    return brand(brief) if reel.HEX.search(str(brief.get("colors") or "")) else [MAIN, SECOND]


def edge(color):
    """The same colour at the dark edge of the picture: deeper and fuller, never grey."""
    h, s, v = colorsys.rgb_to_hsv(*(int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)))
    s, v = (.58, .84) if s < .2 < v and v > .8 else (min(1, s * 1.1 + .12) if s > .05 else s, v * .5)
    return "#" + "".join(f"{round(q * 255):02x}" for q in colorsys.hsv_to_rgb((h - .02) % 1 if h < .15 else h, s, v))


def grounds(main, second):
    """Four grounds that jump from one to the next: (light middle, dark edge, colour of the sun's rays, two strips as (ground, words))."""
    out = []
    for c in (shade(main, .12), second, CREAM, shade(main, -.55)):
        dark = contrast(c, "#ffffff") > contrast(c, "#000000")
        strips = []
        for bg in sorted((main, second, NIGHT, CREAM), key=lambda q: -contrast(q, c)):
            if all(contrast(bg, q) >= 1.6 for q, _ in strips):  # two strips of a scene are told apart
                strips.append((bg, max((NIGHT, CREAM), key=lambda q: contrast(q, bg))))
        out.append((c, edge(c), "rgba(255,240,205,.20)" if dark else "rgba(90,40,10,.13)", strips[:2]))
    return out


def chunks(line, longest=3, letters=13):
    """What stands on one strip: two or three short words that are said together."""
    out = []
    for w in line:
        q = out[-1] if out else None
        if q and len(q) < longest and sum(len(x[0].strip(PUNCT)) + 1 for x in q) + len(w[0].strip(PUNCT)) <= letters and w[1] - q[-1][2] < .3 and q[-1][0][-1:] not in ".,،؛:!?؟":
            q.append(w)
        else:
            out.append([w])
    return out


def _word(n, line, w):
    """w(line,'word',which time) in reel.js: the second a word is said."""
    name = w[0].strip(PUNCT)
    nth = [q[0].strip(PUNCT) for q in line[:line.index(w)]].count(name)
    return f"w({n},{json.dumps(name, ensure_ascii=False)}" + (f",{nth})" if nth else ")")


def shots(n, line, parts, start):
    """The camera: a change on the first word of every strip, close and wide in turn, and one more where nothing is said for a while."""
    first = f"[{start},540,960,1.0,{{fz:1.5,k:6,vz:.06}}]"
    out, last = [first], line[0][1]
    kinds = [(560, 900, 1.5, "{push:.34,vz:.06}"), (540, 960, 1.0, "{fz:1.45,k:7,vz:.05,snd:'snap',g:.9}"), (520, 1060, 1.9, "{fz:.66,k:7,vz:.06}"), (540, 960, 1.04, "{push:.36,vz:-.03}")]
    k = n
    for q in parts[1:]:
        if q[0][1] - last >= .45:
            x, y, z, o = kinds[k % 4]
            out.append(f"[{_word(n, line, q[0])}-.04,{x},{y},{z},{o}]")
            last, k = q[0][1], k + 1
        for w in q[1:]:
            if w[1] - last > 1.3:
                x, y, z, o = kinds[k % 4]
                out.append(f"[{_word(n, line, w)}-.04,{x},{y},{z},{o}]")
                last, k = w[1], k + 1
    return ",\n ".join(out)


def draft(said, brief, photos, logo=None):
    """A first reel.js: shots, strips and changes on their words. Made to be gone through: every scene still needs the thing that acts its line out.
    logo: the colour of its own ground, or "" when it is cut out."""
    G, N = grounds(*colours(brief)), len(said)
    out = ["// The first draft, made by the studio: shots, strips and changes stand on their words. Now let every scene act its line out: see GUIDE.md, step 4.",
           f"const N={N},go=n=>n>N?END:n<2?0:L[n]-.10;          // a scene begins just before its first word, and the next one exactly where it ends",
           f"const END=lineEnd(N)+{'1.5' if logo is None else '2.6'};"]
    for i, (line, s) in enumerate(zip(said, reel.plan(said, brief, photos))):
        n, (g0, g1, sun, strips), parts = i + 1, G[i % 4], chunks(line)
        end = f"go({n + 1})" if n < N else ("END" if logo is None else "lineEnd(N)+.3")
        out += ["", f"// ===== {n}  {' '.join(w[0] for w in line)}"]
        if i and i % 3 == 1:
            out.append(f"shutter(go({n}));")
        out += [f"sc(go({n}),{end},{{g0:'{g0}',g1:'{g1}',lp:[540,760],beam:[.12,.09,.05]}},[\n " + shots(n, line, parts, f"go({n})") + "]);"]
        if i and i % 3 == 1:
            out.append(f"print(go({n})-.05,go({n}),{{x:560,y:1400,w:470,r:{(.12, -.12)[i % 2]},out:.38,dx:{(420, -420)[i % 2]}}});")
        elif i and i % 3 == 2:
            out.append(f"vfx('soft',go({n}),.7);S('suck',go({n}),.7);")
        elif not i:
            out.append("vfx('white',0,.25);")
        out.append(f"rays(raysTx('{sun}'),540,800,2900,{(.22, -.22)[i % 2]});")
        big = s["big"]
        if s["photo"]:
            out.append(f"put(roundTx('{strips[0][0]}'),{{x:540,y:1000,w:1000,sh:.3,box:0,ord:2,z:-.15,drift:8,pop:1,d:.01,t:go({n})}});")
            out.append(f"img('{s['photo']}',{{x:540,y:1010,w:860,mh:1060,ord:12,t:go({n}),pop:1,d:.01,turn:1.1,sh:.5,fn:(t,o)=>{{o.rot=.03*Math.sin(t*1.7)}}}});")
        else:
            out.append(f"put(roundTx('{strips[0][0]}'),{{x:540,y:1000,w:760,sh:.4,box:0,ord:10,drift:10,pop:.8,d:.3,t:go({n})}});  // no picture yet: the thing this line is about stands here")
        if i % 3 == 0 and big[1] - line[0][1] > .55:
            out.append(f"neg({_word(n, line, big)}-.04,'{strips[0][0]}');")
        for j, q in enumerate(parts):
            y, (bg, ink) = (390, 1730)[j % 2], strips[j % 2]
            text = " ".join(w[0].rstrip(".,،؛:") for w in q)
            named = [w[0].strip(PUNCT) for w in line]
            after = f",{{after:{_word(n, line, q[0])}-.01}}" if any(named.count(w[0].strip(PUNCT)) > 1 for w in q) else ""
            leaves = f",x1:{_word(n, line, parts[j + 2][0])}-.25" if j + 2 < len(parts) else ""
            strong = big in q
            out.append(f"bar(wds({n},{json.dumps(text, ensure_ascii=False)}{after}),{{y:{y},fs:{225 if strong else 210},{'cls:' + chr(39) + 'i' + chr(39) + ',' if strong else ''}bg:'{bg}',col:'{ink}',ord:{41 + j}{leaves}}});")
    if logo is not None:
        g0, g1, sun = (logo, shade(logo, -.12), "rgba(255,255,255,.05)") if logo else G[2][:3]
        out += ["", "// ===== the brand", f"shutter(lineEnd(N)+.3);sc(lineEnd(N)+.3,END,{{g0:'{g0}',g1:'{g1}'}},[[lineEnd(N)+.3,540,960,1.0,{{fz:1.4,vz:.04}}]]);",
                f"rays(raysTx('{sun}'),540,900,2900,.2);", "flat('logo',{x:540,y:900,w:680,t:lineEnd(N)+.3,ord:20,sh:0});"]
    return "\n".join([*out, "start(END);", ""])


def hand_over(p, analyses, say=lambda m: None):
    """Write the speech, the pictures and, if there is none yet, a draft into <project>/clippings. Returns (folder, notes)."""
    return reel.hand_over(p, analyses, say, NAME, FOLDER, draft)


def picture(p, analyses, width):
    """The style's picture with this film's own first words on its strips."""
    return reel.picture(p, analyses, width, NAME, strips=(CREAM, NIGHT))
