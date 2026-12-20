/* PLATE — procedural overhead food art.
   Every dish is drawn as SVG on the same 1200×1200 canvas with the same porcelain plate
   (centre 600,600, radius 480), lit from the upper-left, then rasterised once to <canvas>.
   To use real photography instead, set `image: "path.jpg"` on a dish in menu.js. */
const PlateArt = (() => {
  const f = n => Math.round(n * 10) / 10;
  const rng = seed => { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; };
  const rr = (R, a, b) => a + (b - a) * R();
  const pick = (R, arr) => arr[Math.floor(R() * arr.length)];
  const rad = d => d * Math.PI / 180;

  function smooth(p, closed = true) {
    const n = p.length; let d = `M${f(p[0][0])} ${f(p[0][1])}`;
    const g = i => p[(i + n) % n];
    for (let i = 0; i < (closed ? n : n - 1); i++) {
      const p0 = closed ? g(i - 1) : p[Math.max(i - 1, 0)], p1 = g(i), p2 = closed ? g(i + 1) : p[i + 1], p3 = closed ? g(i + 2) : p[Math.min(i + 2, n - 1)];
      d += `C${f(p1[0] + (p2[0] - p0[0]) / 6)} ${f(p1[1] + (p2[1] - p0[1]) / 6)} ${f(p2[0] - (p3[0] - p1[0]) / 6)} ${f(p2[1] - (p3[1] - p1[1]) / 6)} ${f(p2[0])} ${f(p2[1])}`;
    }
    return d + (closed ? 'Z' : '');
  }
  // organic super-ellipse blob
  function blob(cx, cy, rx, ry, rot, n, jit, R, sq = 2) {
    const pts = [], c = Math.cos(rad(rot)), s = Math.sin(rad(rot));
    for (let i = 0; i < n; i++) {
      const a = (i / n) * Math.PI * 2, r = 1 + (R() - .5) * 2 * jit;
      const ca = Math.cos(a), sa = Math.sin(a);
      const x = Math.sign(ca) * Math.pow(Math.abs(ca), 2 / sq) * rx * r, y = Math.sign(sa) * Math.pow(Math.abs(sa), 2 / sq) * ry * r;
      pts.push([cx + x * c - y * s, cy + x * s + y * c]);
    }
    return smooth(pts);
  }

  /* ---------- filters ---------- */
  function bump(id, o = {}) {
    const { f: fr = .04, oct = 4, seed = 1, s = 3, el = 52, az = 225, disp = 0, df = .02, c = '#fff' } = o;
    const k = (1 / Math.sin(rad(el))).toFixed(3);
    return `<filter id="${id}" x="-6%" y="-6%" width="112%" height="112%" color-interpolation-filters="sRGB">` +
      (disp ? `<feTurbulence type="fractalNoise" baseFrequency="${df}" numOctaves="2" seed="${seed + 11}" result="dn"/><feDisplacementMap in="SourceGraphic" in2="dn" scale="${disp}" xChannelSelector="R" yChannelSelector="G" result="src"/>` : '') +
      `<feTurbulence type="fractalNoise" baseFrequency="${fr}" numOctaves="${oct}" seed="${seed}" result="n"/>` +
      `<feDiffuseLighting in="n" surfaceScale="${s}" diffuseConstant="1" lighting-color="${c}" result="l"><feDistantLight azimuth="${az}" elevation="${el}"/></feDiffuseLighting>` +
      `<feComposite in="${disp ? 'src' : 'SourceGraphic'}" in2="l" operator="arithmetic" k1="${k}" k2="0" k3="0" k4="0"/></filter>`;
  }
  const shadow = (id, dx, dy, sd, op, col = '#2a1a08') => `<filter id="${id}" x="-25%" y="-25%" width="150%" height="150%"><feDropShadow dx="${dx}" dy="${dy}" stdDeviation="${sd}" flood-color="${col}" flood-opacity="${op}"/></filter>`;
  const blurF = (id, sd) => `<filter id="${id}" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="${sd}"/></filter>`;
  const roughF = (id, d, fr = .03, seed = 4) => `<filter id="${id}" x="-8%" y="-8%" width="116%" height="116%"><feTurbulence type="fractalNoise" baseFrequency="${fr}" numOctaves="2" seed="${seed}" result="t"/><feDisplacementMap in="SourceGraphic" in2="t" scale="${d}" xChannelSelector="R" yChannelSelector="G"/></filter>`;

  const COMMON = [
    shadow('ds', 4, 8, 6, .38), shadow('ds2', 9, 16, 13, .30), shadow('ao', 1.5, 3, 2.2, .5), shadow('dsS', 2, 3.5, 2.6, .42),
    blurF('b1', 1), blurF('b2', 2), blurF('b4', 4), blurF('b8', 8), blurF('b14', 14), blurF('b28', 28),
    `<radialGradient id="pg" cx=".4" cy=".34" r=".85"><stop offset="0" stop-color="#fff"/><stop offset=".7" stop-color="#fbfbfa"/><stop offset="1" stop-color="#ebe9e5"/></radialGradient>`,
    `<linearGradient id="wl" x1=".12" y1=".08" x2=".88" y2=".92"><stop offset="0" stop-color="#4a3e32" stop-opacity=".30"/><stop offset=".32" stop-color="#4a3e32" stop-opacity=".08"/><stop offset=".62" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#fff" stop-opacity="1"/></linearGradient>`,
    `<linearGradient id="rimEdge" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff"/><stop offset=".5" stop-color="#fff" stop-opacity=".2"/><stop offset="1" stop-color="#8a8378" stop-opacity=".30"/></linearGradient>`,
    bump('glaze', { f: .004, oct: 2, s: .6, seed: 90, el: 70 }),
  ].join('');

  function plate() {
    return `<g>
      <circle cx="${600 + 20}" cy="${600 + 34}" r="470" fill="#2c2217" opacity=".20" filter="url(#b28)"/>
      <circle cx="${600 + 9}" cy="${600 + 16}" r="474" fill="#2c2217" opacity=".26" filter="url(#b8)"/>
      <circle cx="${600 + 2.5}" cy="${600 + 5}" r="480" fill="#2c2217" opacity=".38" filter="url(#b2)"/>
      <circle cx="600" cy="600" r="480" fill="url(#pg)"/>
      <circle cx="600" cy="600" r="480" fill="#fff" opacity=".35" filter="url(#glaze)"/>
      <circle cx="600" cy="600" r="478" fill="none" stroke="#8a8378" stroke-opacity=".28" stroke-width="2"/>
      <circle cx="600" cy="600" r="470" fill="none" stroke="url(#rimEdge)" stroke-width="5" filter="url(#b1)"/>
      <circle cx="600" cy="600" r="440" fill="none" stroke="#9c9488" stroke-opacity=".10" stroke-width="2"/>
      <circle cx="600" cy="600" r="414" fill="none" stroke="url(#wl)" stroke-width="30" filter="url(#b8)"/>
      <circle cx="600" cy="600" r="400" fill="url(#wl)" opacity=".34" filter="url(#b8)"/>
      <circle cx="600" cy="600" r="395" fill="none" stroke="#8d8579" stroke-opacity=".18" stroke-width="1.5"/>
    </g>`;
  }

  /* ---------- shared bits ---------- */
  const sprinkle = (R, n, cx, cy, rmax, fn) => { let o = ''; for (let i = 0; i < n; i++) { const a = R() * 6.283, r = Math.sqrt(R()) * rmax; o += fn(cx + Math.cos(a) * r, cy + Math.sin(a) * r, i); } return o; };
  const pepper = (R, n, cx, cy, r) => `<g filter="url(#dsS)">` + sprinkle(R, n, cx, cy, r, (x, y) => `<ellipse cx="${f(x)}" cy="${f(y)}" rx="${f(rr(R, 1.6, 3.6))}" ry="${f(rr(R, 1.3, 2.6))}" transform="rotate(${f(R() * 180)} ${f(x)} ${f(y)})" fill="${pick(R, ['#1a1714', '#2a2420', '#12100e'])}"/>`) + `</g>`;
  const salt = (R, n, cx, cy, r) => `<g filter="url(#dsS)">` + sprinkle(R, n, cx, cy, r, (x, y) => { const s = rr(R, 2.5, 5.5), a = R() * 90; return `<rect x="${f(x)}" y="${f(y)}" width="${f(s)}" height="${f(s * rr(R, .5, 1))}" transform="rotate(${f(a)} ${f(x)} ${f(y)})" fill="#fffdf8" opacity=".95"/>`; }) + `</g>`;

  function leaf(x, y, len, w, rot, o = {}) {
    const { c1 = '#2d7527', c2 = '#58b23f', vein = '#b5df78', id = 'lf' + Math.random().toString(36).slice(2, 7), veins = 5, filt = 'ds' } = o;
    const h = len / 2;
    let v = '';
    for (let i = 1; i <= veins; i++) { const t = -h + len * (i / (veins + 1)); v += `<path d="M0 ${f(t + len * .08)} Q${f(w * .5)} ${f(t - len * .02)} ${f(w * .86 * (1 - Math.abs(t) / h * .6))} ${f(t - len * .1)} M0 ${f(t + len * .08)} Q${f(-w * .5)} ${f(t - len * .02)} ${f(-w * .86 * (1 - Math.abs(t) / h * .6))} ${f(t - len * .1)}" stroke="${vein}" stroke-opacity=".5" stroke-width="1.3" fill="none"/>`; }
    return `<g transform="translate(${f(x)} ${f(y)}) rotate(${f(rot)})" filter="url(#${filt})"><defs><linearGradient id="${id}" x1="0" x2="1"><stop offset="0" stop-color="${c1}"/><stop offset=".5" stop-color="${c2}"/><stop offset="1" stop-color="${c1}"/></linearGradient></defs>
      <path d="M0 ${-h} C${f(w)} ${f(-h * .5)} ${f(w * 1.05)} ${f(h * .45)} 0 ${h} C${f(-w * 1.05)} ${f(h * .45)} ${f(-w)} ${f(-h * .5)} 0 ${-h}Z" fill="url(#${id})"/>
      <path d="M0 ${-h * .96} L0 ${h}" stroke="${vein}" stroke-opacity=".8" stroke-width="2.2" fill="none"/>${v}
      <path d="M${f(-w * .5)} ${f(-h * .3)} Q${f(-w * .2)} ${f(-h * .75)} ${f(w * .1)} ${f(-h * .85)}" stroke="#fff" stroke-opacity=".28" stroke-width="3" fill="none" stroke-linecap="round"/></g>`;
  }

  function lemonSlice(x, y, r, rot, uid) {
    let seg = '';
    const N = 10;
    for (let i = 0; i < N; i++) {
      const a0 = (i / N) * 6.283 + .05, a1 = ((i + 1) / N) * 6.283 - .05, ri = r * .12, ro = r * .76;
      seg += `<path d="M${f(Math.cos(a0) * ri)} ${f(Math.sin(a0) * ri)} L${f(Math.cos(a0) * ro)} ${f(Math.sin(a0) * ro)} A${f(ro)} ${f(ro)} 0 0 1 ${f(Math.cos(a1) * ro)} ${f(Math.sin(a1) * ro)} L${f(Math.cos(a1) * ri)} ${f(Math.sin(a1) * ri)}Z" fill="url(#lg${uid})" stroke="#fdf4bd" stroke-width="2.5" stroke-linejoin="round"/>`;
    }
    return `<g transform="translate(${f(x)} ${f(y)}) rotate(${rot})" filter="url(#ds2)">
      <defs><radialGradient id="lg${uid}" cx=".5" cy=".5" r=".6"><stop offset="0" stop-color="#fff2a0"/><stop offset="1" stop-color="#f6d83c"/></radialGradient>
      <radialGradient id="lr${uid}" cx=".4" cy=".35" r=".8"><stop offset="0" stop-color="#fbe45a"/><stop offset="1" stop-color="#e3b90c"/></radialGradient></defs>
      <circle r="${r}" fill="url(#lr${uid})"/><circle r="${r * .93}" fill="#fdf5cb"/>
      <g filter="url(#pulp)">${seg}</g>
      <circle r="${r * .1}" fill="#fdf5cb"/>
      <path d="M${f(-r * .78)} ${f(-r * .2)} A${f(r * .8)} ${f(r * .8)} 0 0 1 ${f(-r * .2)} ${f(-r * .78)}" stroke="#fff" stroke-opacity=".6" stroke-width="4" fill="none" stroke-linecap="round" filter="url(#b1)"/>
    </g>`;
  }

  /* ---------- 1. Avocado & Egg ---------- */
  function avocado() {
    const R = rng(11);
    const defs = [bump('crumb', { f: .09, oct: 4, s: 4, seed: 3 }), bump('avo', { f: .05, oct: 4, s: 4.5, seed: 7, disp: 10, df: .03 }), bump('eggw', { f: .03, oct: 3, s: 2.2, seed: 5, disp: 6, df: .025 }), roughF('rg', 7, .03, 8), bump('crustT', { f: .05, oct: 4, s: 5, seed: 12, disp: 5 }),
      `<radialGradient id="crustG" cx=".4" cy=".35" r=".8"><stop offset="0" stop-color="#c08546"/><stop offset=".75" stop-color="#8f5a26"/><stop offset="1" stop-color="#5e3815"/></radialGradient>`,
      `<radialGradient id="crumbG" cx=".45" cy=".4" r=".75"><stop offset="0" stop-color="#f3d594"/><stop offset=".8" stop-color="#d9a859"/><stop offset="1" stop-color="#b57d34"/></radialGradient>`,
      `<radialGradient id="avoG" cx=".42" cy=".38" r=".75"><stop offset="0" stop-color="#c9df80"/><stop offset=".55" stop-color="#9ec04c"/><stop offset="1" stop-color="#6f9a31"/></radialGradient>`,
      `<radialGradient id="eggG" cx=".4" cy=".35" r=".8"><stop offset="0" stop-color="#fff"/><stop offset=".7" stop-color="#fcf9ee"/><stop offset="1" stop-color="#ece5cf"/></radialGradient>`,
      `<radialGradient id="yolk" cx=".36" cy=".3" r=".85"><stop offset="0" stop-color="#ffd24d"/><stop offset=".5" stop-color="#fba910"/><stop offset="1" stop-color="#d76c00"/></radialGradient>`,
      `<radialGradient id="rad" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#fff"/><stop offset=".62" stop-color="#ffe3ea"/><stop offset=".86" stop-color="#e84b7a"/><stop offset="1" stop-color="#a8123f"/></radialGradient>`,
      `<filter id="pulp"><feTurbulence baseFrequency=".22" numOctaves="2" seed="4" result="t"/><feDiffuseLighting in="t" surfaceScale="1.6" diffuseConstant="1" lighting-color="#fff"><feDistantLight azimuth="225" elevation="60"/></feDiffuseLighting><feComposite in="SourceGraphic" operator="arithmetic" k1="1.16" k2="0" k3="0" k4="0"/></filter>`
    ].join('');
    let o = '';
    const tc = [500, 505];
    const crust = blob(tc[0], tc[1], 262, 218, -9, 28, .018, R, 4.6);
    const crumb = blob(tc[0], tc[1], 236, 192, -9, 28, .02, R, 4.6);
    o += `<g filter="url(#ds2)"><path d="${crust}" fill="url(#crustG)" filter="url(#crustT)"/></g>`;
    o += `<path d="${crumb}" fill="url(#crumbG)" filter="url(#crumb)"/>`;
    // toasted flecks
    o += sprinkle(R, 60, 500, 505, 230, (x, y) => `<ellipse cx="${f(x)}" cy="${f(y)}" rx="${f(rr(R, 4, 12))}" ry="${f(rr(R, 3, 8))}" fill="#8a5a22" opacity="${f(rr(R, .08, .22))}" filter="url(#b2)"/>`);
    // avocado
    const av = blob(500, 505, 222, 177, -9, 30, .045, R, 3.2);
    o += `<g filter="url(#ds)"><path d="${av}" fill="url(#avoG)" filter="url(#avo)"/></g>`;
    // avocado lumps
    o += `<g filter="url(#b2)">` + sprinkle(R, 90, 500, 505, 195, (x, y) => {
      const lit = R() > .5; return `<ellipse cx="${f(x)}" cy="${f(y)}" rx="${f(rr(R, 8, 22))}" ry="${f(rr(R, 6, 15))}" transform="rotate(${f(R() * 180)} ${f(x)} ${f(y)})" fill="${lit ? '#d6e88c' : '#5d8a2a'}" opacity="${f(rr(R, .18, .38))}"/>`;
    }) + `</g>`;
    // radish slices
    const rad2 = [[345, 400, 33], [392, 372, 28], [655, 625, 31], [610, 650, 27]];
    for (const [x, y, r] of rad2) {
      o += `<g filter="url(#ds)"><circle cx="${x}" cy="${y}" r="${r}" fill="url(#rad)"/>` + [...Array(10)].map((_, i) => `<path d="M${x} ${y} L${f(x + Math.cos(i * .628) * r * .8)} ${f(y + Math.sin(i * .628) * r * .8)}" stroke="#f6a9bd" stroke-opacity=".5" stroke-width="1"/>`).join('') + `<ellipse cx="${x - r * .3}" cy="${y - r * .35}" rx="${r * .3}" ry="${r * .14}" fill="#fff" opacity=".55" transform="rotate(-35 ${x - r * .3} ${y - r * .35})" filter="url(#b1)"/></g>`;
    }
    // egg
    const ex = 525, ey = 495;
    o += `<g filter="url(#ds2)"><path d="${blob(ex, ey, 140, 118, 18, 22, .085, R, 2.4)}" fill="#fff" opacity=".55" filter="url(#b4)"/></g>`;
    o += `<g filter="url(#ds)"><path d="${blob(ex, ey, 124, 104, 14, 24, .09, R, 2.5)}" fill="url(#eggG)" filter="url(#eggw)"/></g>`;
    o += `<path d="${blob(ex + 6, ey + 6, 100, 80, 14, 20, .1, R, 2.2)}" fill="#fff" opacity=".6" filter="url(#b8)"/>`;
    o += `<g filter="url(#ds)"><circle cx="${ex - 6}" cy="${ey - 4}" r="55" fill="url(#yolk)"/></g>`;
    o += `<circle cx="${ex - 6}" cy="${ey - 4}" r="55" fill="none" stroke="#b85a00" stroke-opacity=".35" stroke-width="2.5" filter="url(#b1)"/>`;
    o += `<ellipse cx="${ex - 24}" cy="${ey - 26}" rx="18" ry="9" transform="rotate(-38 ${ex - 24} ${ey - 26})" fill="#fff" opacity=".92" filter="url(#b1)"/>`;
    o += `<ellipse cx="${ex - 10}" cy="${ey - 8}" rx="30" ry="22" transform="rotate(-38 ${ex - 10} ${ey - 8})" fill="#fff" opacity=".18" filter="url(#b8)"/>`;
    o += `<ellipse cx="${ex + 20}" cy="${ey + 26}" rx="22" ry="7" transform="rotate(-35 ${ex + 20} ${ey + 26})" fill="#ffe08a" opacity=".5" filter="url(#b2)"/>`;
    // chili flakes
    o += `<g filter="url(#dsS)">` + sprinkle(R, 70, 500, 505, 215, (x, y) => `<ellipse cx="${f(x)}" cy="${f(y)}" rx="${f(rr(R, 4, 8.5))}" ry="${f(rr(R, 2, 4))}" transform="rotate(${f(R() * 180)} ${f(x)} ${f(y)})" fill="${pick(R, ['#c8281a', '#df4a1a', '#a61c10', '#e0651f'])}"/>`) + `</g>`;
    o += pepper(R, 80, 500, 505, 215) + salt(R, 40, 500, 505, 210);
    // microgreens
    const sp = [[330, 505, 20], [400, 335, 70], [590, 340, 110], [700, 470, 160], [640, 665, 200], [385, 640, 250], [520, 380, 40]];
    for (const [x, y, a] of sp) {
      let s = `<g transform="translate(${x} ${y}) rotate(${a})" filter="url(#dsS)"><path d="M0 0 C6 -18 -4 -34 3 -52" stroke="#d6e8a0" stroke-width="2.6" fill="none" stroke-linecap="round"/>`;
      [[3, -52, 0], [-4, -38, -55], [8, -30, 60]].forEach(([lx, ly, rt], i) => { s += `<ellipse cx="${lx}" cy="${ly}" rx="${i ? 11 : 13}" ry="${i ? 7 : 8.5}" transform="rotate(${rt + 12} ${lx} ${ly})" fill="${pick(R, ['#58ad3a', '#79c24c', '#3f9230'])}"/>`; });
      o += s + `</g>`;
    }
    return { defs, body: o };
  }

  /* ---------- 2. Garden Burrata ---------- */
  function tomato(x, y, r, pal, R, id) {
    let loc = '';
    const n = 4 + Math.floor(R() * 3), a0 = R() * 6.28;
    for (let i = 0; i < n; i++) {
      const a = a0 + (i / n) * 6.283, cx = Math.cos(a) * r * .5, cy = Math.sin(a) * r * .5;
      loc += `<g transform="translate(${f(cx)} ${f(cy)}) rotate(${f(a * 57.3)})"><ellipse rx="${f(r * rr(R, .24, .34))}" ry="${f(r * rr(R, .13, .2))}" fill="${pal.gel}" opacity=".85"/>` +
        [...Array(4)].map(() => `<ellipse cx="${f(rr(R, -r * .18, r * .18))}" cy="${f(rr(R, -r * .07, r * .07))}" rx="3" ry="1.8" transform="rotate(${f(R() * 180)})" fill="#f6e7a6"/>`).join('') + `</g>`;
    }
    return `<g transform="translate(${x} ${y})" filter="url(#ds2)"><defs><radialGradient id="${id}" cx=".4" cy=".35" r=".85"><stop offset="0" stop-color="${pal.a}"/><stop offset="1" stop-color="${pal.b}"/></radialGradient></defs>
      <g filter="url(#rg)"><circle r="${r}" fill="${pal.skin}"/><circle r="${r - 6}" fill="url(#${id})"/></g>
      <g filter="url(#b1)" opacity=".95">${loc}</g><circle r="${r * .17}" fill="${pal.core}" opacity=".9"/>
      <ellipse cx="${-r * .38}" cy="${-r * .42}" rx="${r * .3}" ry="${r * .12}" transform="rotate(-38 ${-r * .38} ${-r * .42})" fill="#fff" opacity=".45" filter="url(#b2)"/></g>`;
  }
  function burrata() {
    const R = rng(23);
    const defs = [roughF('rg', 6, .035, 9), bump('milk', { f: .012, oct: 3, s: 2.2, seed: 6, el: 60 }), bump('leafT', { f: .05, oct: 3, s: 2, seed: 8 }), bump('pest', { f: .12, oct: 3, s: 4, seed: 15 }),
      `<radialGradient id="bg" cx=".38" cy=".32" r=".85"><stop offset="0" stop-color="#fffffb"/><stop offset=".6" stop-color="#f8f2e4"/><stop offset="1" stop-color="#ddd1b8"/></radialGradient>`,
      `<radialGradient id="pestG" cx=".4" cy=".35" r=".8"><stop offset="0" stop-color="#7aa63a"/><stop offset="1" stop-color="#3e6a1d"/></radialGradient>`
    ].join('');
    const pals = [
      { skin: '#a31c18', a: '#ea4b3e', b: '#c42b25', gel: '#ff9684', core: '#f7b8a8' },
      { skin: '#d49a10', a: '#ffd857', b: '#f3ac1c', gel: '#ffe892', core: '#fff0b8' },
      { skin: '#be540b', a: '#ffa044', b: '#ea761a', gel: '#ffc58a', core: '#ffd9b0' },
      { skin: '#55202b', a: '#a93d4d', b: '#7c2437', gel: '#dc7d8f', core: '#e9a9b4' },
      { skin: '#a31c18', a: '#e8453a', b: '#c0281f', gel: '#ff8f7c', core: '#f7b8a8' },
      { skin: '#d49a10', a: '#ffd04a', b: '#f0a818', gel: '#ffe58a', core: '#fff0b8' },
      { skin: '#6b8a1a', a: '#cbdc62', b: '#8db02c', gel: '#dcea90', core: '#eef5b8' },
      { skin: '#be540b', a: '#ff9c3c', b: '#e8741a', gel: '#ffbf80', core: '#ffd9b0' }];
    let o = '';
    // cream pool
    o += `<path d="${blob(560, 600, 250, 220, 0, 22, .12, R, 2)}" fill="#fff8e8" opacity=".5" filter="url(#b8)"/>`;
    // tomatoes
    const ring = 252;
    pals.forEach((p, i) => { const a = rad(-100 + i * 45 + rr(R, -4, 4)), r = rr(R, 70, 82); o += tomato(500 + Math.cos(a) * ring, 500 + Math.sin(a) * ring, r, p, R, 'tg' + i); });
    // basil
    for (let i = 0; i < 8; i++) {
      const a = rad(-78 + i * 45 + rr(R, -6, 6)), d = rr(R, 190, 215);
      o += leaf(500 + Math.cos(a) * d, 500 + Math.sin(a) * d, rr(R, 92, 118), rr(R, 30, 38), a * 57.3 + 90 + rr(R, -30, 30), { id: 'bl' + i, filt: 'ds2' });
    }
    // burrata
    o += `<g filter="url(#ds2)"><circle cx="500" cy="500" r="148" fill="url(#bg)" filter="url(#milk)"/></g>`;
    let pl = '';
    for (let i = 0; i < 22; i++) {
      const a = i / 22 * 6.283 + rr(R, -.1, .1), l = rr(R, 100, 142);
      pl += `<path d="M${f(500 + Math.cos(a) * 24)} ${f(500 + Math.sin(a) * 24)} Q${f(500 + Math.cos(a + .35) * l * .6)} ${f(500 + Math.sin(a + .35) * l * .6)} ${f(500 + Math.cos(a + .18) * l)} ${f(500 + Math.sin(a + .18) * l)}" stroke="${i % 2 ? '#bfae88' : '#fff'}" stroke-opacity="${i % 2 ? .22 : .8}" stroke-width="${f(rr(R, 3, 7))}" fill="none" stroke-linecap="round"/>`;
    }
    o += `<g filter="url(#b2)">${pl}</g>`;
    o += `<ellipse cx="460" cy="455" rx="62" ry="38" transform="rotate(-38 460 455)" fill="#fff" opacity=".55" filter="url(#b14)"/>`;
    o += `<g filter="url(#ds)"><path d="${blob(500, 500, 30, 27, 0, 12, .15, R)}" fill="#fbf6e8"/>` + [0, 1, 2, 3].map(i => `<path d="M${500 + Math.cos(i * 1.57) * 4} ${500 + Math.sin(i * 1.57) * 4} Q${500 + Math.cos(i * 1.57 + 1) * 26} ${500 + Math.sin(i * 1.57 + 1) * 26} ${500 + Math.cos(i * 1.57 + 1.9) * 28} ${500 + Math.sin(i * 1.57 + 1.9) * 28}" stroke="#d3c5a4" stroke-width="3" fill="none" stroke-linecap="round"/>`).join('') + `</g>`;
    // oozing cream
    o += `<g filter="url(#ds)"><path d="${blob(632, 585, 70, 38, 38, 14, .15, R)}" fill="#fffdf6"/><path d="${blob(598, 560, 40, 26, 30, 12, .15, R)}" fill="#fffdf6"/></g>` +
      `<ellipse cx="620" cy="575" rx="34" ry="8" transform="rotate(38 620 575)" fill="#fff" opacity=".9" filter="url(#b2)"/>`;
    // pesto
    [[330, 640, 17], [690, 360, 14], [655, 690, 19], [330, 330, 15], [410, 705, 12]].forEach(([x, y, r]) => {
      o += `<g filter="url(#ds)"><circle cx="${x}" cy="${y}" r="${r}" fill="url(#pestG)" filter="url(#pest)"/><ellipse cx="${x - r * .3}" cy="${y - r * .35}" rx="${r * .3}" ry="${r * .17}" fill="#fff" opacity=".4" filter="url(#b1)"/></g>`;
    });
    // flowers
    [[300, 520, 10], [700, 560, 40], [450, 300, 60], [590, 720, 20], [565, 295, 5], [270, 600, 30]].forEach(([x, y, a]) => {
      let s = `<g transform="translate(${x} ${y}) rotate(${a})" filter="url(#dsS)">`;
      for (let i = 0; i < 5; i++) s += `<ellipse cx="0" cy="-8" rx="5.5" ry="9" transform="rotate(${i * 72})" fill="${i % 2 ? '#8a6fe0' : '#7358d3'}"/>`;
      o += s + `<circle r="3.2" fill="#f4d34a"/></g>`;
    });
    // oil
    o += sprinkle(R, 34, 500, 500, 330, (x, y) => {
      const r = rr(R, 3, 11); if (Math.hypot(x - 500, y - 500) < 160) return '';
      return `<g><circle cx="${f(x + r * .25)}" cy="${f(y + r * .4)}" r="${f(r)}" fill="#7a5400" opacity=".18" filter="url(#b1)"/><circle cx="${f(x)}" cy="${f(y)}" r="${f(r)}" fill="#ffd958" opacity=".5" stroke="#c9961c" stroke-opacity=".6" stroke-width="1"/><ellipse cx="${f(x - r * .35)}" cy="${f(y - r * .4)}" rx="${f(r * .32)}" ry="${f(r * .18)}" fill="#fff" opacity=".9"/></g>`;
    });
    o += pepper(R, 60, 500, 500, 290) + salt(R, 40, 500, 500, 300);
    return { defs, body: o };
  }

  /* ---------- 3. Lemon Butter Salmon ---------- */
  function dill(x, y, rot, len, R) {
    let s = `<g transform="translate(${x} ${y}) rotate(${rot})" filter="url(#dsS)"><path d="M0 0 C4 ${-len * .3} -3 ${-len * .7} 2 ${-len}" stroke="#6ba447" stroke-width="2.2" fill="none"/>`;
    for (let t = 8; t < len; t += 6) {
      const sx = Math.sin(t * .06) * 3;
      for (const sd of [-1, 1]) { const l = rr(R, 12, 26) * (1 - t / len * .4); s += `<path d="M${f(sx)} ${-t} q${f(sd * l * .5)} ${f(-l * .6)} ${f(sd * l)} ${f(-l * .55)}" stroke="${pick(R, ['#4f9437', '#68ad45', '#3d8030'])}" stroke-width="1.2" fill="none" stroke-linecap="round"/>`; }
    }
    return s + `</g>`;
  }
  function salmon() {
    const R = rng(37);
    const defs = [roughF('rg', 8, .03, 5), bump('flesh', { f: .06, oct: 4, s: 2.2, seed: 2, disp: 5, df: .03 }), bump('asp', { f: .05, oct: 3, s: .9, seed: 9, el: 62 }), bump('pulp', { f: .22, oct: 2, s: 1.6, seed: 4, el: 60 }),
      `<radialGradient id="sg" cx=".45" cy=".4" r=".75"><stop offset="0" stop-color="#fbe9a6"/><stop offset=".7" stop-color="#f4d674"/><stop offset="1" stop-color="#ecc85c"/></radialGradient>`,
      `<radialGradient id="fg" cx=".4" cy=".35" r=".85"><stop offset="0" stop-color="#f58f6e"/><stop offset=".7" stop-color="#ea6e4c"/><stop offset="1" stop-color="#d4552f"/></radialGradient>`,
      `<linearGradient id="ag" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#4a8326"/><stop offset=".35" stop-color="#86bd47"/><stop offset=".7" stop-color="#5e9a30"/><stop offset="1" stop-color="#3f7220"/></linearGradient>`,
      `<radialGradient id="cap" cx=".35" cy=".3" r=".8"><stop offset="0" stop-color="#c3cf7e"/><stop offset="1" stop-color="#6c8a2b"/></radialGradient>`,
      `<clipPath id="fc"><path id="fp" d="M-205 12 C-210 -62 -142 -98 -40 -102 C62 -108 142 -92 192 -56 C220 -36 218 0 196 26 C150 72 60 102 -40 100 C-132 98 -202 72 -205 12Z"/></clipPath>`
    ].join('');
    let o = '';
    o += `<path d="${blob(500, 520, 318, 262, -4, 24, .06, R, 2.2)}" fill="#f6e6a8" opacity=".55" filter="url(#b4)"/>`;
    o += `<g filter="url(#ds)"><path d="${blob(500, 520, 300, 246, -4, 24, .05, R, 2.2)}" fill="url(#sg)"/></g>`;
    o += `<g filter="url(#b8)" opacity=".55">` + sprinkle(R, 10, 500, 530, 190, (x, y) => `<ellipse cx="${f(x)}" cy="${f(y)}" rx="${f(rr(R, 20, 50))}" ry="${f(rr(R, 12, 26))}" fill="#fff" opacity=".6"/>`) + `</g>`;
    // asparagus
    for (let i = 0; i < 4; i++) {
      const y = 628 + i * 33, x0 = 345 + (i % 2) * 18;
      o += `<g transform="rotate(-7 500 ${y})" filter="url(#ds2)"><g filter="url(#asp)"><rect x="${x0}" y="${y - 15}" width="330" height="30" rx="14" fill="url(#ag)"/></g>
        <path d="M${x0 + 262} ${y - 14} Q${x0 + 330} ${y - 22} ${x0 + 343} ${y} Q${x0 + 330} ${y + 22} ${x0 + 262} ${y + 14}Z" fill="#5d7a2c"/><path d="M${x0 + 282} ${y - 12} q10 12 0 24 M${x0 + 300} ${y - 14} q10 14 0 28 M${x0 + 318} ${y - 11} q8 11 0 22" stroke="#7a4f78" stroke-opacity=".7" stroke-width="3" fill="none"/>
        <path d="M${x0 + 6} ${y - 7} L${x0 + 250} ${y - 8}" stroke="#fff" stroke-opacity=".38" stroke-width="3.5" stroke-linecap="round" filter="url(#b1)"/><ellipse cx="${x0 + 3}" cy="${y}" rx="5" ry="13" fill="#cddb99"/></g>`;
    }
    // fillet
    o += `<g transform="translate(486 452) rotate(-9) scale(1.12)"><g filter="url(#ds2)"><g filter="url(#flesh)"><use href="#fp" fill="url(#fg)"/></g></g>
      <g clip-path="url(#fc)">
        <use href="#fp" fill="none" stroke="#b3601e" stroke-width="40" opacity=".5" filter="url(#b8)"/>
        <use href="#fp" fill="none" stroke="#8a4414" stroke-width="12" opacity=".4" filter="url(#b4)"/>
        <g>${[...Array(10)].map((_, i) => { const x = -170 + i * 40 + rr(R, -4, 4); return `<path d="M${f(x + 6)} -104 Q${f(x + 30)} -20 ${f(x - 8)} 106" stroke="#7d2210" stroke-opacity=".22" stroke-width="3" fill="none" stroke-linecap="round"/><path d="M${f(x)} -104 Q${f(x + 24)} -20 ${f(x - 14)} 106" stroke="#ffd9c4" stroke-opacity=".5" stroke-width="4" fill="none" stroke-linecap="round"/>`; }).join('')}</g>
        <g filter="url(#b8)" opacity=".5">${[...Array(7)].map(() => `<ellipse cx="${f(rr(R, -170, 150))}" cy="${f(rr(R, -70, 60))}" rx="${f(rr(R, 16, 36))}" ry="${f(rr(R, 8, 16))}" fill="#fff" transform="rotate(-30)"/>`).join('')}</g>
        <g filter="url(#b1)" opacity=".7">${[...Array(10)].map(() => `<ellipse cx="${f(rr(R, -170, 170))}" cy="${f(rr(R, -80, 80))}" rx="${f(rr(R, 10, 24))}" ry="${f(rr(R, 2, 4))}" fill="#fff" transform="rotate(${f(rr(R, -50, -10))})" opacity=".6"/>`).join('')}</g>
      </g></g>`;
    // lemons
    o += lemonSlice(715, 590, 72, 15, 'a') + lemonSlice(290, 440, 62, -20, 'b');
    // dill
    [[400, 470, -60, 90], [540, 430, 40, 100], [470, 520, 100, 80], [600, 560, 160, 70], [350, 560, 250, 70]].forEach(([x, y, a, l]) => { o += dill(x, y, a, l, R); });
    // capers
    o += sprinkle(R, 16, 500, 520, 290, (x, y) => {
      if (Math.hypot(x - 715, y - 590) < 80 || Math.hypot(x - 290, y - 440) < 70 || y > 600 && y < 760 && x < 700) return '';
      const r = rr(R, 8, 11.5); return `<g filter="url(#dsS)"><circle cx="${f(x)}" cy="${f(y)}" r="${f(r)}" fill="url(#cap)"/><circle cx="${f(x - r * .3)}" cy="${f(y - r * .35)}" r="${f(r * .22)}" fill="#fff" opacity=".7"/></g>`;
    });
    o += `<g filter="url(#dsS)">` + sprinkle(R, 50, 480, 520, 240, (x, y) => `<ellipse cx="${f(x)}" cy="${f(y)}" rx="${f(rr(R, 2, 5))}" ry="${f(rr(R, 1.4, 2.4))}" transform="rotate(${f(R() * 180)} ${f(x)} ${f(y)})" fill="${pick(R, ['#3f8a2b', '#5ca83a', '#78b94a'])}"/>`) + `</g>`;
    o += pepper(R, 70, 480, 470, 190) + salt(R, 30, 480, 450, 190);
    return { defs, body: o };
  }

  /* ---------- 4. Truffle Tagliatelle ---------- */
  function tagliatelle() {
    const R = rng(51);
    const defs = [bump('pasta', { f: .5, oct: 2, s: .45, seed: 3, el: 64 }), bump('trf', { f: .2, oct: 3, s: 2.5, seed: 8 }), roughF('rg', 5, .05, 2),
      `<radialGradient id="cr" cx=".45" cy=".4" r=".7"><stop offset="0" stop-color="#fff6d8"/><stop offset=".8" stop-color="#f5e2a8"/><stop offset="1" stop-color="#ecd490"/></radialGradient>`,
      `<linearGradient id="par" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fffbe6"/><stop offset="1" stop-color="#eed9a0"/></linearGradient>`
    ].join('');
    let o = '';
    o += `<path d="${blob(500, 515, 318, 300, 0, 22, .07, R, 2)}" fill="#f1dca0" opacity=".5" filter="url(#b4)"/>`;
    o += `<g filter="url(#ds)"><path d="${blob(500, 515, 300, 285, 0, 22, .06, R, 2)}" fill="url(#cr)"/></g>`;
    o += `<ellipse cx="400" cy="400" rx="90" ry="44" transform="rotate(-35 400 400)" fill="#fff" opacity=".5" filter="url(#b14)"/>`;
    // ribbons
    const rib = [];
    for (let i = 0; i < 120; i++) {
      const r0 = Math.pow(R(), .8) * 235 + 20, a0 = R() * 6.283, span = rr(R, .9, 3.4), dir = R() > .5 ? 1 : -1, A = rr(R, 8, 26), ph = R() * 6.28, k = rr(R, 2, 5), dr = rr(R, -30, 30);
      const pts = [];
      for (let t = 0; t <= 1.001; t += .09) {
        const th = a0 + dir * span * t, r = r0 + A * Math.sin(k * t * 3 + ph) + dr * t;
        pts.push([500 + Math.cos(th) * r, 508 + Math.sin(th) * r * .98]);
      }
      rib.push({ d: smooth(pts, false), z: R() + r0 / 400 * .3, c: pick(R, ['#f0cc72', '#ebc05c', '#f6d98a', '#e6b64b', '#f2d27e']) });
    }
    rib.sort((a, b) => a.z - b.z);
    let rp = '';
    for (const r of rib) rp += `<path d="${r.d}" transform="translate(2.5 4)" stroke="#6a430a" stroke-opacity=".5" stroke-width="25" fill="none" stroke-linecap="round"/><path d="${r.d}" stroke="${r.c}" stroke-width="22" fill="none" stroke-linecap="round"/><path d="${r.d}" transform="translate(-3.5 -3.5)" stroke="#fff3c4" stroke-opacity=".55" stroke-width="4" fill="none" stroke-linecap="round"/><path d="${r.d}" transform="translate(5 5)" stroke="#a87418" stroke-opacity=".28" stroke-width="3" fill="none" stroke-linecap="round"/>`;
    o += `<g filter="url(#pasta)"><g filter="url(#ds2)">${rp}</g></g>`;
    o += `<g filter="url(#b2)">` + sprinkle(R, 40, 500, 508, 220, (x, y) => `<ellipse cx="${f(x)}" cy="${f(y)}" rx="${f(rr(R, 8, 22))}" ry="${f(rr(R, 2, 4))}" transform="rotate(${f(R() * 180)} ${f(x)} ${f(y)})" fill="#fff" opacity="${f(rr(R, .25, .5))}"/>`) + `</g>`;
    // pasta flecks
    o += sprinkle(R, 120, 500, 508, 230, (x, y) => `<circle cx="${f(x)}" cy="${f(y)}" r="${f(rr(R, .8, 1.8))}" fill="#a9772a" opacity=".5"/>`);
    // parmesan
    for (let i = 0; i < 12; i++) {
      const a = R() * 6.283, d = Math.sqrt(R()) * 190, x = 500 + Math.cos(a) * d, y = 508 + Math.sin(a) * d, l = rr(R, 36, 60), w = rr(R, 12, 20);
      o += `<g transform="translate(${f(x)} ${f(y)}) rotate(${f(R() * 180)})" filter="url(#ds)"><path d="M${-l / 2} 0 Q${-l / 4} ${-w} 0 ${-w * .4} T${l / 2} ${-w * .2} Q${l / 4} ${w} 0 ${w * .5} T${-l / 2} 0Z" fill="url(#par)" stroke="#c9a85a" stroke-opacity=".5" stroke-width="1"/><path d="M${-l * .3} ${-w * .2} Q0 ${-w * .6} ${l * .3} ${-w * .1}" stroke="#fff" stroke-opacity=".8" stroke-width="2" fill="none"/></g>`;
    }
    // truffle
    for (let i = 0; i < 15; i++) {
      const a = R() * 6.283, d = Math.sqrt(R()) * 185, x = 500 + Math.cos(a) * d, y = 508 + Math.sin(a) * d, r = rr(R, 11, 19), rot = R() * 180;
      let v = '';
      for (let j = 0; j < 4; j++) v += `<path d="M${f(rr(R, -r, 0))} ${f(rr(R, -r, r))} Q${f(rr(R, -r, r))} ${f(rr(R, -r, r))} ${f(rr(R, 0, r))} ${f(rr(R, -r, r))}" stroke="#d8cdbd" stroke-opacity="${f(rr(R, .35, .65))}" stroke-width="${f(rr(R, 1, 2))}" fill="none"/>`;
      o += `<g transform="translate(${f(x)} ${f(y)}) rotate(${f(rot)})" filter="url(#ds)"><path d="${blob(0, 0, r * 1.35, r * .7, 0, 10, .22, R, 2.8)}" fill="#1b1410" stroke="#4a3d32" stroke-width="1.4"/>${v}<ellipse cx="${f(-r * .3)}" cy="${f(-r * .3)}" rx="${f(r * .3)}" ry="${f(r * .12)}" fill="#fff" opacity=".18"/></g>`;
    }
    o += `<g filter="url(#dsS)">` + sprinkle(R, 55, 500, 508, 230, (x, y) => `<path d="M${f(x)} ${f(y)} l${f(rr(R, 3, 8))} ${f(rr(R, -3, 3))} l${f(rr(R, -2, 3))} ${f(rr(R, 3, 6))}z" fill="${pick(R, ['#3f8a2b', '#58a63a', '#2f7424'])}"/>`) + `</g>`;
    o += pepper(R, 55, 500, 508, 220);
    return { defs, body: o };
  }

  /* ---------- 5. Strawberry Velvet ---------- */
  const heart = 'M0 62 C-14 50 -46 16 -45 -18 C-44 -46 -20 -56 0 -40 C20 -56 44 -46 45 -18 C46 16 14 50 0 62Z';
  function berryHalf(x, y, rot, s, id) {
    return `<g transform="translate(${f(x)} ${f(y)}) rotate(${f(rot)}) scale(${s})" filter="url(#ds2)"><defs><radialGradient id="${id}" cx=".5" cy=".42" r=".6"><stop offset="0" stop-color="#ffe9ea"/><stop offset=".22" stop-color="#ffb3b9"/><stop offset=".6" stop-color="#ee4256"/><stop offset="1" stop-color="#c3142b"/></radialGradient></defs>
      <path d="${heart}" fill="#b10f26"/><path d="${heart}" transform="scale(.93)" fill="url(#${id})"/>
      <g stroke="#fff" stroke-opacity=".38" stroke-width="1.3">${[...Array(14)].map((_, i) => { const a = i / 14 * 6.283; return `<path d="M0 -2 L${f(Math.cos(a) * 44)} ${f(Math.sin(a) * 40 - 2)}"/>`; }).join('')}</g>
      <ellipse cx="0" cy="-2" rx="9" ry="14" fill="#fff4f4" opacity=".85" filter="url(#b2)"/>
      <path d="M-34 -30 Q-18 -46 -2 -38" stroke="#fff" stroke-opacity=".55" stroke-width="4" fill="none" stroke-linecap="round" filter="url(#b1)"/>
      <g fill="#3e8f2c"><path d="M0 -38 l-12 -9 l12 3z M0 -38 l12 -9 l-12 3z"/></g></g>`;
  }
  function berryWhole(x, y, rot, s, R, id) {
    let seeds = '';
    for (let i = 0; i < 46; i++) { const a = R() * 6.283, d = Math.sqrt(R()), px = Math.cos(a) * 42 * d, py = Math.sin(a) * 44 * d - 2; seeds += `<ellipse cx="${f(px)}" cy="${f(py)}" rx="1.6" ry="2.4" transform="rotate(${f(a * 57)} ${f(px)} ${f(py)})" fill="#f6d77a" stroke="#8c1020" stroke-opacity=".5" stroke-width=".8"/>`; }
    return `<g transform="translate(${f(x)} ${f(y)}) rotate(${f(rot)}) scale(${s})" filter="url(#ds2)"><defs><radialGradient id="${id}" cx=".38" cy=".32" r=".8"><stop offset="0" stop-color="#ff6a78"/><stop offset=".6" stop-color="#d61f36"/><stop offset="1" stop-color="#9c0e22"/></radialGradient></defs>
      <path d="${heart}" fill="url(#${id})" transform="scale(1 1.02)"/>${seeds}
      <ellipse cx="-20" cy="-26" rx="16" ry="7" transform="rotate(-30 -20 -26)" fill="#fff" opacity=".5" filter="url(#b2)"/>
      <g fill="#3d8d2b" stroke="#2a6a1e" stroke-width=".8">${[...Array(7)].map((_, i) => `<path transform="rotate(${i * 51.4 + 10} 0 -10)" d="M0 -10 q-7 -9 0 -20 q7 11 0 20z"/>`).join('')}</g><circle cx="0" cy="-10" r="3" fill="#7bbf55"/></g>`;
  }
  function strawberry() {
    const R = rng(67);
    const defs = [bump('velvet', { f: .9, oct: 2, s: 1.2, seed: 5, el: 62 }), bump('cake', { f: .015, oct: 3, s: 2.2, seed: 7, el: 60 }),
      `<radialGradient id="mg" cx=".38" cy=".32" r=".85"><stop offset="0" stop-color="#fbc9d4"/><stop offset=".55" stop-color="#f198ae"/><stop offset="1" stop-color="#e2718f"/></radialGradient>`,
      `<radialGradient id="mside" cx=".5" cy=".5" r=".5"><stop offset=".9" stop-color="#d95f7d"/><stop offset="1" stop-color="#c24668"/></radialGradient>`,
      `<radialGradient id="cou" cx=".5" cy=".4" r=".8"><stop offset="0" stop-color="#e0213d"/><stop offset=".7" stop-color="#b30f2a"/><stop offset="1" stop-color="#8a0a1f"/></radialGradient>`,
      `<linearGradient id="wc" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fffaee"/><stop offset="1" stop-color="#eadcb9"/></linearGradient>`
    ].join('');
    let o = '';
    // coulis swoosh
    const sw = [];
    for (let t = 0; t <= 1.001; t += .08) { const a = rad(95 + t * 125), w = 28 * Math.sin(Math.PI * t) + 8 + rr(R, -2, 2); sw.push([500 + Math.cos(a) * (310), 505 + Math.sin(a) * (300) , w, a]); }
    const outer = sw.map(([x, y, w, a]) => [x + Math.cos(a) * w, y + Math.sin(a) * w]), inner = sw.map(([x, y, w, a]) => [x - Math.cos(a) * w, y - Math.sin(a) * w]).reverse();
    const swd = smooth(outer, false) + smooth(inner, false).replace('M', 'L') + 'Z';
    o += `<g filter="url(#ds)"><path d="${swd}" fill="url(#cou)"/></g>`;
    o += `<path d="${smooth(sw.slice(1, -1).map(([x, y, w, a]) => [x - Math.cos(a) * w * .25 - 4, y - Math.sin(a) * w * .25 - 4]), false)}" stroke="#ff9aa6" stroke-opacity=".65" stroke-width="5" fill="none" stroke-linecap="round" filter="url(#b2)"/>`;
    [[330, 700, 14], [372, 730, 8], [300, 650, 6], [610, 730, 9]].forEach(([x, y, r]) => { o += `<g filter="url(#dsS)"><circle cx="${x}" cy="${y}" r="${r}" fill="url(#cou)"/><ellipse cx="${x - r * .3}" cy="${y - r * .35}" rx="${r * .3}" ry="${r * .17}" fill="#fff" opacity=".7"/></g>`; });
    // crumbs & dried raspberry
    o += `<g filter="url(#dsS)">` + sprinkle(R, 38, 640, 640, 150, (x, y) => `<path d="${blob(x, y, rr(R, 3, 7), rr(R, 2.5, 5), R() * 180, 7, .25, R)}" fill="${pick(R, ['#d9b47a', '#c99a5c', '#e8cb98'])}"/>`) + sprinkle(R, 14, 640, 640, 160, (x, y) => `<path d="${blob(x, y, rr(R, 4, 8), rr(R, 3, 6), R() * 180, 7, .25, R)}" fill="${pick(R, ['#d4415f', '#e8607c', '#b92a48'])}"/>`) + `</g>`;
    // mousse
    o += `<g filter="url(#ds2)"><circle cx="500" cy="495" r="190" fill="url(#mside)"/></g>`;
    o += `<g filter="url(#cake)"><circle cx="500" cy="495" r="184" fill="url(#mg)"/></g><g filter="url(#velvet)" opacity=".9"><circle cx="500" cy="495" r="180" fill="url(#mg)"/></g>`;
    o += `<circle cx="500" cy="495" r="182" fill="none" stroke="#fff" stroke-opacity=".45" stroke-width="3" filter="url(#b2)"/>`;
    o += `<ellipse cx="450" cy="445" rx="70" ry="38" transform="rotate(-35 450 445)" fill="#fff" opacity=".28" filter="url(#b14)"/>`;
    // berries ring
    const halves = [-80, -32, 18, 66, 222, 272], whole = [128, 176];
    halves.forEach((a, i) => { const t = rad(a), d = 268; o += berryHalf(500 + Math.cos(t) * d, 505 + Math.sin(t) * d, a + 90 + rr(R, -25, 25), rr(R, .95, 1.12), 'bh' + i); });
    whole.forEach((a, i) => { const t = rad(a), d = 270; o += berryWhole(500 + Math.cos(t) * d, 505 + Math.sin(t) * d, a - 90 + rr(R, -30, 30), 1.12, R, 'bw' + i); });
    // on top: half berry + mint
    o += berryHalf(520, 470, 25, 1.05, 'bt');
    o += leaf(468, 520, 58, 22, -50, { id: 'm1', c1: '#2a6f2a', c2: '#4aa043', veins: 4 }) + leaf(560, 530, 52, 20, 40, { id: 'm2', c1: '#2a6f2a', c2: '#56ad48', veins: 4 }) + leaf(445, 480, 44, 17, -100, { id: 'm3', c1: '#2f7a2e', c2: '#5cb54c', veins: 3 });
    // white chocolate shards
    [[690, 360, 30, 70, 40], [330, 330, 24, 60, -30]].forEach(([x, y, w, h, a], i) => { o += `<g transform="translate(${x} ${y}) rotate(${a})" filter="url(#ds)"><path d="M${-w / 2} ${-h / 2} L${w / 2} ${-h / 2 + 8} L${w / 2 - 6} ${h / 2} L${-w / 2 + 4} ${h / 2 - 10}Z" fill="url(#wc)"/><path d="M${-w / 2 + 4} ${-h / 2 + 4} L${w / 2 - 4} ${-h / 2 + 10}" stroke="#fff" stroke-width="2" opacity=".9"/></g>`; });
    // icing sugar
    o += sprinkle(R, 260, 500, 500, 300, (x, y) => `<circle cx="${f(x)}" cy="${f(y)}" r="${f(rr(R, .6, 2))}" fill="#fff" opacity="${f(rr(R, .4, .9))}"/>`);
    return { defs, body: o };
  }

  const DISHES = { avocado, burrata, salmon, tagliatelle, strawberry };

  function svg(key) {
    const d = DISHES[key]();
    return `<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="1200" height="1200" viewBox="0 0 1200 1200"><defs>${COMMON}${d.defs}</defs>${plate()}<g transform="translate(600 604) scale(1.13) translate(-500 -500)">${d.body}</g></svg>`;
  }

  /* Rasterise to a canvas once (smooth animation afterwards). */
  function render(key, size = 1400) {
    return new Promise((resolve, reject) => {
      const url = URL.createObjectURL(new Blob([svg(key)], { type: 'image/svg+xml' }));
      const img = new Image();
      img.onload = () => { const c = document.createElement('canvas'); c.width = c.height = size; c.getContext('2d').drawImage(img, 0, 0, size, size); URL.revokeObjectURL(url); resolve(c); };
      img.onerror = e => { URL.revokeObjectURL(url); reject(e); };
      img.src = url;
    });
  }
  return { svg, render, keys: Object.keys(DISHES) };
})();
