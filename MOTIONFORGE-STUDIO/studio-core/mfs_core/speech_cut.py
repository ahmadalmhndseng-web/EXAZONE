"""What is said, put in order before the editing: silences, retakes and stutters out, the best sentence first.

`propose` writes a plan that a person or Claude reads and changes; `apply` turns the plan into cuts. One line for each sentence, in the order of the film:

    > s1 22.30-25.10 | [بس] شقد إحنا نعرف عن الناس؟   # hook
      s1 0.52-4.33 | ماك بوك برو وماك بوك إير
    x s1 9.10-11.00 | هسه موجود هسه   # said again right after
    ? s1 12.00-14.20 | عندنا أحسن سعر   # much like what follows: once is enough?

">" opens the film, "x" is left out, "?" is kept but should be looked at. [Words in brackets] are cut out of the line. Move a line to move what is said,
split it in two by writing it twice with a part of the words. Lines that begin with # are only remarks.
"""
import re
from difflib import SequenceMatcher

import numpy as np

from mfs_footage import editing, speech

from . import jsonio
from .director import PAUSE, norm
from .errors import StudioError
from .media import read_audio

END = ".!?؟"
_n = lambda text: {norm(w) for w in text.split()}
FILLER = re.compile(r"(ا{2,}م*|[اe]?م{2,}|اه+|ايه+م+|ه?m{2,}|u+h+m*|u+m+|e+r+m*|a+h+)", re.I)
TWICE = _n("جدا شوي كلش كثير هواي هوايه يلا لا اي نعم بلا واحد مره يوم very really so no yes bye")  # said twice on purpose
ASK = _n("شنو شلون ليش هل شكد شقد شگد كم منو وين متى شوكت تعرف تعرفون تدري تدرون كيف لماذا ماذا what why how who when which did")
YOU = _n("اذا تريد تريدون انت انتم انتو عندك عندكم لك الك الكم if you your")
STRONG = _n("""سر السر اسرار غلط الغلط خطا اخطاء ابدا محد ممنوع اخطر اهم افضل احسن انسب اقوى اول الحقيقه تخيل تخيلوا صدمه مجانا خصم عرض مستحيل ظلم مشكله المشكله ينقذ خسرت
secret mistake mistakes never nobody truth worst best imagine free stop problem only""")
GREET = _n("السلام عليكم مرحبا اهلا هلو صباح مساء hello hi welcome")
CONTACT = ("تواصل", "عنوان", "رابط", "اتصل", "واتس", "تابع", "follow", "link", "contact", "call")
LEAD = _n("بس ولهذا لهذا فلهذا لذلك وبعدين لان يعني طيب زين هسه and but so because well okay ok")  # a sentence can open without them
BACK = _n("اللي الي هذا هذه هذي هاي ذلك هناك وهذا وهاي this that these those it")  # points at something said before


def words(project):
    """Every word of the footage in the order it was filmed, with the clip it is from."""
    out, vad = [], {}
    for s in project.data["sources"]:
        f = project.path("analysis", f"{s['id']}.json")
        if not f.exists():
            raise StudioError("Analyse the footage first: mfs analyze P")
        sp = jsonio.load(f)["speech"]
        out += [{**w, "src": s["id"]} for w in sp["words"]]
        vad[s["id"]] = sp["vad"]
    return out, vad


def _same(a, b):
    return a == b or len(a) > 3 and len(b) > 3 and SequenceMatcher(None, a, b).ratio() >= 0.8


def _gap(ws, i):
    """Silence before word i."""
    return 9.0 if i == 0 or ws[i]["src"] != ws[i - 1]["src"] else ws[i]["s"] - ws[i - 1]["e"]


def repeats(ws):
    """{index: ("drop" or "ask", why)}. Only what is said again word for word is dropped by itself, and the last take stays; the rest is a question."""
    n, out, i = [norm(w["w"]) for w in ws], {}, 0
    for k, w in enumerate(n):
        if FILLER.fullmatch(w):
            out[k] = ("drop", "filler")
    at = [k for k in range(len(n)) if k not in out]  # fillers do not hide a repetition
    n = [n[k] for k in at]
    while i < len(n):
        step = 1
        for j in range(i + 1, min(i + 26, len(n))):
            run = 0
            while i + run < j and j + run < len(n) and _same(n[i + run], n[j + run]):
                run += 1
            if not run:
                continue
            size, silent = j - i, _gap(ws, at[j])
            broken = run == size - 1 and run >= 1 and len(n[j - 1]) > 1 and j + run < len(n) and n[j + run].startswith(n[j - 1])  # stopped in the middle of a word
            if run == size or broken:
                if size == 1 and (n[i] in TWICE or any(c.isdigit() for c in n[i])):
                    continue
                out.update({at[k]: ("drop", "said again right after") for k in range(i, j)})
            elif run >= 3 or run == 2 and silent >= 0.3 and size <= 8:
                m = SequenceMatcher(None, n[i:j], n[j:j + size + 2], autojunk=False)
                like = sum(b.size for b in m.get_matching_blocks()) / size
                if like < 0.5 and size - run > 3:
                    if run >= 4:
                        out.update({at[k]: ("ask", "these words come twice: once is enough?") for k in range(j, j + run) if at[k] not in out})
                    continue
                out.update({at[k]: ("ask", "much like what follows: an earlier take?") for k in range(i, j) if at[k] not in out})
            else:
                continue
            step = size
            break
        if step == 1 and i + 1 < len(n) and len(n[i]) >= 3 and n[i] != n[i + 1] and n[i + 1].startswith(n[i]) and at[i] not in out:
            out[at[i]] = ("ask", f"'{ws[at[i]]['w']}' is the beginning of the next word: broken off?")
        i += step
    return out


def sentences(ws):
    """[first, last) of what belongs together: up to a full stop or a silence; long ones are divided at a comma or a breath."""
    cuts = [i for i in range(1, len(ws)) if ws[i - 1]["w"][-1:] in END or _gap(ws, i) >= 0.6]
    out = list(zip([0, *cuts], [*cuts, len(ws)])) if ws else []

    def divide(a, b):
        if b - a <= 16:
            return [(a, b)]
        inner = range(a + 4, b - 3)
        at = [i for i in inner if ws[i - 1]["w"][-1:] in "،,؛;:"] or [i for i in inner if _gap(ws, i) >= 0.2]
        if not at:
            return [(a, b)]
        c = min(at, key=lambda i: abs(i - (a + b) / 2) - 8 * min(_gap(ws, i), 0.6))
        return divide(a, c) + divide(c, b)
    return [r for a, b in out for r in divide(a, b)]


def hook_score(ws, after=None):
    """How well a sentence stops a thumb, and the reasons. after: the word that follows it where it was filmed."""
    n = [norm(w["w"]) for w in ws]
    while n and n[0] in LEAD:
        n = n[1:]
    if len(n) < 3:
        return -2.0, []
    text, why, v = " ".join(w["w"] for w in ws), [], 0.0
    for k, name, key in ((2.0, "asks something", ASK), (1.5, "speaks to the viewer", YOU), (1.5, "strong word", STRONG)):
        if set(n[:3] if key is ASK else n) & key or key is ASK and text.rstrip()[-1:] in "?؟":  # a question word further in is seldom a question
            v, why = v + k, [*why, name]
    if any(c.isdigit() for c in text):
        v, why = v + 0.7, [*why, "a number"]
    long = ws[-1]["e"] - ws[0]["s"]
    if 4 <= len(n) <= 14 and 1.2 <= long <= 6.5:
        v, why = v + 1.0, [*why, "short"]
    if after and norm(after["w"]) in BACK:  # the next sentence leans on this one, so taking it away leaves a hole
        v, why = v - 1.0, [*why, "the next sentence needs it"]
    v -= 1.5 * (len(n) > 18) + 1.0 * (n[0] in BACK) + 0.5 * (n[0][0] == "و" and len(n[0]) > 3) + 3.0 * bool(set(n[:4]) & GREET) + 2.0 * any(c in w for w in n for c in CONTACT)
    return round(v, 1), why


def _line(mark, ws, out, note):
    text, inside = [], False
    for k, w in enumerate(ws):
        cut = k in out
        text.append(("[" if cut and not inside else "") + w["w"] + ("]" if cut and k + 1 not in out else ""))
        inside = cut
    return f"{mark} {ws[0]['src']} {ws[0]['s']:.2f}-{ws[-1]['e']:.2f} | {' '.join(text)}" + (f"   # {note}" if note else "")


def propose(project):
    """The plan as text."""
    ws, vad = words(project)
    if not ws:
        raise StudioError("No words were found in the footage, so there is no speech to put in order")
    rep, rows = repeats(ws), []
    for a, b in sentences(ws):
        mine = {k - a: rep[k] for k in range(a, b) if k in rep}
        drop = {k for k, v in mine.items() if v[0] == "drop"}
        ask = [v[1] for v in mine.values() if v[0] == "ask"]
        gone = len(drop) == b - a
        note = next((v[1] for v in mine.values() if v[0] == "drop"), "") if drop else ""
        left = [ws[a + k] for k in range(b - a) if k not in drop]
        rows.append({"ws": ws[a:b], "drop": set() if gone else drop, "mark": "x" if gone else "?" if ask else " ", "note": "; ".join(q for q in (note, ask[0] if ask else "") if q), "score": (-9.0, []) if gone else hook_score(left, ws[b] if b < len(ws) else None)})
    live = [r for r in rows if r["mark"] != "x"]
    if not live:
        raise StudioError("Every sentence looks like a repetition of another. Look at the transcript: mfs transcript P")
    best = sorted(live, key=lambda r: -r["score"][0])[:3]
    first = live[0]
    tell = [f"# hook {i + 1}: {r['score'][0]:+.1f} {r['ws'][0]['s']:.1f}s {' '.join(w['w'] for w in r['ws'])} ({', '.join(r['score'][1]) or 'nothing special'})" for i, r in enumerate(best)]
    top = best[0]
    if top["score"][0] >= 2.5 and top["score"][0] >= first["score"][0] + 1.5 and top is not first:
        k = 0
        while norm(top["ws"][k]["w"]) in LEAD and k + 3 < len(top["ws"]):
            top["drop"].add(k)
            k += 1
        rows.remove(top)
        rows.insert(0, top)
        top["mark"], top["note"] = ">", "; ".join(q for q in ("hook", top["note"]) if q)
    else:
        first["mark"], first["note"] = ">" if first["mark"] == " " else first["mark"], "; ".join(q for q in (first["note"], "opens as it was filmed") if q)
    lost = [f"# {s} {a:.2f}-{b:.2f}: a voice without words. Listen: words that were not recognised, or a breath" for s, v in vad.items() for a, b in v
            if b - a > 0.5 and not any(w["src"] == s and w["s"] < b and w["e"] > a for w in ws)]
    return "\n".join([*tell, *lost, *(_line(r["mark"], r["ws"], r["drop"], r["note"]) for r in rows)]) + "\n"


def _runs(line, n, ws):
    """The words that a line of the plan keeps, as runs of indices without a gap."""
    m = re.fullmatch(r"\s*([>x?])?\s*(\S+)\s+([\d.]+)-([\d.]+)\s*\|(.*?)(?:\s{2,}#.*)?\s*", line)
    if not m:
        raise StudioError(f"Line {n} of the plan should look like '  s1 0.50-4.30 | words', with >, x or ? in front if wanted")
    if m[1] == "x":
        return []
    span = [i for i, w in enumerate(ws) if w["src"] == m[2] and float(m[3]) - 0.06 <= (w["s"] + w["e"]) / 2 <= float(m[4]) + 0.06]
    toks, inside = [], False
    for t in m[5].replace("[", " [ ").replace("]", " ] ").split():
        if t in "[]":
            inside = t == "["
        else:
            toks.append((norm(t) or t, not inside))
    have = [norm(ws[i]["w"]) or ws[i]["w"] for i in span]
    if not toks:
        raise StudioError(f"Line {n} of the plan has no words")
    at = next((k for k in range(len(have) - len(toks) + 1) if have[k:k + len(toks)] == [t for t, _ in toks]), None)
    if at is None:
        raise StudioError(f"The words of line {n} of the plan are not said there one after the other. Said: {' '.join(ws[i]['w'] for i in span) or 'nothing'}")
    keep, out = [span[at + k] for k, (_, on) in enumerate(toks) if on], []
    for i in keep:
        if out and out[-1][1] == i:
            out[-1][1] = i + 1
        else:
            out.append([i, i + 1])
    return out


def _edges(project, ws, runs):
    """Seconds of every run: a little air where there is some, otherwise the quietest point between the two words."""
    sound = {}

    def quiet(src, a, b):
        if src not in sound:
            sound[src] = read_audio(project.path("work", f"{src}.wav"), speech.SR, mono=True)
        x, k = sound[src], int(0.01 * speech.SR)
        lo, hi = int(a * speech.SR), int(b * speech.SR)
        level = [float(np.mean(x[i:i + 2 * k] ** 2)) for i in range(max(0, lo), max(lo + 1, hi - 2 * k), k // 2)]
        return max(0, a) + int(np.argmin(level)) * (k // 2) / speech.SR + 0.01
    out = []
    for i, j in runs:
        src, s, e = ws[i]["src"], ws[i]["s"], ws[j - 1]["e"]
        before, after = _gap(ws, i), _gap(ws, j) if j < len(ws) else 9.0
        a = max(0.0, s - 0.12) if before >= 0.24 else quiet(src, min(ws[i - 1]["e"], s) - 0.02, s + 0.02)
        b = e + 0.18 if after >= 0.36 else quiet(src, e - 0.02, max(ws[j]["s"], e) + 0.02)
        out.append([src, round(a, 3), round(max(b, a + 0.1), 3)])
    return out


def _doubtful(ws, runs):
    """Words beside a join that are too short to be true: their time in the footage is a guess, so the join may cut into speech."""
    ends = {k for i, j in runs for k in (i, j - 1)}
    return [f"{ws[k]['src']} {ws[k]['s']:.2f}: '{ws[k]['w']}' beside a join is only {ws[k]['e'] - ws[k]['s']:.2f}s long, so its place is a guess. Leave it out or listen to it" for k in sorted(ends)
            if ws[k]["e"] - ws[k]["s"] < 0.1 and len(norm(ws[k]["w"])) > 1]


def apply(project, text):
    """Read a plan and keep it in the brief. Returns what the film says now, line by line, how long it takes to say, the length of the footage, and joins to listen to."""
    ws, _ = words(project)
    lines = [(n, q) for n, q in enumerate(text.splitlines(), 1) if q.strip() and not q.lstrip().startswith("#")]
    marked = [(n, q) for n, q in lines if q.lstrip()[0] == ">"]
    if len(marked) > 1:
        raise StudioError(f"Only one line can open the film, but lines {' and '.join(str(n) for n, _ in marked)} are marked with >")
    lines = marked + [q for q in lines if q not in marked]
    runs, said = [], []
    for n, line in lines:
        got = _runs(line, n, ws)
        if got:
            said.append(" ".join(ws[k]["w"] for i, j in got for k in range(i, j)))
        for r in got:
            if runs and runs[-1][1] == r[0] and ws[r[0]]["src"] == ws[r[0] - 1]["src"]:
                runs[-1][1] = r[1]  # it goes on as it was filmed: no cut
            else:
                runs.append(r)
    if not runs:
        raise StudioError("The plan leaves nothing of what is said")
    order = _edges(project, ws, runs)
    project.data["brief"]["order"] = order
    project.save()
    kept = {s["id"]: editing.keep_ranges({"words": [w for w in ws if w["src"] == s["id"]], "vad": []}, float("inf"), PAUSE) for s in project.data["sources"]}
    return said, sum(max(0.0, min(e, b) - max(s, a)) for src, a, b in order for s, e in kept[src]), sum(jsonio.load(project.path("analysis", f"{i}.json"))["info"]["duration"] for i in kept), _doubtful(ws, runs)
