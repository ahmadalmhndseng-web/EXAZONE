// Motion Ad Engine — builds a whole ad (DOM + one GSAP timeline) from window.AD (see ad.config.js).
// Exposes window.tl (paused), window.DURATION, window.CUES (sound cue times), window.SCENE_TIMES.
(function () {
  const AD = window.AD, ICONS = window.AD_ICONS;
  const W = 1080, H = 1920;
  const LANG = AD.lang || 'ar', RTL = LANG === 'ar';
  document.documentElement.lang = LANG; document.documentElement.dir = RTL ? 'rtl' : 'ltr';
  const PAL = (window.AD_PALETTES || {})[(AD.brand || {}).palette] || {};
  const B = Object.assign({ name: 'Brand', tagline: '', primary: '#E63B2E', secondary: '#FFC233', light: '#FFF5E9', dark: '#1B1410', icon: 'star' }, PAL, AD.brand || {});
  const STYLE_NAME = AD.style || 'swoosh';
  const stage = document.getElementById('stage');
  stage.classList.add('st-' + STYLE_NAME);

  // ---------- deterministic randomness (renders must be identical every time)
  let seed = AD.seed || 11;
  const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  const rr = (a, b) => a + (b - a) * rnd();

  // ---------- fonts (loaded from node_modules/@fontsource, works offline)
  // Professional Arabic + Latin fonts (all from @fontsource, installed by ad.sh). [package, weights, subsets]
  const FONTS = {
    Cairo: ['cairo', [400, 500, 600, 700, 800, 900], ['arabic', 'latin']],
    Tajawal: ['tajawal', [300, 400, 500, 700, 800, 900], ['arabic', 'latin']],
    Almarai: ['almarai', [300, 400, 700, 800], ['arabic', 'latin']],
    Alexandria: ['alexandria', [300, 400, 500, 600, 700, 800, 900], ['arabic', 'latin']],
    'IBM Plex Sans Arabic': ['ibm-plex-sans-arabic', [300, 400, 500, 600, 700], ['arabic', 'latin']],
    'Readex Pro': ['readex-pro', [300, 400, 500, 600, 700], ['arabic', 'latin']],
    'Noto Kufi Arabic': ['noto-kufi-arabic', [400, 500, 600, 700, 800, 900], ['arabic', 'latin']],
    Vazirmatn: ['vazirmatn', [300, 400, 500, 700, 800, 900], ['arabic', 'latin']],
    'El Messiri': ['el-messiri', [400, 500, 600, 700], ['arabic', 'latin']],
    'Reem Kufi': ['reem-kufi', [400, 500, 600, 700], ['arabic', 'latin']],
    'Aref Ruqaa': ['aref-ruqaa', [400, 700], ['arabic', 'latin']],
    'Markazi Text': ['markazi-text', [400, 500, 600, 700], ['arabic', 'latin']],
    Amiri: ['amiri', [400, 700], ['arabic', 'latin']],
    Marhey: ['marhey', [400, 500, 600, 700], ['arabic', 'latin']],
    Lalezar: ['lalezar', [400], ['arabic', 'latin']],
    Changa: ['changa', [400, 500, 600, 700, 800], ['arabic', 'latin']],
    Poppins: ['poppins', [300, 400, 500, 600, 700, 800, 900], ['latin']],
    'Playfair Display': ['playfair-display', [400, 500, 700, 900], ['latin']],
  };
  const RANGES = {
    arabic: 'U+0600-06FF,U+0750-077F,U+0870-08FF,U+200C-200E,U+2010-2011,U+204F,U+2E41,U+FB50-FDFF,U+FE70-FEFF',
    latin: 'U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+2000-206F,U+20AC,U+2122,U+2212,U+FEFF',
  };
  function fontCSS(fam) {
    const f = FONTS[fam]; if (!f) return '';
    return f[1].flatMap(w => f[2].map(s => `@font-face{font-family:'${fam}';font-weight:${w};font-display:block;unicode-range:${RANGES[s]};src:url(node_modules/@fontsource/${f[0]}/files/${f[0]}-${s}-${w}-normal.woff2) format('woff2')}`)).join('\n');
  }

  // ---------- helpers
  const lum = hex => { const n = parseInt(hex.slice(1), 16); const c = [n >> 16, (n >> 8) & 255, n & 255].map(v => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4 }); return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]; };
  const inkOn = bg => lum(bg) > .35 ? B.dark : '#fff';
  const AR_DIG = '٠١٢٣٤٥٦٧٨٩';
  const digits = s => (RTL && AD.arabicDigits !== false) ? String(s).replace(/[0-9]/g, d => AR_DIG[d]) : String(s);
  const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;');
  // "*word*" marks the accent colour. Words are wrapped whole (never per letter: Arabic letters must stay joined).
  function rich(text) {
    let acc = false;
    return String(text).split('\n').map(line => line.split(' ').filter(x => x !== '').map(word => {
      let inner = '';
      for (const part of word.split(/(\*)/)) {
        if (part === '*') { acc = !acc; continue; }
        if (part) inner += acc ? `<span class="acc">${esc(part)}</span>` : esc(part);
      }
      return `<span class="w">${inner}</span>`;
    }).join(' ')).join('<br>');
  }
  const T = (text, cls = '', style = '') => text ? `<div class="txt ${cls}" style="${style}">${rich(text)}</div>` : '';
  function svgIcon(name, size, cls = '', style = '') {
    const ic = ICONS[name] || ICONS.star; const body = ic.body || ic.layers.join('');
    return `<svg class="${cls}" style="${style}" width="${size}" height="${size}" viewBox="${ic.vb}">${body}</svg>`;
  }
  function maskIcon(name, size, cls = '', style = '') {
    const ic = ICONS[name] || ICONS.star; const body = ic.body || ic.layers.join('');
    const url = 'data:image/svg+xml;utf8,' + encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="${ic.vb}">${body}</svg>`);
    return `<div class="mask ${cls}" style="width:${size}px;height:${size}px;-webkit-mask-image:url('${url}');mask-image:url('${url}');${style}"></div>`;
  }
  const icon = (name, size, cls, style) => (S.iconMode === 'mono' ? maskIcon(name, size, cls, 'color:var(--accent);' + (style || '')) : svgIcon(name, size, cls, style));
  const logoMark = size => B.logoImage ? `<img src="${B.logoImage}" style="width:${size}px;height:${size}px;object-fit:contain">` : maskIcon(B.icon, size);
  const CHECK = c => `<svg width="34" height="34" viewBox="0 0 30 30"><path d="M5 16 L12 23 L25 8" fill="none" stroke="${c}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
  const BTN_ICONS = {
    whatsapp: '<svg width="62" height="62" viewBox="0 0 32 32"><path d="M16 3.5a12.5 12.5 0 0 0-10.8 18.8L3.5 28.5l6.4-1.7A12.5 12.5 0 1 0 16 3.5z" fill="none" stroke="currentColor" stroke-width="2.6"/><path d="M11.6 9.6c.4-.4 1-.4 1.3 0l1.5 2c.3.4.2.9-.1 1.2l-.8.8c.8 1.8 2.3 3.3 4.1 4.1l.8-.8c.3-.3.8-.4 1.2-.1l2 1.5c.4.3.4.9 0 1.3l-1 1c-.8.8-2 1-3 .6-3.3-1.4-5.9-4-7.3-7.3-.4-1-.2-2.2.6-3z" fill="currentColor"/></svg>',
    call: '<svg width="58" height="58" viewBox="0 0 32 32"><path d="M8 4c.8-.8 2-.8 2.6 0l3 4c.6.8.4 1.8-.2 2.4l-1.6 1.6c1.6 3.6 4.6 6.6 8.2 8.2l1.6-1.6c.6-.6 1.6-.8 2.4-.2l4 3c.8.6.8 1.8 0 2.6l-2 2c-1.6 1.6-4 2-6 1.2C13.4 24.6 7.4 18.6 4.8 12c-.8-2-.4-4.4 1.2-6z" fill="currentColor"/></svg>',
    download: '<svg width="58" height="58" viewBox="0 0 32 32"><path d="M16 4v16m-7-7 7 7 7-7M5 26h22" fill="none" stroke="currentColor" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    location: '<svg width="58" height="58" viewBox="0 0 32 32"><path d="M16 30C10 22 6 18 6 12a10 10 0 0 1 20 0c0 6-4 10-10 18z" fill="currentColor"/><circle cx="16" cy="12" r="4" fill="var(--btn)"/></svg>',
    book: '<svg width="58" height="58" viewBox="0 0 32 32"><rect x="4" y="6" width="24" height="22" rx="4" fill="none" stroke="currentColor" stroke-width="3"/><path d="M4 13h24M10 3v6M22 3v6M11 20l3 3 6-6" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round"/></svg>',
    shop: '<svg width="58" height="58" viewBox="0 0 32 32"><path d="M6 10h20l-2 18H8z" fill="currentColor"/><path d="M11 12V8a5 5 0 0 1 10 0v4" fill="none" stroke="currentColor" stroke-width="3"/></svg>',
  };

  // ---------- cue + timing bookkeeping
  const CUES = { whoosh: [], pops: [], hits: [] };
  const cue = (k, t) => CUES[k].push(+t.toFixed(2));
  const tl = gsap.timeline({ paused: true, defaults: { ease: 'power3.out' } });
  const wipeFrom = RTL ? 'inset(0 0 0 100%)' : 'inset(0 100% 0 0)';

  // ================= STYLES =================
  // Each style decides: fonts, colour surfaces per scene, how text/items/logos enter, scene transitions, overlays.
  const STYLES = {
    swoosh: {
      label: 'Swoosh (clean app-launch, two colours + flowing line)',
      fonts: { ar: ['Cairo', 'Cairo'], en: ['Poppins', 'Poppins'] }, headW: 900, speed: 1, mood: 'energetic', bpm: 120, iconMode: 'color',
      surface(i) {
        const A = { bg: B.primary, ink: '#fff', accent: B.secondary, sub: 'rgba(255,255,255,.85)', card: '#fff', cardInk: B.dark, cardSub: '#8a7a70', pill: '#fff', pillInk: B.primary, stampAcc: B.dark, btn: '#fff', btnInk: B.primary, price: B.primary, priceInk: '#fff' };
        const L = { bg: B.light, ink: B.dark, accent: B.primary, sub: '#8a7a70', card: '#fff', cardInk: B.dark, cardSub: '#8a7a70', pill: B.primary, pillInk: '#fff', stampAcc: B.secondary, btn: B.primary, btnInk: '#fff' };
        return i % 2 ? L : A;
      },
      textIn(el, t, d = .5) { tl.fromTo(el, { clipPath: wipeFrom }, { clipPath: 'inset(0 0 0 0%)', duration: d, ease: 'power2.inOut', immediateRender: true }, t); },
      itemsIn(els, t) { tl.from(els, { x: RTL ? 500 : -500, opacity: 0, duration: .5, stagger: .2, ease: 'back.out(1.6)' }, t); els.forEach((e, i) => cue('pops', t + i * .2 + .1)); },
      popIn(el, t) { tl.from(el, { scale: 0, rotation: -15, duration: .5, ease: 'back.out(2.2)' }, t); cue('pops', t); },
      setup() {
        stage.insertAdjacentHTML('beforeend', `<svg id="swoosh" viewBox="0 0 ${W} ${H}"><path id="sw" d="M1200 1500 C 800 1650 300 1500 380 1200 C 450 950 900 1050 700 700 C 560 450 200 500 -150 380" fill="none" stroke-width="44" stroke-linecap="round"/></svg>`);
        this.sw = document.getElementById('sw'); this.L = this.sw.getTotalLength(); gsap.set(this.sw, { strokeDasharray: this.L, strokeDashoffset: this.L });
      },
      transition(t, prev, next, surf) {
        tl.set(this.sw, { stroke: surf.bg, strokeDashoffset: this.L }, t - .3);
        tl.to(this.sw, { strokeDashoffset: 0, duration: .35, ease: 'power2.in' }, t - .3);
        tl.to(this.sw, { strokeDashoffset: -this.L, duration: .35, ease: 'power2.out' }, t + .05);
        tl.fromTo(next, { opacity: 0 }, { opacity: 1, duration: .25, ease: 'none', immediateRender: false }, t);
        cue('whoosh', t - .3);
      },
    },



    tale: {
      label: 'Tale (storytelling, soft crossfades, caption pill)',
      fonts: { ar: ['Alexandria', 'Cairo'], en: ['Poppins', 'Poppins'] }, headW: 900, speed: 1, mood: 'chill', bpm: 96, iconMode: 'mono',
      surface(i) {
        const R = '#CE1126', G = '#007A3D', D = '#00632F';
        return [
          { bg: '#fff', ink: D, accent: R, sub: '#5b6b61', card: '#F1F6F2', cardInk: D, cardSub: '#5b6b61', pill: G, pillInk: '#fff', stampAcc: R, btn: R, btnInk: '#fff' },
          { bg: R, ink: '#fff', accent: '#CFFADC', sub: 'rgba(255,255,255,.9)', card: '#fff', cardInk: D, cardSub: '#5b6b61', pill: '#fff', pillInk: R, stampAcc: '#fff', btn: '#fff', btnInk: R },
          { bg: G, ink: '#fff', accent: '#FFFFFF', sub: 'rgba(255,255,255,.9)', card: '#fff', cardInk: D, cardSub: '#5b6b61', pill: '#fff', pillInk: G, stampAcc: '#fff', btn: '#fff', btnInk: G },
        ][i % 3];
      },
      textIn(el, t) { tl.from(el.querySelectorAll('.w'), { y: 36, opacity: 0, duration: .5, stagger: .1, ease: 'power2.out' }, t); },
      itemsIn(els, t) { tl.from(els, { y: 80, opacity: 0, duration: .45, stagger: .15, ease: 'power3.out' }, t); els.forEach((e, i) => cue('pops', t + i * .15 + .1)); },
      popIn(el, t) { tl.from(el, { scale: .4, opacity: 0, duration: .45, ease: 'back.out(2)' }, t); cue('pops', t + .1); },
      sceneExtra(s) { return s.cap ? `<div class="cap" style="position:absolute;left:50px;right:50px;top:${s.capTop || 1540}px;text-align:center;z-index:6"><span style="display:inline-block;background:rgba(255,255,255,.96);color:#00632F;border-radius:46px;padding:20px 44px;font-weight:900;font-size:52px;box-shadow:0 14px 40px rgba(0,60,30,.28)">${esc(s.cap)}</span></div>` : ''; },
      onScene(el, t, dur) { const c = el.querySelector('.cap'); if (c) { tl.fromTo(c, { opacity: 0, y: 30 }, { opacity: 1, y: 0, duration: .4, immediateRender: true }, t + (el.dataset.capAt ? +el.dataset.capAt : .4)); tl.to(c, { opacity: 0, duration: .3 }, t + dur - .4); } },
      transition(t, prev, next) {
        tl.fromTo(next, { opacity: 0 }, { opacity: 1, duration: .5, ease: 'none', immediateRender: false }, t - .15);
        tl.from(next.querySelector('.inner'), { scale: 1.05, duration: .9, ease: 'power2.out' }, t - .15);
        cue('whoosh', t - .2);
      },
    },

    baghdad: {
      label: 'Baghdad (white / red / green, 1.5s shots, hard cuts)',
      fonts: { ar: ['Alexandria', 'Cairo'], en: ['Poppins', 'Poppins'] }, headW: 900, speed: 1, mood: 'energetic', bpm: 132, iconMode: 'mono',
      surface(i) {
        const R = '#CE1126', G = '#007A3D', D = '#00632F';
        return [
          { bg: '#fff', ink: D, accent: R, sub: '#5b6b61', card: '#F1F6F2', cardInk: D, cardSub: '#5b6b61', pill: G, pillInk: '#fff', stampAcc: R, btn: R, btnInk: '#fff' },
          { bg: R, ink: '#fff', accent: '#CFFADC', sub: 'rgba(255,255,255,.9)', card: '#fff', cardInk: D, cardSub: '#5b6b61', pill: '#fff', pillInk: R, stampAcc: '#fff', btn: '#fff', btnInk: R },
          { bg: G, ink: '#fff', accent: '#FFFFFF', sub: 'rgba(255,255,255,.9)', card: '#fff', cardInk: D, cardSub: '#5b6b61', pill: '#fff', pillInk: G, stampAcc: '#fff', btn: '#fff', btnInk: G },
        ][i % 3];
      },
      textIn(el, t) { tl.from(el.querySelectorAll('.w'), { scale: 2.4, opacity: 0, filter: 'blur(12px)', duration: .3, stagger: .06, ease: 'power4.out' }, t); },
      itemsIn(els, t) { tl.from(els, { x: i => (i % 2 ? 1 : -1) * 1200, skewX: i => (i % 2 ? -25 : 25), duration: .3, stagger: .08, ease: 'power4.out' }, t); els.forEach((e, i) => cue('pops', t + i * .08 + .1)); },
      popIn(el, t) { tl.from(el, { scale: 3, opacity: 0, duration: .3, ease: 'power4.out' }, t); cue('pops', t + .08); },
      setup() { stage.insertAdjacentHTML('beforeend', '<div id="flash"></div>'); },
      transition(t, prev, next) {
        tl.set(next, { opacity: 1 }, t);
        tl.from(next.querySelector('.inner'), { scale: 1.2, duration: .3, ease: 'power3.out' }, t);
        tl.fromTo('#flash', { opacity: .8 }, { opacity: 0, duration: .14, ease: 'none', immediateRender: false }, t);
        tl.to(prev.querySelector('.inner'), { scale: .85, opacity: 0, duration: .1, ease: 'power2.in' }, t - .1);
        cue('whoosh', t - .12);
      },
    },

    kinetic: {
      label: 'Kinetic (bold typography, hard cuts, flashes — high energy)',
      fonts: { ar: ['Alexandria', 'Cairo'], en: ['Poppins', 'Poppins'] }, headW: 900, speed: .85, mood: 'energetic', bpm: 128, iconMode: 'color',
      surface(i) {
        const D = '#0B0B0B';
        return [
          { bg: D, ink: '#fff', accent: B.primary, sub: '#9a9a9a', card: '#1c1c1c', cardInk: '#fff', cardSub: '#9a9a9a', pill: B.primary, pillInk: '#fff', stampAcc: '#fff', btn: B.primary, btnInk: '#fff' },
          { bg: B.primary, ink: '#fff', accent: inkOn(B.primary) === '#fff' ? D : '#fff', sub: 'rgba(255,255,255,.85)', card: D, cardInk: '#fff', cardSub: '#bbb', pill: D, pillInk: '#fff', stampAcc: B.primary, btn: D, btnInk: '#fff', price: B.primary, priceInk: '#fff' },
          { bg: '#fff', ink: D, accent: B.primary, sub: '#777', card: '#F1F1F1', cardInk: D, cardSub: '#777', pill: D, pillInk: '#fff', stampAcc: B.primary, btn: B.primary, btnInk: '#fff' },
        ][i % 3];
      },
      textIn(el, t) { tl.from(el.querySelectorAll('.w'), { scale: 2.6, opacity: 0, filter: 'blur(14px)', duration: .4, stagger: .07, ease: 'power4.out' }, t); },
      itemsIn(els, t) { tl.from(els, { x: i => (i % 2 ? 1 : -1) * 1200, skewX: i => (i % 2 ? -25 : 25), duration: .38, stagger: .1, ease: 'power4.out' }, t); els.forEach((e, i) => cue('pops', t + i * .1 + .15)); },
      popIn(el, t) { tl.from(el, { scale: 3.5, opacity: 0, duration: .35, ease: 'power4.out' }, t); cue('pops', t + .1); },
      setup() { stage.insertAdjacentHTML('beforeend', '<div id="flash"></div>'); },
      sceneExtra(s) { return `<div class="wm">${esc(B.name)} ${esc(B.name)}</div>`; },
      onScene(el, t, dur) { const wm = el.querySelector('.wm'); if (wm) tl.fromTo(wm, { x: RTL ? -300 : 300 }, { x: RTL ? 300 : -300, duration: dur + .4, ease: 'none', immediateRender: true }, t); },
      transition(t, prev, next) {
        tl.set(next, { opacity: 1 }, t);
        tl.from(next.querySelector('.inner'), { scale: 1.25, duration: .35, ease: 'power3.out' }, t);
        tl.fromTo('#flash', { opacity: .9 }, { opacity: 0, duration: .16, ease: 'none', immediateRender: false }, t);
        tl.to(prev.querySelector('.inner'), { scale: .8, opacity: 0, duration: .12, ease: 'power2.in' }, t - .12);
        cue('whoosh', t - .15);
      },
    },

    luxury: {
      label: 'Luxury (dark + gold, serif, slow elegant fades)',
      fonts: { ar: ['Amiri', 'Tajawal'], en: ['Playfair Display', 'Poppins'] }, headW: 700, speed: 1.3, mood: 'luxury', bpm: 84, iconMode: 'mono',
      surface(i) {
        const gold = B.gold || '#D4AF6A';
        return { bg: '#0D0D10', bgCss: i % 2 ? 'radial-gradient(circle at 50% 38%,#26232a 0%,#0b0b0d 72%)' : 'radial-gradient(circle at 50% 62%,#24242b 0%,#0b0b0d 72%)', ink: '#F4EDE1', accent: gold, sub: '#a89f90', card: 'rgba(255,255,255,.04)', cardInk: '#F4EDE1', cardSub: '#a89f90', pill: 'transparent', pillInk: gold, stampAcc: gold, btn: gold, btnInk: '#111', star: gold, glow: gold };
      },
      textIn(el, t) { tl.from(el, { y: 40, opacity: 0, filter: 'blur(10px)', duration: .9, ease: 'power2.out' }, t); },
      itemsIn(els, t) { tl.from(els, { y: 50, opacity: 0, duration: .7, stagger: .25, ease: 'power2.out' }, t); },
      popIn(el, t) { tl.from(el, { scale: .85, opacity: 0, duration: .9, ease: 'power2.out' }, t); },
      setup() {
        const gold = B.gold || '#D4AF6A';
        stage.insertAdjacentHTML('beforeend', `<div class="ovl" style="background:radial-gradient(circle,transparent 55%,rgba(0,0,0,.55) 100%)"></div>
          <div class="ovl" id="frame" style="inset:44px;border:2px solid ${gold};opacity:.45"></div>
          <div class="ovl" id="gline" style="inset:auto 0 auto 0;top:50%;height:3px;background:linear-gradient(90deg,transparent,${gold},transparent);transform:scaleX(0)"></div>`);
        tl.from('#frame', { scale: 1.06, opacity: 0, duration: 1.4, ease: 'power2.out' }, 0);
      },
      transition(t, prev, next) {
        tl.to(prev.querySelector('.inner'), { opacity: 0, y: -30, duration: .45, ease: 'power2.in' }, t - .45);
        tl.fromTo('#gline', { scaleX: 0, opacity: 1 }, { scaleX: 1, duration: .5, ease: 'power2.inOut', immediateRender: false }, t - .45);
        tl.to('#gline', { opacity: 0, duration: .3 }, t + .05);
        tl.fromTo(next, { opacity: 0 }, { opacity: 1, duration: .6, ease: 'none', immediateRender: false }, t);
        cue('whoosh', t - .45);
      },
    },

    pop: {
      label: 'Pop (playful colours, sticker cards, elastic bounces, confetti)',
      fonts: { ar: ['Lalezar', 'Cairo'], en: ['Poppins', 'Poppins'] }, headW: 400, speed: 1, mood: 'energetic', bpm: 124, iconMode: 'color',
      surface(i) {
        const bgs = [B.primary, '#FFD23F', '#3EC1F3', '#FF5DA2', '#7B61FF'];
        const bg = bgs[i % bgs.length], ink = inkOn(bg);
        const accent = bg === B.primary ? '#FFD23F' : (ink === '#fff' ? '#FFD23F' : (bg === '#FFD23F' ? B.primary : '#fff'));
        return { bg, ink, accent: lum(accent) === lum(bg) ? B.dark : accent, sub: ink === '#fff' ? 'rgba(255,255,255,.9)' : 'rgba(27,20,16,.75)', card: '#fff', cardInk: B.dark, cardSub: '#777', pill: '#fff', pillInk: B.dark, stampAcc: B.primary, btn: B.primary, btnInk: '#fff', price: B.primary, priceInk: '#fff', star: bg === '#FFD23F' ? B.dark : '#FFD23F', headW: 400 };
      },
      textIn(el, t) { tl.from(el.querySelectorAll('.w'), { scale: 0, rotation: () => rr(-25, 25), duration: .6, stagger: .08, ease: 'elastic.out(1,.5)' }, t); cue('pops', t); },
      itemsIn(els, t) { els.forEach((e, i) => gsap.set(e, { rotation: i % 2 ? 2.5 : -2.5 })); tl.from(els, { scale: 0, rotation: i => (i % 2 ? 18 : -18), duration: .6, stagger: .15, ease: 'elastic.out(1,.55)' }, t); els.forEach((e, i) => cue('pops', t + i * .15)); },
      popIn(el, t) { tl.from(el, { scale: 0, rotation: -180, duration: .7, ease: 'elastic.out(1,.5)' }, t); cue('pops', t); },
      sceneExtra() { const cols = ['#fff', '#FFD23F', '#1B1410', '#3EC1F3', '#FF5DA2']; let h = ''; for (let k = 0; k < 16; k++) h += `<i class="confetti" style="background:${cols[k % 5]};width:${rr(16, 34)}px;height:${rr(16, 34)}px;border-radius:${k % 3 ? '50%' : '6px'}"></i>`; return h; },
      onScene(el, t) {
        el.querySelectorAll('.confetti').forEach(c => { const a = rr(0, Math.PI * 2), r = rr(380, 620);
          tl.fromTo(c, { x: 0, y: 0, scale: 0, opacity: 1 }, { x: Math.cos(a) * r, y: Math.sin(a) * r, scale: 1, rotation: rr(-200, 200), duration: .8, ease: 'power3.out', immediateRender: true }, t + .05);
          tl.to(c, { opacity: 0, duration: .4 }, t + .7); });
      },
      transition(t, prev, next) {
        tl.set(next, { opacity: 1 }, t - .2);
        tl.fromTo(next, { clipPath: 'circle(0% at 50% 55%)' }, { clipPath: 'circle(150% at 50% 55%)', duration: .55, ease: 'power3.inOut', immediateRender: true }, t - .2);
        cue('whoosh', t - .25);
      },
    },

    neon: {
      label: 'Neon (dark, glowing outlines, glitch flicker — night/tech/gaming)',
      fonts: { ar: ['Changa', 'Changa'], en: ['Changa', 'Changa'] }, headW: 800, speed: .95, mood: 'energetic', bpm: 124, iconMode: 'mono',
      surface(i) {
        const glow = B.primary, cyan = B.neon || '#22E4FF';
        return { bg: i % 2 ? '#0B0718' : '#07070D', ink: '#fff', accent: cyan, sub: '#b7b3d6', card: 'transparent', cardInk: '#fff', cardSub: '#b7b3d6', pill: 'transparent', pillInk: '#fff', stampAcc: cyan, btn: glow, btnInk: '#fff', glow, star: cyan };
      },
      flick(els, t, stagger = 0) {
        gsap.set(els, { opacity: 0 });
        tl.to(els, { keyframes: [{ opacity: 1, duration: .04 }, { opacity: .15, duration: .05 }, { opacity: 1, duration: .04 }, { opacity: .35, duration: .06 }, { opacity: 1, duration: .08 }], stagger }, t);
        tl.from(els, { x: () => rr(-30, 30), skewX: () => rr(-12, 12), duration: .3, stagger, ease: 'steps(4)' }, t);
      },
      textIn(el, t) { this.flick(el, t); },
      itemsIn(els, t) { this.flick(els, t, .15); els.forEach((e, i) => cue('pops', t + i * .15)); },
      popIn(el, t) { this.flick(el, t); tl.from(el, { scale: 1.3, duration: .35 }, t); cue('pops', t); },
      setup() {
        stage.insertAdjacentHTML('beforeend', `<div class="ovl" style="background:repeating-linear-gradient(0deg,rgba(255,255,255,.035) 0 2px,transparent 2px 6px)"></div>
          <div class="ovl" style="background:radial-gradient(circle,transparent 50%,rgba(0,0,0,.6) 100%)"></div>
          <div class="ovl" id="glitch" style="opacity:0"><i style="position:absolute;left:0;right:0;top:22%;height:70px;background:${B.primary}"></i><i style="position:absolute;left:0;right:0;top:58%;height:40px;background:${B.neon || '#22E4FF'}"></i><i style="position:absolute;left:0;right:0;top:76%;height:16px;background:#fff"></i></div>`);
      },
      sceneExtra() { return `<div style="position:absolute;left:-20%;right:-20%;bottom:-6%;height:42%;transform:perspective(500px) rotateX(62deg);background-image:linear-gradient(var(--glow) 2px,transparent 2px),linear-gradient(90deg,var(--glow) 2px,transparent 2px);background-size:120px 120px;opacity:.28;z-index:0"></div>`; },
      transition(t, prev, next) {
        tl.set(next, { opacity: 1 }, t);
        tl.fromTo('#glitch', { opacity: 1, x: -60 }, { x: 80, opacity: 0, duration: .18, ease: 'steps(3)', immediateRender: false }, t - .05);
        tl.fromTo(next, { x: -24 }, { keyframes: [{ x: 18, duration: .04 }, { x: -10, duration: .04 }, { x: 0, duration: .05 }], immediateRender: false }, t);
        cue('whoosh', t - .1);
      },
    },

    minimal: {
      label: 'Minimal (Apple-like white space, soft shadows, silky mask reveals)',
      fonts: { ar: ['IBM Plex Sans Arabic', 'IBM Plex Sans Arabic'], en: ['Poppins', 'Poppins'] }, headW: 700, speed: 1.05, mood: 'chill', bpm: 100, iconMode: 'color',
      surface(i) { return { bg: i % 2 ? '#F5F6F8' : '#FFFFFF', ink: '#111418', accent: B.primary, sub: '#6B7280', card: '#fff', cardInk: '#111418', cardSub: '#6B7280', pill: '#F1F3F5', pillInk: '#111418', stampAcc: '#fff', btn: B.primary, btnInk: '#fff', price: B.primary, priceInk: '#fff' }; },
      textIn(el, t) { tl.from(el.querySelectorAll('.w'), { yPercent: 110, opacity: 0, duration: .75, stagger: .06, ease: 'expo.out' }, t); },
      itemsIn(els, t) { tl.from(els, { y: 50, opacity: 0, duration: .7, stagger: .12, ease: 'expo.out' }, t); els.forEach((e, i) => cue('pops', t + i * .12)); },
      popIn(el, t) { tl.from(el, { scale: .6, opacity: 0, duration: .8, ease: 'expo.out' }, t); cue('pops', t); },
      setup() { stage.insertAdjacentHTML('beforeend', `<div class="ovl" id="prog" style="inset:auto 0 0 0;height:10px;background:${B.primary};transform-origin:${RTL ? 'right' : 'left'};transform:scaleX(0)"></div>`); },
      finish(T) { tl.to('#prog', { scaleX: 1, duration: T, ease: 'none' }, 0); },
      transition(t, prev, next) {
        tl.set(next, { opacity: 1 }, t - .3);
        tl.fromTo(next, { yPercent: 100 }, { yPercent: 0, duration: .65, ease: 'power4.inOut', immediateRender: true }, t - .3);
        tl.to(prev.querySelector('.inner'), { y: -260, opacity: 0, duration: .55, ease: 'power3.in' }, t - .3);
        cue('whoosh', t - .3);
      },
    },

    gradient: {
      label: 'Gradient (vivid moving mesh gradients, glass cards, blur transitions)',
      fonts: { ar: ['Readex Pro', 'Readex Pro'], en: ['Poppins', 'Poppins'] }, headW: 700, speed: 1, mood: 'energetic', bpm: 112, iconMode: 'color',
      surface(i) {
        const g = [B.primary, B.secondary, B.tertiary || '#7B61FF'], a = g[i % 3], b = g[(i + 2) % 3];
        return { bg: a, bgCss: `linear-gradient(${150 + i * 25}deg, ${a} 0%, ${b} 100%)`, b1: g[(i + 1) % 3], b2: b, ink: '#fff', accent: B.highlight || '#FFE066', sub: 'rgba(255,255,255,.82)', card: 'rgba(255,255,255,.16)', cardInk: '#fff', cardSub: 'rgba(255,255,255,.78)', pill: 'rgba(255,255,255,.18)', pillInk: '#fff', stampAcc: B.highlight || '#FFE066', btn: '#fff', btnInk: a, price: '#fff', priceInk: B.primary };
      },
      textIn(el, t) { tl.from(el.querySelectorAll('.w'), { y: 40, scale: .9, opacity: 0, filter: 'blur(12px)', duration: .7, stagger: .06, ease: 'power3.out' }, t); },
      itemsIn(els, t) { tl.from(els, { y: 60, scale: .92, opacity: 0, filter: 'blur(8px)', duration: .7, stagger: .14, ease: 'power3.out' }, t); els.forEach((e, i) => cue('pops', t + i * .14)); },
      popIn(el, t) { tl.from(el, { scale: .5, opacity: 0, filter: 'blur(10px)', duration: .8, ease: 'expo.out' }, t); cue('pops', t); },
      sceneExtra() { return `<i class="blob" style="width:900px;height:900px;left:-300px;top:-200px;background:var(--b1)"></i><i class="blob" style="width:800px;height:800px;right:-300px;bottom:-150px;background:var(--b2)"></i><i class="blob" style="width:500px;height:500px;left:300px;top:800px;background:#fff;opacity:.18"></i>`; },
      onScene(el, t, dur) { el.querySelectorAll('.blob').forEach((b, k) => tl.fromTo(b, { x: 0, y: 0 }, { x: [160, -140, 90][k], y: [120, -160, -80][k], duration: dur + .8, ease: 'sine.inOut', immediateRender: true }, t - .4)); },
      transition(t, prev, next) {
        tl.fromTo(next, { opacity: 0 }, { opacity: 1, duration: .5, ease: 'power1.inOut', immediateRender: false }, t - .2);
        tl.from(next.querySelector('.inner'), { scale: 1.08, filter: 'blur(20px)', duration: .6, ease: 'power3.out' }, t - .2);
        tl.to(prev.querySelector('.inner'), { scale: .94, opacity: 0, filter: 'blur(16px)', duration: .4, ease: 'power2.in' }, t - .3);
        cue('whoosh', t - .3);
      },
    },

    editorial: {
      label: 'Editorial (magazine layout, serif headlines, thin rules, page-turn slides)',
      fonts: { ar: ['Markazi Text', 'IBM Plex Sans Arabic'], en: ['Playfair Display', 'Poppins'] }, headW: 700, speed: 1.1, mood: 'chill', bpm: 96, iconMode: 'mono',
      surface(i) {
        const paper = B.paper || '#F4EFE6', ink = '#141414';
        return i % 3 === 2
          ? { bg: ink, ink: paper, accent: B.secondary && B.primary === '#111111' ? B.secondary : B.primary === ink ? '#E63B2E' : B.primary, sub: '#b5ad9f', card: 'transparent', cardInk: paper, cardSub: '#b5ad9f', pill: 'transparent', pillInk: paper, stampAcc: B.primary, btn: paper, btnInk: ink, price: paper, priceInk: ink }
          : { bg: paper, ink, accent: B.primary === '#111111' ? (B.secondary || '#E63B2E') : B.primary, sub: '#6b645a', card: 'transparent', cardInk: ink, cardSub: '#6b645a', pill: 'transparent', pillInk: ink, stampAcc: B.primary, btn: ink, btnInk: paper, price: ink, priceInk: paper };
      },
      textIn(el, t) { tl.from(el.querySelectorAll('.w'), { yPercent: 105, duration: .9, stagger: .07, ease: 'power4.out' }, t); },
      itemsIn(els, t) { tl.from(els, { x: RTL ? -60 : 60, opacity: 0, duration: .7, stagger: .15, ease: 'power3.out' }, t); els.forEach((e, i) => cue('pops', t + i * .15)); },
      popIn(el, t) { tl.from(el, { scale: .9, opacity: 0, duration: .8, ease: 'power3.out' }, t); },
      sceneExtra(s, i) { return `<div class="ed-bar ed-top"><span>${esc(B.name)}</span><i></i><span class="ltr">№ ${digits(String(i + 1).padStart(2, '0'))}</span></div><div class="ed-bar ed-bot"><i></i></div>`; },
      onScene(el, t) { tl.from(el.querySelectorAll('.ed-bar i'), { scaleX: 0, duration: .9, ease: 'power3.inOut' }, t); tl.from(el.querySelectorAll('.ed-bar span'), { opacity: 0, y: 10, duration: .5 }, t + .2); },
      transition(t, prev, next) {
        tl.set(next, { opacity: 1 }, t - .35);
        tl.fromTo(next, { xPercent: RTL ? -100 : 100 }, { xPercent: 0, duration: .7, ease: 'power4.inOut', immediateRender: true }, t - .35);
        tl.to(prev.querySelector('.inner'), { xPercent: RTL ? 30 : -30, opacity: 0, duration: .6, ease: 'power3.inOut' }, t - .35);
        cue('whoosh', t - .35);
      },
    },

    blocks: {
      label: 'Blocks (bold colour blocks, striped wipes, slanted slams — streetwear energy)',
      fonts: { ar: ['Noto Kufi Arabic', 'Almarai'], en: ['Poppins', 'Poppins'] }, headW: 900, speed: .9, mood: 'energetic', bpm: 126, iconMode: 'color',
      surface(i) {
        const bgs = [B.primary, B.dark || '#111', B.secondary, '#FFFFFF'], bg = bgs[i % 4], ink = inkOn(bg);
        const accent = bg === B.primary ? (inkOn(B.secondary) === ink ? (ink === '#fff' ? '#111' : '#fff') : B.secondary) : bg === B.secondary ? B.primary : B.primary;
        return { bg, ink, accent: lum(accent) === lum(bg) ? ink : accent, sub: ink === '#fff' ? 'rgba(255,255,255,.85)' : 'rgba(0,0,0,.7)', card: bg === '#FFFFFF' ? '#111' : '#fff', cardInk: bg === '#FFFFFF' ? '#fff' : '#111', cardSub: '#888', pill: bg === B.dark ? B.primary : (B.dark || '#111'), pillInk: '#fff', stampAcc: B.secondary, btn: bg === B.primary ? (B.dark || '#111') : B.primary, btnInk: '#fff', price: B.primary, priceInk: inkOn(B.primary), blk: bg === B.primary ? B.secondary : B.primary };
      },
      textIn(el, t) { tl.from(el.querySelectorAll('.w'), { x: RTL ? -260 : 260, skewX: -14, opacity: 0, duration: .45, stagger: .06, ease: 'power4.out' }, t); },
      itemsIn(els, t) { tl.from(els, { scaleX: 0, transformOrigin: RTL ? 'right center' : 'left center', duration: .45, stagger: .1, ease: 'power4.out' }, t); els.forEach((e, i) => cue('pops', t + i * .1)); },
      popIn(el, t) { tl.from(el, { scale: 0, rotation: 90, duration: .5, ease: 'power4.out' }, t); cue('pops', t); },
      setup() {
        stage.insertAdjacentHTML('beforeend', '<div class="ovl" id="stripes">' + [0, 1, 2, 3, 4].map(k => `<i style="position:absolute;left:-10%;right:-10%;top:${k * 20}%;height:20.5%"></i>`).join('') + '</div>');
        this.st = [...document.querySelectorAll('#stripes i')]; gsap.set(this.st, { xPercent: RTL ? -120 : 120 });
      },
      sceneExtra() { return `<i class="blk" style="width:420px;height:420px;border-radius:50%;${RTL ? 'left' : 'right'}:-230px;top:-230px"></i><i class="blk" style="width:240px;height:820px;${RTL ? 'right' : 'left'}:-150px;bottom:-260px;transform:rotate(18deg)"></i>`; },
      onScene(el, t) { tl.from(el.querySelectorAll('.blk'), { x: (k) => (k ? 1 : -1) * 600, duration: .6, ease: 'power4.out', stagger: .08 }, t + .05); },
      transition(t, prev, next, sf) {
        const cols = [B.primary, B.secondary, B.dark || '#111', B.primary, sf.bg];
        this.st.forEach((e, k) => tl.set(e, { backgroundColor: cols[k] }, t - .45));
        tl.fromTo(this.st, { xPercent: RTL ? -120 : 120 }, { xPercent: 0, duration: .28, stagger: .04, ease: 'power3.in', immediateRender: false }, t - .45);
        tl.set(next, { opacity: 1 }, t);
        tl.to(this.st, { xPercent: RTL ? 120 : -120, duration: .32, stagger: .04, ease: 'power3.out' }, t + .02);
        cue('whoosh', t - .45);
      },
    },

    heritage: {
      label: 'Heritage (Arabic calligraphy, geometric star patterns, gold ornaments — Ramadan/traditional)',
      fonts: { ar: ['Aref Ruqaa', 'El Messiri'], en: ['Playfair Display', 'Poppins'] }, headW: 700, speed: 1.15, mood: 'luxury', bpm: 90, iconMode: 'mono',
      surface(i) {
        const gold = B.gold || '#C9A45C', deep = B.primary, sand = B.light, cream = '#F7EBD3';
        return i % 2
          ? { bg: sand, ink: B.dark, accent: deep, sub: 'rgba(30,30,30,.7)', card: 'rgba(255,255,255,.55)', cardInk: B.dark, cardSub: '#6b5f4b', pill: deep, pillInk: cream, stampAcc: gold, btn: deep, btnInk: cream, price: deep, priceInk: cream, gold, pat: deep }
          : { bg: deep, ink: cream, accent: gold, sub: 'rgba(247,235,211,.82)', card: 'rgba(255,255,255,.06)', cardInk: cream, cardSub: 'rgba(247,235,211,.75)', pill: 'transparent', pillInk: cream, stampAcc: gold, btn: gold, btnInk: deep, price: gold, priceInk: deep, gold, pat: gold };
      },
      textIn(el, t) { tl.from(el, { y: 30, opacity: 0, filter: 'blur(6px)', duration: .9, ease: 'power2.out' }, t); },
      itemsIn(els, t) { tl.from(els, { y: 40, opacity: 0, duration: .7, stagger: .2, ease: 'power2.out' }, t); },
      popIn(el, t) { tl.from(el, { scale: .8, rotation: -10, opacity: 0, duration: .9, ease: 'power3.out' }, t); },
      sceneExtra() {
        const tile = encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" width="160" height="160" viewBox="0 0 160 160"><g fill="none" stroke="black" stroke-width="2"><rect x="45" y="45" width="70" height="70"/><rect x="45" y="45" width="70" height="70" transform="rotate(45 80 80)"/><circle cx="80" cy="80" r="16"/><path d="M0 0L30 30M160 0L130 30M0 160L30 130M160 160L130 130"/></g></svg>`);
        const corner = (pos, rot) => `<svg class="orn" style="position:absolute;${pos};width:200px;height:200px;transform:rotate(${rot}deg)" viewBox="0 0 100 100"><path d="M5 95 V40 Q5 5 40 5 H95" fill="none" stroke="var(--gold)" stroke-width="3"/><path d="M15 95 V45 Q15 15 45 15 H95" fill="none" stroke="var(--gold)" stroke-width="1.5"/><circle cx="20" cy="20" r="5" fill="var(--gold)"/></svg>`;
        return `<div class="pat" style="-webkit-mask-image:url('data:image/svg+xml;utf8,${tile}');mask-image:url('data:image/svg+xml;utf8,${tile}');background:var(--pat)"></div>` + corner('top:40px;left:40px', 0) + corner('top:40px;right:40px', 90) + corner('bottom:40px;right:40px', 180) + corner('bottom:40px;left:40px', 270);
      },
      onScene(el, t, dur) { tl.fromTo(el.querySelector('.pat'), { rotation: 0, scale: 1.15 }, { rotation: 6, scale: 1.05, duration: dur + .8, ease: 'none', immediateRender: true }, t - .4); tl.from(el.querySelectorAll('.orn'), { opacity: 0, scale: .6, duration: .8, stagger: .06, ease: 'power2.out' }, t + .1); },
      star(r) { const p = []; for (let k = 0; k < 16; k++) { const a = Math.PI * 2 * k / 16 - Math.PI / 2, rad = k % 2 ? r * .72 : r; p.push(`${(50 + Math.cos(a) * rad * 9 / 16).toFixed(2)}% ${(50 + Math.sin(a) * rad).toFixed(2)}%`); } return `polygon(${p.join(',')})`; },
      transition(t, prev, next) {
        tl.set(next, { opacity: 1 }, t - .4);
        tl.fromTo(next, { clipPath: this.star(0) }, { clipPath: this.star(200), duration: .85, ease: 'power2.inOut', immediateRender: true }, t - .4);
        cue('whoosh', t - .4);
      },
    },
  };
  const S = STYLES[STYLE_NAME] || STYLES.swoosh;
  const [fHead, fBody] = [(AD.fonts || {}).head || S.fonts[RTL ? 'ar' : 'en'][0], (AD.fonts || {}).body || S.fonts[RTL ? 'ar' : 'en'][1]];
  document.head.insertAdjacentHTML('beforeend', `<style>${fontCSS(fHead)}\n${fBody !== fHead ? fontCSS(fBody) : ''}</style>`);
  stage.style.setProperty('--fHead', `'${fHead}'`); stage.style.setProperty('--fBody', `'${fBody}'`); stage.style.setProperty('--headW', (AD.fonts || {}).weight || S.headW);

  // ================= SCENES =================
  // build(s) -> inner HTML ; anim(el, t, k, s) adds tweens. `k` = style speed factor for internal offsets.
  const ringSVG = (id, size, r, path) => `<svg width="${size}" height="${size}" viewBox="0 0 ${size} ${size}"><path class="${id}" d="${path || `M${size / 2} ${size / 2 - r} A${r} ${r} 0 1 0 ${size / 2 + r} ${size / 2}`}" fill="none" stroke="${S.iconMode === 'mono' ? 'var(--accent)' : 'currentColor'}" stroke-width="12" stroke-linecap="round"/></svg>`;
  const draw = (path, t, d, ease = 'power2.inOut') => { const L = path.getTotalLength(); gsap.set(path, { strokeDasharray: L, strokeDashoffset: L }); tl.to(path, { strokeDashoffset: 0, duration: d, ease }, t); return L; };
  const fit = (txt, max) => { txt = txt || ''; const w = /[A-Za-z]/.test(txt) ? .72 : .6; return Math.round(Math.min(max, 520 / (Math.max(1, txt.length) * w))); };
  const FLOATS = [[470, 'right', 140], [560, 'left', 140], [1290, 'right', 200], [1230, 'left', 190]];


  const person = (mood, size) => {
    const SK = '#F6CFAE', G = '#007A3D', D = '#00632F', R = '#CE1126', happy = mood === 'happy';
    const face = happy
      ? `<path d="M116 98 Q127 84 138 98 M162 98 Q173 84 184 98" fill="none" stroke="${D}" stroke-width="6" stroke-linecap="round"/><path d="M122 120 Q150 150 178 120" fill="#fff" stroke="${D}" stroke-width="6" stroke-linejoin="round"/><circle cx="108" cy="116" r="10" fill="${R}" opacity=".3"/><circle cx="192" cy="116" r="10" fill="${R}" opacity=".3"/>`
      : `<circle cx="127" cy="102" r="6" fill="${D}"/><circle cx="173" cy="102" r="6" fill="${D}"/><path d="M112 92 L142 98 M188 92 L158 98" stroke="${D}" stroke-width="6" stroke-linecap="round"/><path d="M114 112 Q127 120 140 112 M160 112 Q173 120 186 112" fill="none" stroke="${D}" stroke-width="3" opacity=".5"/><path d="M132 134 Q150 122 168 134" fill="none" stroke="${D}" stroke-width="6" stroke-linecap="round"/>`;
    return `<svg class="pp" width="${size}" height="${size * 1.5}" viewBox="0 0 300 450"><rect x="95" y="290" width="44" height="130" fill="${D}"/><rect x="161" y="290" width="44" height="130" fill="${D}"/><rect x="82" y="410" width="64" height="28" rx="14" fill="${R}"/><rect x="154" y="410" width="64" height="28" rx="14" fill="${R}"/><rect class="arm" x="34" y="165" width="42" height="132" rx="21" fill="${G}"/><rect class="arm" x="224" y="165" width="42" height="132" rx="21" fill="${G}"/><circle cx="55" cy="300" r="21" fill="${SK}"/><circle cx="245" cy="300" r="21" fill="${SK}"/><path d="M68 195 Q68 150 112 150 H188 Q232 150 232 195 V300 H68 Z" fill="${G}"/><rect x="135" y="130" width="30" height="34" fill="${SK}"/><circle cx="150" cy="95" r="62" fill="${SK}"/><circle cx="90" cy="100" r="11" fill="${SK}"/><circle cx="210" cy="100" r="11" fill="${SK}"/><path d="M86 92 Q88 30 150 30 Q212 30 214 92 Q192 62 150 62 Q108 62 86 92Z" fill="${D}"/>${face}</svg>`;
  };

  const SCENES = {
    logo: { dur: 1.5,
      build: s => `<div class="logoWrap">${ringSVG('ring', 440, 200, 'M220 20 A200 200 0 1 1 219.9 20')}<div class="mk">${logoMark(230)}</div></div>${T(s.title || B.name, 'head', 'font-size:110px;margin-top:20px')}`,
      anim(el, t, k) { draw(el.querySelector('.ring'), t + .05, .6 * k); S.popIn(el.querySelector('.mk'), t + .35 * k); S.textIn(el.querySelector('.txt'), t + .65 * k); } },

    hook: { dur: 2,
      build: s => (s.icons || []).slice(0, 4).map((n, i) => icon(n, FLOATS[i][2], 'float', `top:${FLOATS[i][0]}px;${FLOATS[i][1]}:${150 + (i % 2) * 20}px`)).join('') + T(s.small, 'sub', 'font-size:70px;margin-bottom:30px') + T(s.big, 'head', `font-size:${s.bigSize || 220}px`),
      anim(el, t, k) { const tx = el.querySelectorAll('.txt'); if (tx[1]) { S.textIn(tx[0], t + .1 * k); S.textIn(tx[1], t + .4 * k); } else S.textIn(tx[0], t + .2 * k);
        const fl = el.querySelectorAll('.float'); if (fl.length) { tl.from(fl, { scale: 0, rotation: -30, duration: .5, stagger: .08, ease: 'back.out(2)' }, t + .3 * k); tl.to(fl, { y: '-=40', duration: 1.4 * k, stagger: .1, ease: 'sine.inOut' }, t + .7 * k); }
        tl.to(tx[tx.length - 1], { scale: 1.08, duration: .15, yoyo: true, repeat: 1 }, t + 1.25 * k); } },

    hero: { dur: 2.7,
      build(s) {
        const ic = ICONS[s.icon] || ICONS.star; let art;
        if (s.image) art = `<div class="art imgcard"><img src="${s.image}"></div>`;
        else if (s.build !== false && ic.layers && S.iconMode !== 'mono') art = `<svg class="art" width="720" height="720" viewBox="${ic.vb}"><ellipse class="shadow" cx="100" cy="182" rx="80" ry="9" fill="rgba(0,0,0,.22)"/>${ic.layers.map(l => `<g class="layer">${l}</g>`).join('')}</svg>`;
        else art = `<div class="art">${icon(s.icon, 620)}</div>`;
        let sp = ''; for (let i = 0; i < 6; i++) sp += icon('sparkle', rr(50, 90), 'float spk', `left:${[120, 820, 160, 860, 470, 520][i]}px;top:${[620, 700, 1240, 1180, 560, 1420][i]}px`);
        if (s.image && s.badge) art = art.replace('</div>', `<div class="imgbadge head">${esc(s.badge)}</div></div>`);
        return T(s.title, 'head', 'font-size:110px;position:absolute;top:260px;left:90px;right:90px') + (s.image ? '' : sp) + art + T(s.sub, 'sub', 'font-size:56px;position:absolute;bottom:300px;left:90px;right:90px');
      },
      anim(el, t, k, s) {
        const layers = el.querySelectorAll('.layer'); let after = .2 * k;
        if (layers.length) { tl.from(layers, { y: -1100, duration: .42, stagger: .22, ease: 'bounce.out' }, t + .05); tl.from(el.querySelector('.shadow'), { scale: .2, transformOrigin: '100px 182px', opacity: 0, duration: .6 }, t + .05); layers.forEach((l, i) => cue('pops', t + .3 + i * .22)); after = .25 + layers.length * .22; }
        else if (s.image) { S.popIn(el.querySelector('.art'), t + .05 * k); tl.fromTo(el.querySelector('.art img'), { scale: 1.18 }, { scale: 1, duration: 2.4 * k, ease: 'power2.out', immediateRender: true }, t); }
        else { S.popIn(el.querySelector('.art'), t + .1 * k); tl.to(el.querySelector('.art'), { rotation: 4, scale: 1.05, duration: 1.6 * k, ease: 'sine.inOut' }, t + .7 * k); }
        if (el.querySelector('.imgbadge')) { tl.from(el.querySelector('.imgbadge'), { scale: 0, rotation: -25, duration: .45, ease: 'back.out(3)' }, t + .55 * k); cue('hits', t + .55 * k); }
        if (el.querySelectorAll('.spk').length) tl.from(el.querySelectorAll('.spk'), { scale: 0, rotation: -90, duration: .5, stagger: .07, ease: 'back.out(3)' }, t + after);
        const tx = el.querySelectorAll('.txt'); tx.forEach((x, i) => S.textIn(x, t + after + i * .3 * k));
        if (layers.length) tl.to(el.querySelector('.art'), { scale: 1.06, duration: 1, ease: 'sine.inOut' }, t + after + .2);
      } },

    pills: { dur: 2.1,
      build: s => T(s.title, 'head', 'font-size:105px;margin-bottom:60px') + (s.items || []).map(x => `<div class="pill"><span class="dot">${CHECK('currentColor')}</span>${esc(x)}</div>`).join(''),
      anim(el, t, k) { S.textIn(el.querySelector('.txt'), t + .05); S.itemsIn([...el.querySelectorAll('.pill')], t + .45 * k); } },

    cards: { dur: 2.4,
      build: s => T(s.title, 'head', 'font-size:115px;margin-bottom:46px') + (s.items || []).map(x => `<div class="card"><div><div class="nm">${esc(x.name)}</div>${x.desc ? `<div class="ds">${esc(x.desc)}</div>` : ''}</div>${x.price != null ? `<div class="price">${x.old != null ? `<s>${digits(x.old)}</s>` : ''}${digits(x.price)} <small>${esc(s.currency || '')}</small></div>` : ''}</div>`).join(''),
      anim(el, t, k) { S.textIn(el.querySelector('.txt'), t + .05); S.itemsIn([...el.querySelectorAll('.card')], t + .35 * k); const pr = el.querySelectorAll('.price'); if (pr.length) tl.from(pr, { scale: 0, duration: .35, stagger: .2, ease: 'back.out(3)' }, t + .75 * k); } },

    stamp: { dur: 2,
      build: s => { const l = s.lines || []; return T(s.title, 'head', 'font-size:115px;margin-bottom:60px') + `<div class="stamp"><div class="head" style="font-size:58px;font-weight:800">${esc(l[0] || '')}</div><div class="head" style="font-size:${fit(l[1], 150)}px;line-height:1.15">${esc(l[1] || '')}</div><div class="head l2" style="font-size:${fit(l[2], 105)}px;line-height:1.2">${esc(l[2] || '')}</div></div>`; },
      anim(el, t, k) { S.textIn(el.querySelector('.txt'), t + .05); const st = el.querySelector('.stamp');
        tl.from(st, { scale: 3, rotation: -25, opacity: 0, duration: .45, ease: 'power4.in' }, t + .4 * k); cue('hits', t + .4 * k + .45);
        tl.to(st, { scale: 1.05, duration: .12, yoyo: true, repeat: 1 }, t + .4 * k + .45); tl.to(st, { rotation: 6, duration: .8, ease: 'sine.inOut' }, t + .4 * k + .7); } },

    counter: { dur: 2.1,
      build: s => T(s.title, 'head', 'font-size:105px;margin-bottom:30px') + `<div class="counter ltr">${esc(s.prefix || '')}<span class="num">${digits(s.from || 0)}</span>${esc(s.suffix || '')}</div><div class="bar"><i></i></div>` + T(s.label, 'sub', 'font-size:60px;margin-top:40px'),
      anim(el, t, k, s) { const tx = el.querySelectorAll('.txt'); S.textIn(tx[0], t + .05); S.popIn(el.querySelector('.counter'), t + .3 * k);
        const o = { v: s.from || 0 }, num = el.querySelector('.num');
        tl.to(o, { v: s.to, duration: 1.1 * k, ease: 'power2.out', onUpdate: () => { num.textContent = digits(Math.round(o.v).toLocaleString('en-US')); } }, t + .35 * k);
        tl.to(el.querySelector('.bar i'), { scaleX: 1, duration: 1.1 * k, ease: 'power2.out' }, t + .35 * k);
        if (tx[1]) S.textIn(tx[1], t + 1.1 * k); } },

    path: { dur: 2.4,
      build: s => T(s.title, 'head', 'font-size:110px;position:absolute;top:300px;left:90px;right:90px') +
        `<svg width="1080" height="700" viewBox="0 0 1080 700" style="position:absolute;top:880px;left:0"><path class="road" d="${RTL ? 'M960 600 H760 V460 H560 V320 H360 V180 H140' : 'M120 600 H320 V460 H520 V320 H720 V180 H940'}" fill="none" stroke="var(--accent)" stroke-width="16" stroke-linecap="round" stroke-linejoin="round"/><g class="pinG" transform="translate(${RTL ? 140 : 940},180)"><circle r="26" fill="var(--accent)"/></g><g class="mover"><circle cy="-48" r="88" fill="var(--card)" style="filter:drop-shadow(0 10px 20px rgba(0,0,0,.25))"/><g transform="translate(-65,-100)${RTL ? '' : ' scale(-1,1) translate(-130,0)'}">${(ICONS[s.icon || 'scooter'] || ICONS.scooter).body || ''}</g></g></svg>` +
        `<div class="notif" style="position:absolute;top:1560px"><div class="ck">${CHECK('var(--priceInk,var(--btnInk))')}</div><div>${esc(s.notif || '')}<small>${esc(s.notifSub || '')}</small></div></div>`,
      anim(el, t, k) { S.textIn(el.querySelector('.txt'), t + .05); const road = el.querySelector('.road'), mv = el.querySelector('.mover');
        const L = draw(road, t + .4 * k, 1.2 * k, 'none'); const p0 = road.getPointAtLength(0); mv.setAttribute('transform', `translate(${p0.x},${p0.y})`);
        const o = { p: 0 }; tl.to(o, { p: 1, duration: 1.2 * k, ease: 'none', onUpdate() { const pt = road.getPointAtLength(o.p * L); mv.setAttribute('transform', `translate(${pt.x},${pt.y})`); } }, t + .4 * k);
        tl.from(el.querySelector('.pinG circle'), { scale: 0, duration: .4, ease: 'back.out(3)' }, t + 1.55 * k); cue('pops', t + 1.55 * k);
        tl.from(el.querySelector('.notif'), { y: 120, opacity: 0, duration: .45, ease: 'back.out(2)' }, t + 1.55 * k); } },



    map: { dur: 1.5,
      build(s) {
        const R = '#CE1126', G = '#007A3D', hl = s.highlight || 'both';
        const river = 'C 640 220 420 330 520 480 S 640 700 520 860 S 470 1000 500 1080';
        const left = `M 0 0 L 560 0 L 560 40 ${river} L 0 1080 Z`, right = `M 1000 0 L 560 0 L 560 40 ${river} L 1000 1080 Z`;
        const city = 'M 500 30 C 760 10 960 120 960 330 C 990 560 960 800 860 960 C 740 1090 520 1080 380 1050 C 160 1020 40 880 50 640 C 20 420 60 200 200 100 C 300 40 400 40 500 30 Z';
        const op = side => (hl === 'both' || hl === side) ? 1 : .22;
        const dist = [
          ['الكاظمية', 250, 230, 'k'], ['المنصور', 250, 520, 'k'], ['اليرموك', 270, 740, 'k'], ['الدورة', 330, 930, 'k'],
          ['الأعظمية', 750, 230, 'r'], ['زيونة', 770, 470, 'r'], ['بغداد الجديدة', 780, 690, 'r'], ['الكرادة', 720, 900, 'r'],
        ];
        const show = d => (hl === 'both' || (hl === 'rusafa' && d[3] === 'r') || (hl === 'karkh' && d[3] === 'k'));
        const hub = [520, 480];
        const arrows = s.arrows ? dist.filter(show).map(d => { const mx = (hub[0] + d[1]) / 2, my = (hub[1] + d[2]) / 2 - 60; return `<path class="arr" d="M ${hub[0]} ${hub[1]} Q ${mx} ${my} ${d[1]} ${d[2]}" fill="none" stroke="#fff" stroke-width="9" stroke-linecap="round" stroke-dasharray="1 0"/><circle class="arh" cx="${d[1]}" cy="${d[2]}" r="20" fill="#fff"/>`; }).join('') : '';
        const dots = dist.filter(show).map(d => `<g class="dst"><circle cx="${d[1]}" cy="${d[2]}" r="13" fill="#fff" stroke="${d[3] === 'r' ? R : G}" stroke-width="6"/><text x="${d[1]}" y="${d[2] - 28}" text-anchor="middle" style="font-family:var(--fHead);font-weight:800;font-size:40px;fill:#fff;paint-order:stroke;stroke:rgba(0,70,35,.85);stroke-width:8px;stroke-linejoin:round">${d[0]}</text></g>`).join('');
        const big = (txt, x, side) => `<text class="sidelbl" x="${x}" y="1010" text-anchor="middle" style="font-family:var(--fHead);font-weight:900;font-size:74px;fill:#fff;opacity:${op(side) === 1 ? 1 : 0};paint-order:stroke;stroke:rgba(0,70,35,.6);stroke-width:10px;stroke-linejoin:round">${txt}</text>`;
        return T(s.title, 'head', 'font-size:112px;position:absolute;top:210px;left:70px;right:70px') +
          `<svg class="mapsvg" width="1000" height="1100" viewBox="0 0 1000 1100" style="position:absolute;top:440px;left:40px;overflow:visible">
            <defs><clipPath id="cityclip"><path d="${city}"/></clipPath></defs>
            <g class="land" style="transform-origin:500px 550px"><g clip-path="url(#cityclip)">
              <path class="lk" d="${left}" fill="${G}" opacity="${op('karkh')}"/><path class="lr" d="${right}" fill="${R}" opacity="${op('rusafa')}"/>
              <path class="tig" d="M 560 40 ${river}" fill="none" stroke="#fff" stroke-width="34" stroke-linecap="round"/>
            </g><path d="${city}" fill="none" stroke="#fff" stroke-width="10"/></g>
            ${big('الكرخ', 240, 'karkh')}${big('الرصافة', 760, 'rusafa')}
            ${arrows}${dots}
            ${s.bike ? `<g class="bk"><g transform="translate(-100,-118) scale(.8)">${(ICONS.motorbike || {}).body || ''}</g></g>` : ''}
            ${s.arrows ? `<g class="hubg"><circle cx="${hub[0]}" cy="${hub[1]}" r="34" fill="#fff"/><circle cx="${hub[0]}" cy="${hub[1]}" r="16" fill="${R}"/></g>` : ''}
          </svg>`;
      },
      anim(el, t, k, s) {
        S.textIn(el.querySelector('.txt'), t + .05);
        tl.from(el.querySelector('.land'), { scale: .6, opacity: 0, duration: .35, ease: 'back.out(1.6)' }, t + .05);
        draw(el.querySelector('.tig'), t + .1, .5, 'power2.out');
        tl.from(el.querySelectorAll('.dst'), { scale: 0, transformOrigin: 'center', duration: .25, stagger: .05, ease: 'back.out(3)' }, t + .3);
        const lb = el.querySelectorAll('.sidelbl'); if (lb.length) tl.from(lb, { y: 40, opacity: 0, duration: .3, stagger: .06 }, t + .25);
        const hg = el.querySelector('.hubg'); if (hg) S.popIn(hg, t + .25);
        const ar = [...el.querySelectorAll('.arr')], ah = el.querySelectorAll('.arh');
        ar.forEach((p, i) => { draw(p, t + .35 + i * .06, .4, 'power2.out'); });
        if (ah.length) tl.from(ah, { scale: 0, transformOrigin: 'center', duration: .2, stagger: .06, ease: 'back.out(3)' }, t + .7);
        const sel = s.highlight === 'karkh' ? '.lk' : s.highlight === 'rusafa' ? '.lr' : null;
        if (sel) tl.to(el.querySelector(sel), { opacity: .75, duration: .18, yoyo: true, repeat: 3 }, t + .4);
        const bk = el.querySelector('.bk');
        if (bk && ar.length) { const pth = ar[ar.length - 1], L = pth.getTotalLength(), o = { p: 0 };
          const p0 = pth.getPointAtLength(0); bk.setAttribute('transform', `translate(${p0.x},${p0.y})`); tl.set(bk, { opacity: 0 }, t); tl.set(bk, { opacity: 1 }, t + .45);
          tl.to(o, { p: 1, duration: .95, ease: 'power1.in', onUpdate() { const pt = pth.getPointAtLength(o.p * L); bk.setAttribute('transform', `translate(${pt.x},${pt.y})`); } }, t + .45); cue('whoosh', t + .4); }
        cue('pops', t + .3);
      } },


    phone: { dur: 1.5,
      build(s) {
        const R = '#CE1126', G = '#007A3D', DG = '#00632F', GR = '#EEF5F0', scr = s.screen || 'home';
        const ic = (n, sz, col) => maskIcon(n, sz, '', `color:${col}`);
        const tile = (n, bg, col) => `<div class="pt" style="width:150px;height:150px;border-radius:30px;background:${bg};display:flex;align-items:center;justify-content:center;flex:none">${ic(n, 96, col)}</div>`;
        const card = (n, name, tag, bg, col, extra) => `<div class="pc" style="display:flex;align-items:center;gap:22px;background:${GR};border-radius:34px;padding:18px;margin-bottom:22px;${extra || ''}">${tile(n, bg, col)}<div style="flex:1"><div style="font-weight:900;font-size:40px;color:${DG}">${name}</div><div style="font-weight:700;font-size:28px;color:${R};margin-top:4px">${tag}</div></div><div class="plus" style="width:66px;height:66px;border-radius:50%;background:${G};color:#fff;font-weight:900;font-size:48px;display:flex;align-items:center;justify-content:center;flex:none;line-height:1">+</div></div>`;
        let body = '';
        if (scr === 'home' || scr === 'pick') {
          body = `<div class="ph-top" style="display:flex;align-items:center;justify-content:space-between;margin-bottom:26px"><div style="font-weight:900;font-size:50px;color:${R}">طلباتي</div><div style="display:flex;align-items:center;gap:8px;background:${GR};color:${DG};font-weight:800;font-size:28px;border-radius:30px;padding:10px 20px">${ic('pin', 34, R)}بغداد</div></div>
            <div class="ph-search" style="background:${GR};border-radius:30px;padding:22px 28px;font-weight:700;font-size:32px;color:#6b7f72;margin-bottom:24px">شنو تاكل اليوم؟</div>
            <div class="ph-chips" style="display:flex;gap:12px;margin-bottom:26px">${['برغر', 'بيتزا', 'مشويات'].map((c, i) => `<div class="chip" style="font-weight:800;font-size:28px;padding:12px 24px;border-radius:30px;background:${i === 0 ? R : GR};color:${i === 0 ? '#fff' : DG}">${c}</div>`).join('')}</div>
            <div style="font-weight:900;font-size:36px;color:${DG};margin-bottom:18px">مقترحة لك</div>
            ${card('burger', 'برغر', 'مقترح لك', R, '#fff')}${card('pizza', 'بيتزا', 'مقترح لك', G, '#fff', scr === 'pick' ? 'outline:6px solid ' + R : '')}${card('fries', 'بطاطا', 'مقترح لك', '#fff', R, 'border:3px solid #dfe9e2')}`;
        } else {
          body = `<div style="font-weight:900;font-size:46px;color:${DG};margin-bottom:22px">طلبك</div>
            <div class="pc" style="display:flex;align-items:center;justify-content:center;background:${GR};border-radius:40px;padding:34px;margin-bottom:26px">${ic('pizza', 230, R)}</div>
            <div class="pc" style="display:flex;justify-content:space-between;align-items:center;margin-bottom:34px"><div style="font-weight:900;font-size:44px;color:${DG}">بيتزا</div><div style="display:flex;align-items:center;gap:20px;font-weight:900;font-size:44px;color:${DG}"><span style="width:60px;height:60px;border-radius:50%;background:${GR};display:flex;align-items:center;justify-content:center">−</span>${digits(1)}<span style="width:60px;height:60px;border-radius:50%;background:${G};color:#fff;display:flex;align-items:center;justify-content:center">+</span></div></div>
            <div class="pc" style="display:flex;align-items:center;gap:14px;background:${GR};border-radius:30px;padding:20px 26px;margin-bottom:40px;font-weight:800;font-size:32px;color:${DG}">${ic('pin', 40, R)}التوصيل إلى بيتك</div>
            <div style="position:relative"><div class="obtn" style="background:${R};color:#fff;border-radius:40px;text-align:center;font-weight:900;font-size:50px;padding:34px 0;position:relative;overflow:hidden"><span class="o1">اطلب الآن</span><span class="o2" style="position:absolute;inset:0;display:flex;align-items:center;justify-content:center;gap:16px;background:${G};opacity:0">${CHECK('#fff')}تم الطلب</span></div>
              <div class="tap" style="position:absolute;left:50%;top:50%;width:150px;height:150px;margin:-75px 0 0 -75px;border-radius:50%;border:10px solid ${G};opacity:0"></div><div class="dot" style="position:absolute;left:50%;top:50%;width:54px;height:54px;margin:-27px 0 0 -27px;border-radius:50%;background:${G};opacity:0;border:6px solid #fff"></div></div>`;
        }
        return T(s.title, 'head', 'font-size:100px;position:absolute;top:190px;left:60px;right:60px') +
          `<div class="phone" style="position:absolute;top:430px;left:200px;width:680px;height:1130px;border-radius:90px;background:#fff;border:14px solid #fff;box-shadow:0 40px 80px rgba(0,50,25,.35);overflow:hidden"><div style="position:absolute;top:14px;left:50%;width:170px;height:34px;margin-left:-85px;border-radius:20px;background:${G}"></div><div class="pbody" style="padding:90px 34px 30px;direction:rtl;text-align:start">${body}</div></div>`;
      },
      anim(el, t, k, s) {
        S.textIn(el.querySelector('.txt'), t + .05);
        tl.from(el.querySelector('.phone'), { y: 700, rotation: 6, scale: .85, duration: .45, ease: 'back.out(1.4)' }, t + .05); cue('whoosh', t);
        const pc = el.querySelectorAll('.pc, .ph-top, .ph-search, .ph-chips'); if (pc.length) tl.from(pc, { y: 50, opacity: 0, duration: .3, stagger: .05, ease: 'power3.out' }, t + .3);
        if (s.screen === 'pick') {
          const cards = el.querySelectorAll('.pc'); const target = cards[1];
          tl.fromTo(target, { scale: 1 }, { scale: 1.06, duration: .18, yoyo: true, repeat: 1, ease: 'power2.inOut' }, t + .75); cue('pops', t + .8);
          tl.from(el.querySelectorAll('.plus')[1], { scale: 0, rotation: -90, duration: .3, ease: 'back.out(3)' }, t + .9);
        }
        if (s.screen === 'order') {
          const tap = el.querySelector('.tap'), dot = el.querySelector('.dot'), b = el.querySelector('.obtn');
          const ta = s.tapAt || .8;
          tl.fromTo(dot, { opacity: 0, scale: 1.6, y: 40 }, { opacity: 1, scale: 1, y: 0, duration: .25 }, t + ta - .25);
          tl.to(b, { scale: .94, duration: .08 }, t + ta); tl.to(b, { scale: 1, duration: .12 }, t + ta + .08);
          tl.fromTo(tap, { opacity: .9, scale: .3 }, { opacity: 0, scale: 1.8, duration: .4, ease: 'power2.out' }, t + ta); cue('hits', t + ta);
          tl.to(el.querySelector('.o2'), { opacity: 1, duration: .12 }, t + ta + .1);
          tl.to(dot, { opacity: 0, duration: .1 }, t + ta + .06);
        }
      } },

    ride: { dur: 1.5,
      build(s) {
        const R = '#CE1126', G = '#007A3D';
        const houses = [[70, 90, 150], [260, 120, 190], [880, 100, 170]].map(([x, w, h]) => `<div class="hs" style="position:absolute;left:${x}px;bottom:0;width:${w}px;height:${h}px;background:${G};opacity:.16;border-radius:14px 14px 0 0"></div>`).join('');
        let lines = ''; for (let i = 0; i < 5; i++) lines += `<div class="sl" style="position:absolute;top:${1050 + i * 54}px;left:${200 + (i % 2) * 140}px;width:${200 + i * 30}px;height:14px;border-radius:8px;background:${i % 2 ? R : G};opacity:.85"></div>`;
        return T(s.title, 'head', 'font-size:112px;position:absolute;top:240px;left:60px;right:60px') + `<div style="position:absolute;left:0;right:0;top:1160px;height:420px;overflow:hidden">${houses}</div>` + lines +
          `<div class="road" style="position:absolute;left:0;right:0;top:1500px;height:26px;background:${G}"></div>` +
          `<div class="rbike" style="position:absolute;left:230px;top:1040px;width:660px;height:422px">${svgIcon('motorbike', 660, '', '')}</div>` +
          `<div class="rpin" style="position:absolute;left:90px;top:900px">${maskIcon('pin', 150, '', 'color:' + R)}</div>`;
      },
      anim(el, t, k) {
        S.textIn(el.querySelector('.txt'), t + .05);
        tl.from(el.querySelector('.rbike'), { x: 1300, duration: .55, ease: 'power3.out' }, t + .05); cue('whoosh', t);
        tl.to(el.querySelector('.rbike'), { y: -14, duration: .12, yoyo: true, repeat: 7, ease: 'sine.inOut' }, t + .55);
        tl.to(el.querySelectorAll('.wh1, .wh2'), { rotation: 720, transformOrigin: '50% 50%', duration: 1.4, ease: 'none' }, t + .05);
        tl.fromTo(el.querySelectorAll('.sl'), { x: 400, opacity: 0 }, { x: -700, opacity: .85, duration: .6, stagger: .06, ease: 'none', repeat: 1 }, t + .1);
        tl.from(el.querySelector('.rpin'), { scale: 0, y: -80, duration: .4, ease: 'back.out(3)' }, t + .8); cue('pops', t + .8);
        tl.from(el.querySelectorAll('.hs'), { y: 200, duration: .4, stagger: .08 }, t + .1);
      } },


    night: { dur: 6,
      build(s) {
        const R = '#CE1126', D = '#00632F', M = '#CFFADC';
        const stars = [[80, 520], [250, 420], [430, 560], [640, 460], [900, 400], [990, 620], [170, 700], [780, 720]].map(([x, y], i) => `<circle class="star" cx="${x}" cy="${y}" r="${3 + (i % 3) * 2}" fill="#fff"/>`).join('');
        const bl = [[0, 330, 130], [120, 280, 110], [230, 360, 90], [770, 340, 100], [870, 300, 120], [980, 380, 100]].map(([x, h, w]) => { let win = ''; for (let j = 0; j < 6; j++) win += `<rect class="win" x="${x + 16 + (j % 2) * 40}" y="${1360 - h + 30 + Math.floor(j / 2) * 70}" width="20" height="28" fill="${j % 3 === 0 ? R : '#fff'}" opacity=".85"/>`; return `<rect x="${x}" y="${1360 - h}" width="${w}" height="${h}" fill="${D}"/>${win}`; }).join('');
        const mosque = `<g fill="${M}"><rect x="400" y="1180" width="280" height="180"/><path d="M420 1180 A60 60 0 0 1 540 1180Z M540 1180 A60 60 0 0 1 660 1180Z"/><rect x="380" y="1080" width="22" height="280"/><rect x="678" y="1080" width="22" height="280"/><path d="M376 1080 L391 1040 L406 1080Z M674 1080 L689 1040 L704 1080Z" /></g><g fill="${D}"><rect x="450" y="1250" width="40" height="110" rx="20"/><rect x="590" y="1250" width="40" height="110" rx="20"/></g>`;
        const palm = x => `<g><path d="M${x} 1360 Q${x + 12} 1220 ${x} 1100" stroke="${D}" stroke-width="22" fill="none" stroke-linecap="round"/><g stroke="${D}" stroke-width="14" fill="none" stroke-linecap="round"><path d="M${x} 1100 Q${x - 80} 1060 ${x - 130} 1110"/><path d="M${x} 1100 Q${x + 80} 1060 ${x + 130} 1110"/><path d="M${x} 1100 Q${x - 50} 1030 ${x - 100} 1030"/><path d="M${x} 1100 Q${x + 50} 1030 ${x + 100} 1030"/><path d="M${x} 1100 Q${x} 1040 ${x + 4} 1000"/></g></g>`;
        let waves = ''; for (let i = 0; i < 5; i++) waves += `<path class="wv" d="M${-100 + i * 40} ${1400 + i * 22} q60 -22 120 0 t120 0 t120 0 t120 0 t120 0 t120 0 t120 0 t120 0 t120 0 t120 0" stroke="#fff" stroke-width="5" fill="none" opacity=".5"/>`;
        return `<svg style="position:absolute;left:0;top:0" width="1080" height="1920" viewBox="0 0 1080 1920"><defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#003D20"/><stop offset="1" stop-color="#007A3D"/></linearGradient></defs><rect width="1080" height="1920" fill="url(#sky)"/>${stars}<g class="moon"><circle cx="840" cy="560" r="110" fill="#fff"/><circle cx="885" cy="530" r="100" fill="#00502A"/></g>${bl}${mosque}${palm(150)}${palm(930)}<rect y="1360" width="1080" height="120" fill="#00A04F" opacity=".55"/>${waves}<rect y="1480" width="1080" height="440" fill="${D}"/></svg>` +
          T(s.title, 'head', 'font-size:104px;position:absolute;top:210px;left:60px;right:60px;color:#fff') +
          `<div class="ali" style="position:absolute;left:380px;top:940px;width:320px">${person('tired', 320)}</div>`;
      },
      anim(el, t, k, s) {
        S.textIn(el.querySelector('.txt'), t + .5);
        tl.from(el.querySelectorAll('.star'), { opacity: 0, scale: 0, duration: .5, stagger: .06 }, t + .1);
        tl.from(el.querySelector('.moon'), { y: -120, opacity: 0, duration: 1, ease: 'power2.out' }, t);
        tl.from(el.querySelectorAll('.win'), { opacity: 0, duration: .3, stagger: .05 }, t + 1);
        tl.to(el.querySelectorAll('.wv'), { x: 120, duration: 6, ease: 'none' }, t);
        const al = el.querySelector('.ali');
        tl.from(al, { x: -520, duration: 3.2, ease: 'power1.out' }, t + 1.4);
        tl.to(al, { y: -18, duration: .3, yoyo: true, repeat: 10, ease: 'sine.inOut' }, t + 1.4);
      } },

    fridge: { dur: 5,
      build(s) {
        const R = '#CE1126', G = '#007A3D', MINT = '#D9F3E3';
        return T(s.title, 'head', 'font-size:112px;position:absolute;top:210px;left:60px;right:60px') +
          `<svg style="position:absolute;left:0;top:400px" width="1080" height="1100" viewBox="0 0 1080 1100"><defs><radialGradient id="fl"><stop offset="0" stop-color="#fff" stop-opacity=".95"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient></defs>
            <ellipse class="glow" cx="650" cy="480" rx="520" ry="560" fill="url(#fl)"/>
            <rect x="520" y="60" width="400" height="860" rx="40" fill="#fff" stroke="${G}" stroke-width="14"/>
            <rect x="544" y="84" width="352" height="812" rx="22" fill="${MINT}"/>
            <path d="M544 320 H896 M544 540 H896 M544 740 H896" stroke="${G}" stroke-width="10"/>
            <text class="qm" x="720" y="470" text-anchor="middle" style="font-family:var(--fHead);font-weight:900;font-size:190px;fill:${R}">؟</text>
            <path class="fdoor" d="M520 60 L330 120 V860 L520 920Z" fill="#fff" stroke="${G}" stroke-width="14" stroke-linejoin="round" style="transform-origin:520px 490px"/>
          </svg>` +
          `<div class="ali" style="position:absolute;left:70px;top:830px;width:330px">${person('tired', 330)}</div>` +
          `<div class="bub" style="position:absolute;left:60px;top:560px;width:330px;height:190px;border-radius:95px;background:#fff;box-shadow:0 12px 30px rgba(0,60,30,.25);display:flex;align-items:center;justify-content:center;font-weight:900;font-size:56px;color:#CE1126">شنو آكل؟</div><div class="bub2" style="position:absolute;left:190px;top:766px;width:46px;height:46px;border-radius:50%;background:#fff;box-shadow:0 8px 20px rgba(0,60,30,.2)"></div>`;
      },
      anim(el, t, k, s) {
        S.textIn(el.querySelector('.txt'), t + 3.5);
        tl.from(el.querySelector('.ali'), { x: -450, duration: .9, ease: 'power3.out' }, t + .1);
        tl.from(el.querySelector('.fdoor'), { scaleX: .05, duration: .6, ease: 'power2.out' }, t + .9); cue('whoosh', t + .9);
        tl.from(el.querySelector('.glow'), { opacity: 0, duration: .6 }, t + 1.0);
        S.popIn(el.querySelector('.qm'), t + 1.6);
        tl.to(el.querySelector('.qm'), { rotation: 8, svgOrigin: '720 400', duration: .25, yoyo: true, repeat: 5 }, t + 2.0);
        tl.from(el.querySelectorAll('.bub, .bub2'), { scale: 0, duration: .45, stagger: .1, ease: 'back.out(2.5)' }, t + 3.3);
        tl.to(el.querySelector('.ali'), { rotation: -3, duration: .5, yoyo: true, repeat: 3, ease: 'sine.inOut', transformOrigin: '50% 100%' }, t + 3.3);
      } },

    route: { dur: 8,
      build(s) {
        const R = '#CE1126', G = '#007A3D';
        const river = 'C 640 220 420 330 520 480 S 640 700 520 860 S 470 1000 500 1080';
        const left = `M 0 0 L 560 0 L 560 40 ${river} L 0 1080 Z`, right = `M 1000 0 L 560 0 L 560 40 ${river} L 1000 1080 Z`;
        const city = 'M 500 30 C 760 10 960 120 960 330 C 990 560 960 800 860 960 C 740 1090 520 1080 380 1050 C 160 1020 40 880 50 640 C 20 420 60 200 200 100 C 300 40 400 40 500 30 Z';
        const pin = (x, y, c, lbl) => `<g class="pin" transform="translate(${x},${y})"><path d="M0 0 C-38 -46 -40 -92 0 -92 C40 -92 38 -46 0 0Z" fill="${c}" stroke="#fff" stroke-width="8"/><circle cy="-60" r="14" fill="#fff"/><text y="-112" text-anchor="middle" style="font-family:var(--fHead);font-weight:900;font-size:46px;fill:#fff;paint-order:stroke;stroke:rgba(0,70,35,.85);stroke-width:9px;stroke-linejoin:round">${lbl}</text></g>`;
        const rt = 'M 250 430 C 340 340 440 300 520 410 S 640 560 790 570';
        return T(s.title, 'head', 'font-size:104px;position:absolute;top:190px;left:60px;right:60px') +
          `<svg class="mapsvg" width="1000" height="1100" viewBox="0 0 1000 1100" style="position:absolute;top:400px;left:40px;overflow:visible"><defs><clipPath id="cityclip2"><path d="${city}"/></clipPath></defs>
            <g class="land" style="transform-origin:500px 550px"><g clip-path="url(#cityclip2)"><path d="${left}" fill="${G}"/><path d="${right}" fill="${R}"/><path class="tig" d="M 560 40 ${river}" fill="none" stroke="#fff" stroke-width="34" stroke-linecap="round"/></g><path d="${city}" fill="none" stroke="#fff" stroke-width="10"/>
            <g class="bridge" transform="translate(548,452) rotate(-38)"><rect x="-95" y="-15" width="190" height="30" rx="8" fill="#fff" stroke="${G}" stroke-width="6"/><path d="M-70 -15 V15 M-35 -15 V15 M0 -15 V15 M35 -15 V15 M70 -15 V15" stroke="${G}" stroke-width="4"/></g></g>
            <text class="lk" x="230" y="1010" text-anchor="middle" style="font-family:var(--fHead);font-weight:900;font-size:74px;fill:#fff;paint-order:stroke;stroke:rgba(0,70,35,.6);stroke-width:10px">الكرخ</text><text class="lr" x="770" y="1010" text-anchor="middle" style="font-family:var(--fHead);font-weight:900;font-size:74px;fill:#fff;paint-order:stroke;stroke:rgba(0,70,35,.6);stroke-width:10px">الرصافة</text>
            <path class="rt" d="${rt}" fill="none" stroke="#fff" stroke-width="12" stroke-linecap="round" stroke-dasharray="2 24"/>
            ${pin(250, 430, '#fff', 'المطعم')}${pin(790, 570, '#fff', 'بيتك')}
            <circle class="pd1" cx="250" cy="370" r="14" fill="${R}"/><circle class="pd2" cx="790" cy="510" r="14" fill="${R}"/>
            <g class="bk"><g transform="translate(100,-118) scale(-.8,.8)">${(ICONS.motorbike || {}).body || ''}</g></g>
          </svg>`;
      },
      anim(el, t, k, s) {
        S.textIn(el.querySelector('.txt'), t + .1);
        tl.from(el.querySelector('.land'), { scale: .7, opacity: 0, duration: .6, ease: 'back.out(1.4)' }, t);
        draw(el.querySelector('.tig'), t + .1, .8, 'power2.out');
        tl.from(el.querySelectorAll('.pin'), { scale: 0, transformOrigin: '0 0', duration: .4, stagger: .25, ease: 'back.out(3)' }, t + .8);
        const rt = el.querySelector('.rt'), bk = el.querySelector('.bk'), L = rt.getTotalLength(), o = { p: 0 };
        const p0 = rt.getPointAtLength(0); bk.setAttribute('transform', `translate(${p0.x},${p0.y})`); tl.set(bk, { opacity: 0 }, t); tl.set(bk, { opacity: 1 }, t + 1.6);
        tl.fromTo(rt, { strokeDashoffset: 0, opacity: 0 }, { opacity: 1, duration: .3 }, t + 1.4);
        tl.to(o, { p: 1, duration: 5.2, ease: 'none', onUpdate() { const pt = rt.getPointAtLength(o.p * L); bk.setAttribute('transform', `translate(${pt.x},${pt.y})`); } }, t + 1.6); cue('whoosh', t + 1.6);
        tl.to(el.querySelector('.mapsvg'), { scale: 1.06, duration: 8, ease: 'none', transformOrigin: '50% 50%' }, t);
      } },

    door: { dur: 4.5,
      build(s) {
        const R = '#CE1126', G = '#007A3D';
        return `<div style="position:absolute;left:110px;top:420px;width:860px;height:1010px;border-radius:44px;background:#E8F5EC"></div>` +
          `<div class="frame" style="position:absolute;left:340px;top:520px;width:400px;height:890px;border:16px solid ${G};border-radius:200px 200px 0 0;background:#FFF1F1;overflow:hidden"><div class="ali2" style="position:absolute;left:34px;top:420px;width:300px">${person('happy', 300)}</div><div class="leaf" style="position:absolute;inset:0;background:${G};transform-origin:100% 50%"><div style="position:absolute;left:36px;top:46%;width:46px;height:46px;border-radius:50%;background:${R}"></div><div style="position:absolute;left:60px;right:60px;top:70px;height:230px;border-radius:120px 120px 20px 20px;border:8px solid rgba(255,255,255,.35)"></div></div></div>` +
          `<div class="knock head" style="position:absolute;left:100px;top:600px;font-size:120px;color:${R};transform:rotate(-8deg)">طَق! طَق!</div>` +
          `<div style="position:absolute;left:0;right:0;top:1400px;height:24px;background:${G}"></div>` +
          `<div class="rb" style="position:absolute;left:560px;top:1040px;width:560px">${svgIcon('motorbike', 560)}</div>` +
          `<div class="box" style="position:absolute;left:684px;top:1030px;width:110px;height:92px;border-radius:14px;background:${R};border:6px solid #fff;opacity:0"><div style="position:absolute;left:0;right:0;top:34px;height:12px;background:#fff"></div></div>`;
      },
      anim(el, t, k, s) {
        tl.from(el.querySelector('.knock'), { scale: 0, rotation: -30, duration: .35, ease: 'back.out(3)' }, t + .15); cue('hits', t + .2);
        tl.to(el.querySelector('.knock'), { scale: 1.12, duration: .15, yoyo: true, repeat: 3 }, t + .5);
        tl.from(el.querySelector('.rb'), { x: 900, duration: .6, ease: 'power3.out' }, t + .3); cue('whoosh', t + .3);
        tl.to(el.querySelectorAll('.wh1, .wh2'), { rotation: 540, transformOrigin: '50% 50%', duration: .7, ease: 'none' }, t + .3);
        tl.to(el.querySelector('.leaf'), { scaleX: .1, duration: .6, ease: 'power2.inOut' }, t + 1.4);
        tl.from(el.querySelector('.ali2'), { y: 80, opacity: 0, duration: .5, ease: 'power2.out' }, t + 1.7);
        tl.set(el.querySelector('.box'), { opacity: 1 }, t + 2.3);
        tl.fromTo(el.querySelector('.box'), { x: 0, y: 0 }, { x: -270, y: 110, duration: .6, ease: 'power2.inOut' }, t + 2.3);
        tl.to(el.querySelector('.box'), { y: 60, duration: .3, yoyo: true, repeat: 1 }, t + 2.3);
        tl.to(el.querySelector('.box'), { opacity: 0, duration: .25 }, t + 3.1);
        tl.to(el.querySelector('.ali2'), { y: -10, duration: .2, yoyo: true, repeat: 5 }, t + 2.9);
      } },

    table: { dur: 4.5,
      build(s) {
        const R = '#CE1126', G = '#007A3D';
        let sp = ''; for (let i = 0; i < 6; i++) sp += icon('sparkle', 60 + (i % 3) * 18, 'float spk', `left:${[110, 860, 180, 820, 520, 300][i]}px;top:${[640, 700, 1000, 960, 560, 480][i]}px`);
        const steam = x => `<svg class="steam" style="position:absolute;left:${x}px;top:960px" width="70" height="160" viewBox="0 0 70 160"><path d="M35 150 Q10 120 35 90 T35 30" fill="none" stroke="#fff" stroke-width="9" stroke-linecap="round" opacity=".85"/></svg>`;
        return sp + `<div class="ali3" style="position:absolute;left:360px;top:610px;width:360px;height:600px;overflow:hidden">${person('happy', 360)}</div>` +
          steam(380) + steam(500) + steam(620) +
          `<div style="position:absolute;left:300px;top:1180px;width:480px;height:46px;border-radius:50%;background:#fff"></div>` +
          `<div class="food" style="position:absolute;left:380px;top:990px">${maskIcon('burger', 330, '', 'color:#fff')}</div><div class="food" style="position:absolute;left:150px;top:1060px">${maskIcon('fries', 190, '', 'color:#fff')}</div><div class="food" style="position:absolute;left:760px;top:1060px">${maskIcon('cup', 170, '', 'color:#fff')}</div>` +
          `<div style="position:absolute;left:90px;top:1226px;width:900px;height:44px;border-radius:22px;background:#fff"></div><div style="position:absolute;left:150px;top:1270px;width:780px;height:230px;background:${G};border-radius:0 0 40px 40px"></div>`;
      },
      anim(el, t, k, s) {
        tl.from(el.querySelector('.ali3'), { y: 200, opacity: 0, duration: .7, ease: 'power3.out' }, t + .1);
        tl.from(el.querySelectorAll('.food'), { y: -300, opacity: 0, duration: .5, stagger: .15, ease: 'bounce.out' }, t + .5); cue('pops', t + .6);
        tl.fromTo(el.querySelectorAll('.steam'), { y: 20, opacity: 0 }, { y: -70, opacity: 1, duration: 1.1, stagger: .25, repeat: 3, ease: 'power1.out' }, t + 1.0);
        tl.from(el.querySelectorAll('.spk'), { scale: 0, rotation: -90, duration: .5, stagger: .1, ease: 'back.out(3)' }, t + 1.2);
        tl.to(el.querySelector('.ali3 .pp'), { y: -12, duration: .35, yoyo: true, repeat: 7, ease: 'sine.inOut' }, t + 1.0);
      } },

    testimonial: { dur: 2.6,
      build: s => T(s.title, 'head', 'font-size:100px;margin-bottom:50px') + `<div class="card tcard"><div class="qm head">”</div><div class="qt">${esc(s.quote || '')}</div><div class="qn"><b>${esc(s.name || '')}</b>${s.rating ? `<span class="stars ltr" style="font-size:40px"><span>${'★'.repeat(Math.round(+s.rating || 5))}</span></span>` : ''}</div></div>`,
      anim(el, t, k) { S.textIn(el.querySelector('.txt'), t + .05); S.itemsIn([el.querySelector('.tcard')], t + .35 * k); tl.from(el.querySelector('.qm'), { scale: 0, rotation: -30, duration: .5, ease: 'back.out(2.5)' }, t + .6 * k); tl.from(el.querySelector('.qn'), { y: 20, opacity: 0, duration: .4 }, t + .9 * k); } },

    compare: { dur: 2.8,
      build(s) { const side = (o, cls) => `<div class="cmp ${cls}">${o.icon ? icon(o.icon, 150) : ''}<div><div class="cl">${esc(o.label || '')}</div><div class="ct head">${esc(o.text || '')}</div></div></div>`;
        return T(s.title, 'head', 'font-size:100px;margin-bottom:40px') + side(s.before || {}, 'before') + `<div class="cmp-arrow"><svg width="90" height="90" viewBox="0 0 30 30"><path d="M15 4v20m-8-8 8 8 8-8" fill="none" stroke="var(--accent)" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/></svg></div>` + side(s.after || {}, 'after'); },
      anim(el, t, k) { S.textIn(el.querySelector('.txt'), t + .05); S.itemsIn([el.querySelector('.before')], t + .35 * k);
        tl.from(el.querySelector('.cmp-arrow'), { y: -40, opacity: 0, duration: .4 }, t + .8 * k);
        S.popIn(el.querySelector('.after'), t + 1.05 * k); cue('hits', t + 1.05 * k + .2); } },

    tagline: { dur: 1.7,
      build: s => `<div class="logoWrap">${ringSVG('arc', 440, 205)}<div class="mk">${logoMark(230)}</div></div>` + T(B.name, 'head', 'font-size:120px;margin-top:10px') + T(s.text || B.tagline, 'sub', 'font-size:76px;margin-top:20px;color:var(--ink)'),
      anim(el, t, k) { S.popIn(el.querySelector('.mk'), t + .05); const arc = el.querySelector('.arc'); const L = draw(arc, t + .1, .6 * k);
        const tx = el.querySelectorAll('.txt'); S.textIn(tx[0], t + .3 * k); if (tx[1]) S.textIn(tx[1], t + .65 * k);
        tl.to(arc, { strokeDashoffset: -L, duration: .4, ease: 'power2.in' }, t + 1.15 * k); } },

    cta: { dur: 3.6,
      build(s) {
        const b = s.button || {}; const kind = b.kind || 'whatsapp';
        return `<div class="logoTile mk">${logoMark(190)}</div>` + T(B.name, 'head nmT', 'font-size:110px;margin-top:24px') + T(s.sub, 'sub up', 'font-size:46px') +
          (s.rating ? `<div class="stars ltr up" style="margin-top:8px"><span>★★★★★</span> ${digits(s.rating)}</div>` : '') + T(s.cta || (RTL ? 'اطلب *الآن*' : 'Order *now*'), 'head ctaT', 'font-size:140px;margin-top:30px') +
          `<div class="btnWrap"><div class="btn ${kind === 'whatsapp' ? 'whatsapp' : ''}">${BTN_ICONS[kind] || ''}${esc(b.text || '')}</div><svg width="900" height="260" viewBox="0 0 900 260"><path class="ring2" d="M450 18 C720 14 880 60 880 130 C880 205 700 244 450 244 C190 244 22 205 22 130 C22 62 170 22 420 22" fill="none" stroke="var(--accent)" stroke-width="10" stroke-linecap="round"/></svg></div>` +
          (s.phone ? `<div class="ltr head late" style="font-size:56px;margin-top:40px;font-weight:800">${esc(s.phone)}</div>` : '') + T(s.note, 'sub late', 'font-size:40px;margin-top:6px');
      },
      anim(el, t, k) {
        const q = c => [...el.querySelectorAll(c)];
        S.popIn(el.querySelector('.mk'), t + .05);
        tl.from(q('.nmT, .up'), { y: 50, opacity: 0, duration: .4, stagger: .1 }, t + .3 * k);
        S.textIn(el.querySelector('.ctaT'), t + .65 * k);
        S.popIn(el.querySelector('.btn'), t + 1.05 * k);
        if (q('.late').length) tl.from(q('.late'), { y: 40, opacity: 0, duration: .35, stagger: .1 }, t + 1.25 * k);
        draw(el.querySelector('.ring2'), t + 1.4 * k, .7);
        tl.to(el.querySelector('.btn'), { scale: 1.06, duration: .25, yoyo: true, repeat: 3, ease: 'sine.inOut' }, t + 1.8 * k);
      } },
  };

  // ================= ASSEMBLE =================
  S.setup && S.setup();
  const surfVars = sf => Object.entries(sf).map(([key, v]) => `--${key}:${v}`).join(';');
  let t = 0, prev = null; const SCENE_TIMES = [];
  (AD.scenes || []).forEach((s, i) => {
    const def = SCENES[s.type]; if (!def) { console.error('unknown scene type', s.type); return; }
    const sf = Object.assign({}, S.surface(i), s.surface || {});
    const el = document.createElement('div'); el.className = 'scene sc-' + s.type;
    el.setAttribute('style', surfVars(sf));
    el.innerHTML = (S.sceneExtra ? S.sceneExtra(s, i) : '') + `<div class="inner">${def.build(s)}</div>`;
    stage.insertBefore(el, document.getElementById('swoosh') || document.getElementById('flash') || stage.querySelector('.ovl'));
    const k = S.speed; const dur = (s.dur || def.dur) * k;
    if (!prev) tl.set(el, { opacity: 1 }, 0); else { S.transition(t, prev, el, sf); tl.set(prev, { opacity: 0 }, t + .7); }
    def.anim(el, t, k, s); S.onScene && S.onScene(el, t, dur);
    SCENE_TIMES.push({ type: s.type, start: +t.toFixed(2), dur: +dur.toFixed(2) });
    t += dur; prev = el;
  });
  S.finish && S.finish(t);
  tl.set({}, {}, t);
  window.tl = tl; window.DURATION = +t.toFixed(2); window.SCENE_TIMES = SCENE_TIMES;
  window.CUES = Object.assign(CUES, { mood: AD.mood || S.mood, bpm: AD.bpm || S.bpm, duration: window.DURATION, style: STYLE_NAME });
  window.AD_STYLES = Object.fromEntries(Object.entries(STYLES).map(([n, v]) => [n, v.label]));
  if (!location.search.includes('render')) { tl.repeat(-1); tl.play(); }
})();
