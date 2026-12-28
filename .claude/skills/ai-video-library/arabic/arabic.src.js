/* Arabic for any page of AI Video Library, without touching the page: put this script first in <head>.
   - every font of the page gets Arabic letters that suit it (Cairo, Amiri, Aref Ruqaa, Lemonada; all OFL)
   - words run from right to left, lines too
   - an animation that takes a word apart letter by letter gets the parts that are not joined in writing (بر + گر), so no word breaks
   - no letter spacing, no slant, no capitals on Arabic; reveals start on the right
   Made from arabic.src.js by build_arabic.py. */
(() => {
  const AR = /[\u0600-\u06ff\u0750-\u077f\u08a0-\u08ff\ufb50-\ufdff\ufe70-\ufeff]/;
  const RANGE = "U+0600-06FF, U+0750-077F, U+08A0-08FF, U+200C-200F, U+FB50-FDFF, U+FE70-FEFC";
  const FONTS = /*FONTS*/{};
  const bytes = (b) => Uint8Array.from(atob(b), (c) => c.charCodeAt(0)).buffer;

  /* letters: a cut is allowed only after a letter that does not join to the next one */
  const END = /[\u0621-\u0625\u0627\u0629\u062f-\u0632\u0648\u0649\u0671-\u0673\u0675-\u0677\u0688-\u0699\u06c0\u06c3-\u06cb\u06cd\u06cf\u06d2\u06d3\u06d5]/, MARK = /[\u064b-\u065f\u0670\u06d6-\u06ed\u200c\u200d]/;
  const iterate = String.prototype[Symbol.iterator], split = String.prototype.split;
  const parts = (s) => {
    const out = []; let open = false;
    for (const c of { [Symbol.iterator]: () => iterate.call(s) }) {
      if (out.length && (MARK.test(c) || (open && AR.test(c)))) out[out.length - 1] += c; else out.push(c);
      if (!MARK.test(c)) open = AR.test(c) && !END.test(c) && !/[\u060c\u061b\u061f\u0660-\u0669\u06d4]/.test(c);
    }
    return out;
  };
  String.prototype.split = function (sep, n) { return sep === "" && AR.test(this) ? parts(String(this)).slice(0, n) : split.call(this, sep, n); };
  Object.defineProperty(String.prototype, Symbol.iterator, { configurable: true, writable: true, value() { return AR.test(this) ? parts(String(this))[Symbol.iterator]() : iterate.call(this); } });

  /* fonts */
  const kind = (f) => {
    const n = f.family.replace(/["']/g, ""), slim = !/\s/.test(f.weight);
    if (/script|marker|hand|architect|comic|brush|chalk|scrib/i.test(n)) return "hand";
    if (/italic|oblique/.test(f.style) || /serif|playfair|caslon|garamond|iserif/i.test(n) && !/sans/i.test(n)) return /italic|oblique/.test(f.style) && /serif|playfair|caslon|pfi/i.test(n) ? "accent" : /serif|playfair|caslon/i.test(n) ? "serif" : "sans";
    if (/anton|bowlby|title|display|oswald|pix|jersey|impact|cap$/i.test(n) && slim) return "heavy";
    return "sans";
  };
  const known = new Set();
  const dress = () => {
    for (const f of [...document.fonts]) {
      if (f.__ar) continue;
      const id = [f.family, f.weight, f.style].join("|");
      if (known.has(id)) continue;
      known.add(id);
      const g = new FontFace(f.family.replace(/["']/g, ""), bytes(FONTS[kind(f)]), { weight: f.weight, style: f.style, unicodeRange: RANGE, sizeAdjust: "90%", ascentOverride: "105%", descentOverride: "38%", lineGapOverride: "0%" });
      g.__ar = true; document.fonts.add(g); g.load();
    }
  };

  const hand = new FontFace("ArHand", bytes(FONTS.hand), { weight: "400 900" }); hand.__ar = true; document.fonts.add(hand); hand.load();

  const css = document.createElement("style");
  css.textContent = `[data-composition-id]{direction:rtl}
    [data-composition-id] *{letter-spacing:0!important;font-synthesis:none}
    [data-composition-id] svg{direction:ltr}
    .sl-bub{left:0}`;
  document.head.appendChild(css);

  /* reveals: what opens from the left for Latin opens from the right for Arabic */
  const arabic = (t) => { const l = typeof t === "string" ? [...document.querySelectorAll(t)] : t && t.length !== undefined && !t.nodeType ? [...t] : [t]; return l.length > 0 && l.every((e) => e && e.nodeType && AR.test(e.textContent || "") && !e.querySelector("img,canvas,video")); };
  const turn = (s) => typeof s !== "string" ? s : s.replace(/inset\(\s*([^\s)]+)\s+([^\s)]+)\s+([^\s)]+)\s+([^\s)]+)/, (m, a, b, c, d) => `inset(${a} ${d} ${c} ${b}`);
  const side = (s) => typeof s !== "string" ? s : s.replace(/^(left|right|0%?|100%)(?=\s|$)/, (m) => ({ left: "right", right: "left", "0": "100%", "0%": "100%", "100%": "0%" })[m]);
  const flip = (v) => {
    if (!v || typeof v !== "object") return v;
    const o = { ...v };
    for (const k of ["clipPath", "webkitClipPath"]) if (k in o) o[k] = turn(o[k]);
    if ("scaleX" in o && "transformOrigin" in o) o.transformOrigin = side(o.transformOrigin);
    return o;
  };
  const wrap = (P) => { for (const k of ["to", "from", "set", "fromTo"]) { const old = P[k]; if (old) P[k] = function (t, a, b, ...r) { let ok = false; try { ok = arabic(t); } catch (e) {} return ok ? old.call(this, t, flip(a), k === "fromTo" ? flip(b) : b, ...r) : old.call(this, t, a, b, ...r); }; } };

  /* after the page has built its words */
  const LATIN = /[A-Za-z0-9]/, ROW = ".le-w,.pl-t,[data-ar-row]";
  const settle = () => {
    const root = document.querySelector("[data-composition-id]");
    if (!root) return;
    for (const e of root.querySelectorAll("*")) {
      if (e.localName === "text" && !e.__turned && AR.test(e.textContent)) {   // drawn text: same place on the page, read from the right
        e.__turned = true; const a = getComputedStyle(e).textAnchor; e.style.direction = "rtl"; e.style.textAnchor = a === "start" ? "end" : a === "end" ? "start" : a;
      }
      if (e.closest("svg") || !e.childElementCount && !e.style.length) continue;
      const text = e.textContent;
      if (!AR.test(text)) {                         // digits and Latin words keep their own order inside an Arabic page
        if (LATIN.test(text) && !e.__ltr && !(e.parentElement && e.parentElement.__ltr) && e !== root) { e.__ltr = true; e.style.direction = "ltr"; }
        continue;
      }
      if (e.__ltr) { e.__ltr = false; e.style.direction = ""; }
      for (const [a, b] of [["paddingRight", "paddingLeft"], ["marginRight", "marginLeft"]]) if (!e.__side && e.style[a] && !e.style[b] && parseFloat(e.style[a]) > 0) { e.__side = true; e.style[b] = e.style[a]; e.style[a] = "0px"; }
      const kids = [...e.children];
      const ar = kids.filter((k) => AR.test(k.textContent)).length;   // rolling digits with one Arabic unit beside them stay in counting order
      if (ar < 2 && kids.filter((k) => !AR.test(k.textContent) && /[0-9]/.test(k.textContent) && !/[A-Za-z]/.test(k.textContent) && (/inline/.test(getComputedStyle(k).display) || /flex/.test(getComputedStyle(e).display))).length > 1) { e.style.direction = "ltr"; continue; }
      if (kids.length > 1) kids.forEach((k, i) => {   // the gap a page puts on the left of its second word goes on the right
        if (!i || k.__gap || k.closest("svg")) return;
        const c = getComputedStyle(k), l = parseFloat(c.marginLeft), row = getComputedStyle(e);
        if (!l || c.position === "absolute" || parseFloat(c.marginRight) || !(/flex/.test(row.display) && !/column/.test(row.flexDirection) || /inline/.test(c.display))) return;
        k.__gap = true; k.style.marginRight = l + "px"; k.style.marginLeft = "0px";
      });
    }
    rows(root);
    if (document.documentElement.hasAttribute("data-ar-mirror")) mirror(root);
  };
  /* <html data-ar-mirror>: a page laid out along the left edge is laid out along the right one */
  const mirror = (root) => {
    const W = +root.dataset.width || 1080;
    for (const e of root.querySelectorAll("*")) {
      if (e.__mirror || e.closest("svg") || !e.style.left.endsWith("px") || e.offsetParent === null) continue;
      const p = e.offsetParent, w = e.offsetWidth, x = parseFloat(e.style.left);
      if (!(p.offsetWidth >= W * .95 || p.__mirror) || w >= W * .95 || getComputedStyle(e).position !== "absolute") continue;
      if ([...e.children].some((c) => c.offsetWidth >= W * .95)) continue;      // a window onto a full-width layer stays where it is
      e.__mirror = true; e.style.right = x + "px"; e.style.left = "auto";
    }
  };
  /* words that a page sets by hand, each at its own x: set again from right to left, inside the frame */
  const rows = (root) => {
    const W = +root.dataset.width || 1080, edge = W * .06, groups = [];
    for (const e of root.querySelectorAll(ROW)) {
      if (e.__row || e.style.right === "0px" || !AR.test(e.textContent)) continue;
      const c = getComputedStyle(e), size = parseFloat(c.fontSize), y = e.offsetTop + e.offsetHeight / 2, g = groups[groups.length - 1];
      const it = { e, size, y, x: e.offsetLeft, w: e.offsetWidth };
      if (!it.w) continue;
      e.__row = true;
      if (g && g[0].e.parentNode === e.parentNode && Math.abs(g[0].size - size) < size * .04 && Math.abs(g[0].y - y) < size * .1) g.push(it); else groups.push([it]);
    }
    for (const g of groups) {
      const gap = g[0].size * .24, sum = g.reduce((a, i) => a + i.w, 0) + gap * (g.length - 1), k = Math.min(1, (W - 2 * edge) / sum), total = sum * k;
      const l = Math.min(...g.map((i) => i.x)), r = Math.max(...g.map((i) => i.x + i.w)), mid = (l + r) / 2;
      let x = Math.max(edge + total, Math.min(W - edge, mid + total / 2));
      for (const i of g) {
        i.e.style.fontSize = i.size * k + "px"; i.e.style.right = "auto"; i.e.style.whiteSpace = "nowrap";
        const w = i.e.offsetWidth; i.e.style.left = x - w + "px"; i.e.style.top = parseFloat(getComputedStyle(i.e).top) + (i.size - i.size * k) * .7 + "px"; x -= w + gap * k;
      }
    }
  };
  let due = false;
  new MutationObserver(() => { if (!due) { due = true; queueMicrotask(() => { due = false; settle(); }); } }).observe(document, { childList: true, subtree: true, characterData: true });

  /* width of Arabic in em, for pages that count letter widths themselves */
  const pen = document.createElement("canvas").getContext("2d");
  window.arabicText = { test: (s) => AR.test(s), parts, width: (s, family) => { pen.font = `100px "${family}"`; pen.direction = "rtl"; return pen.measureText(s).width / 100; } };
  let G;
  Object.defineProperty(window, "gsap", { configurable: true, get: () => G, set(v) { G = v; if (v && !v.__ar && v.core) { v.__ar = true; dress(); wrap(v.core.Timeline.prototype); wrap(v); } } });
  document.addEventListener("DOMContentLoaded", dress);
})();
