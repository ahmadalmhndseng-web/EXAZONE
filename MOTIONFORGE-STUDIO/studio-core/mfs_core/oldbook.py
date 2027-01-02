"""Style 37, "paper collage": old book engravings and the client's own pictures, cut out with a white scissor edge, on torn paper, under titles cut out of newspapers.

Drawn by the paper collage kit that comes with the skill (Node and a browser). The speech and the pictures are handed over as for style 29 (see reel.py); only the plan
is another: script.json holds the lines, captions, panel and sounds, art.json the pictures, video.js one scene for each line.
In the brief:
  colors   "#main,#second" of the brand: two papers of the film
  oldbook  {"objects": [{"say": "a word", "photo": "name of a picture"}, ..], "sound": "whole" | "voice", "music": false | "name of a library track", "panel": false}
"""
import json
import re

from . import reel
from .errors import StudioError
from .reel import HEX, PUNCT, brand, contrast

NAME = FOLDER = "oldbook"
TRACK = "jazzhop-lofi"
LEAST, MOST, WORDS = 2.4, 6.5, 16  # seconds and words of a scene
PAPERS = {"cream": "#e9dcc0", "red": "#be2622", "blue": "#789698", "ochre": "#c4763e", "gold": "#d6a03e", "white": "#f4eee0"}


def scenes(said):
    """The lines of the speech in groups, a scene each: a new one after a sentence, as soon as there is enough to show."""
    out = []
    for q in said:
        last = out[-1] if out else None
        if last is None or q[-1][2] - last[0][0][1] > MOST or sum(map(len, last)) + len(q) > WORDS or last[-1][-1][0][-1:] in ".!?؟" and last[-1][-1][2] - last[0][0][1] >= LEAST:
            out.append([q])
        else:
            last.append(q)
    if len(out) > 1 and out[-1][-1][-1][2] - out[-1][0][0][1] < 1.2:  # too short to stand alone
        out[-2] += out.pop()
    return out


def papers(brief):
    """(the grounds that follow each other, extra papers for art.json)."""
    if not HEX.search(str(brief.get("colors") or "")):
        return ["cream", "red", "blue", "ochre"], {}
    own = dict(zip(("main", "second"), brand(brief)))
    return ["cream", "main", "white", "second"], {k: [int(c[i:i + 2], 16) for i in (1, 3, 5)] for k, c in own.items()}


def ink(paper, extra):
    """Letters on a paper: light on a dark one, dark on a light one."""
    c = "#%02x%02x%02x" % tuple(extra[paper]) if paper in extra else PAPERS[paper]
    return max("#f6ecd8", "#1d1b1c", key=lambda k: contrast(k, c))


def plan(said, brief, photos):
    """[{"lines", "title": (words, second in the scene), "label": the same or None, "photo"}, ..]"""
    flat = iter(reel.plan(said, brief, photos))
    out = []
    for i, group in enumerate(scenes(said)):
        rows, start = [next(flat) for _ in group], group[0][0][1]
        at = lambda w: max(0.1, round(w[1] - start + (.16 if i else start) - .04, 2))
        big = []
        for line, s in zip(group, rows):
            k = line.index(s["big"])
            pair = line[max(0, k - 1):k + 1] if len(s["big"][0].strip(PUNCT)) < 7 and line[max(0, k - 1)][0][-1:] not in ".,،؟!" else [s["big"]]
            big.append((" ".join(w[0].strip(PUNCT) for w in pair), at(pair[0])))
        k = next((n for n, (text, _) in enumerate(big) if len(text) > 4), 0)  # "well," is no title
        photo = next((s["photo"] for s in rows if s["photo"]), None)
        out.append({"lines": group, "title": big[k], "label": big[-1] if k < len(big) - 1 else None, "photo": photo})
    return out


def script(said, brief, photos, logo=None):
    """A first script.json. "say" holds the spoken words, "..." where the caption changes; only "caption" is seen."""
    way, lines = brief.get(NAME) or {}, []
    for n, s in enumerate(plan(said, brief, photos), 1):
        rows = [" ".join(w[0] for w in q) for q in s["lines"]]
        number = next(iter(re.findall(r"\d[\d.,]*%?", " ".join(rows))), str(n))
        sounds = [["paper-flick", s["title"][1], 2, .07]] + ([["pop", s["label"][1]]] if s["label"] else [])
        lines.append({"say": " ... ".join(r.replace("...", "") for r in rows), "caption": [r.strip(" .,،؛") for r in rows], "beat": s["title"][0], "from": ["", ""],
                      "headline": " ".join(rows[0].split()[:4]).strip(PUNCT), "number": number, "sub": (s["label"] or s["title"])[0], "sounds": sounds})
    data = {"music": TRACK, "music_from": 0, "tail": 1.4 if logo is None else 2.6, "panel": way.get("panel", True), "loop": logo is None}
    return json.dumps(data, ensure_ascii=False, indent=1)[:-2] + ',\n "lines": [\n  ' + ",\n  ".join(json.dumps(q, ensure_ascii=False) for q in lines) + "\n ]\n}\n"


def art(brief, photos, logo=None):
    """A first art.json: the client's pictures with a white edge and the papers in the brand's colours."""
    cut = {q: {"file": f"photos/{q}.png", "style": "own", "border": .012} for q in photos}
    if logo is not None:
        cut["logo"] = {"file": "img/logo.png", "style": "own", "border": .02, "whole": True}
    return json.dumps({"size": [1200, 2134], "papers": papers(brief)[1], "cutouts": cut, "pages": {}}, ensure_ascii=False, indent=1) + "\n"


def draft(said, brief, photos, logo=None):
    """A first video.js: every line has its paper, its title on the word, and its picture if there is one. Made to be gone through."""
    grounds, extra = papers(brief)
    q = lambda s: json.dumps(s, ensure_ascii=False)
    rows, out = plan(said, brief, photos), ["// The first draft, made by the studio. Now give every line its own old picture and its own move: see SKILL.md (GUIDE.md), \"Make a new video\".", "window.SCENES=["]
    first = str(brief.get("headline") or "").replace("|", " ").replace("\n", " ").strip() or " ".join(w[0].strip(PUNCT) for w in rows[0]["lines"][0][:3])
    for i, s in enumerate(rows):
        ground, side = grounds[i % 4], (1, -1)[i % 2]
        other = grounds[(i + 1) % 4]
        title, t = (first, -9) if not i else s["title"]
        body = [f"cam(1,1.05,t/d,540,820);bg('{ground}');strip({(1010, 1130, 1060, 980)[i % 4]},H+90,'a{i}','{other}',10,{26 * side});strip(1225,H+90,'b{i}','black',9,{-22 * side});"]
        if s["photo"]:
            enter = "" if not i else "+(1-back(t/.4))*1100"
            body.append(f"spr({q(s['photo'])},540+boil('p{i}',2)[0],850+Math.sin(PT*2)*10{enter},720,{{r:{.03 * side}+Math.sin(PT*1.5)*.03}});")
        else:
            body.append(f"sun(540,850+Math.sin(PT*2)*8,290+Math.sin(PT*3)*8,'{'gold' if ground != 'second' else 'cream'}');  // no picture yet: find_art.py finds an old one, put it here with spr()")
        start = "-9" if not i else f"o+{t}"
        words = title.split()
        if len(title) > 12 and len(words) > 1:  # two rows, so that the scraps stay large
            cut = min(range(1, len(words)), key=lambda k: abs(len(" ".join(words[:k])) - len(" ".join(words[k:]))))
            title = " ".join(words[:cut]) + "|" + " ".join(words[cut:])
        body.append(f"ransom({q(title)},540,{345 if '|' in title else 330},{150 if '|' in title else 190},{start},{{seed:'s{i}',maxw:930}});")
        if s["label"]:
            paper = "white" if ground != "white" else "black"
            body.append(f"label({q(s['label'][0])},{540 + 190 * side},1105,92,o+{s['label'][1]},{{r:{.03 * side},c:'{paper}',ink:'{'#1d1b1c' if paper == 'white' else '#f6ecd8'}'}});")
        if logo is not None and i == len(rows) - 1:  # the brand closes the film, on a paper of its own
            end = f"TM.vo[{i}][1]+.15"
            body += [f"const e={end};if(PT>=e){{const u=eo((PT-e)/.3);torn([[-60,-60],[W+60,-60],[W+60,H*1.02*u],[-60,H*1.02*u]],'end','{'cream' if ground != 'cream' else 'white'}');slapped(e+.25,'logo',540,800,0,()=>{{const m=IM.logo;spr('logo',0,0,Math.min(560,760*m.height/m.width))}})}}"]
        out += [f"// {i + 1}. {' '.join(w[0] for line in s['lines'] for w in line)}", "(t,d)=>{const o=PT-t;" + "\n  ".join(body) + "},"]
    return "\n".join([*out, "];", ""])


def hand_over(p, analyses, say=lambda m: None):
    """Write the speech, the pictures and, if there is none yet, a first plan into <project>/oldbook. Returns (folder, notes)."""
    brief = {**p.data["brief"], "style": NAME}
    if brief.get("aspect") == "16:9":
        raise StudioError("Style 37 is drawn upright, 1080 x 1920. For a wide film choose another style, such as 30 (clippings)")
    out, kept = p.path(FOLDER), {}
    new = not (out / "script.json").exists()
    def make(said, brief, photos, logo):
        kept.update(art=art(brief, photos, logo), video=draft(said, brief, photos, logo))
        return script(said, brief, photos, logo)
    out, notes = reel.hand_over(p, analyses, say, NAME, FOLDER, make, plan_file="script.json")
    notes = [n for n in notes if not n.startswith(("Synthesised", "script.json is a first draft"))]
    bed, wish = out / "music.wav", (brief.get(NAME) or {}).get("music")
    track = "own" if bed.exists() and "music" in p.data["assets"] else (wish if isinstance(wish, str) and wish != "none" else TRACK) if bed.exists() else "none"
    if track != "own":
        bed.unlink(missing_ok=True)
    if new:
        for f, text in (("art.json", kept["art"]), ("video.js", kept["video"])):
            if not (out / f).exists():
                (out / f).write_text(text, encoding="utf-8")
        f = out / "script.json"
        f.write_text(f.read_text(encoding="utf-8").replace(f'"music": "{TRACK}"', f'"music": "{track}"', 1), encoding="utf-8")
        notes.append(f"script.json, art.json and video.js are a first draft. Music: {track}. Every line still needs its old picture, and the panel its source and its real numbers: now they only count the scenes")
    return out, notes


def picture(p, analyses, width):
    """The style's picture with this film's own first words on two scraps."""
    return reel.picture(p, analyses, width, NAME, strips=("#f4eee0", "#1d1b1c"))
