/* PLATE — slider, portions, cart. Reads everything from MENU (menu.js). */
(() => {
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const DUR = reduce ? 200 : 700, EASE = 'cubic-bezier(.65,0,.15,1)';
  const D = MENU.dishes, N = D.length;
  const fmt = new Intl.NumberFormat(MENU.locale, { style: 'currency', currency: MENU.currency });
  const money = c => fmt.format(c / 100);
  const pad = n => String(n).padStart(2, '0');
  const portionOf = id => MENU.portions.find(p => p.id === id) || MENU.portions[0];
  const dishOf = id => D.find(d => d.id === id);
  // price in cents; non-regular portions round to the nearest $0.50
  const unitCents = (d, pid) => { const m = portionOf(pid).mult; const v = m === 1 ? d.price : Math.round(d.price * m * 2) / 2; return Math.round(v * 100); };

  /* ───────── state ───────── */
  const KEY = 'plate.cart.v1';
  const defaults = { items: [], mode: 'delivery', address: '', pickup: 'asap' };
  let cart = { ...defaults };
  try { const s = JSON.parse(localStorage.getItem(KEY)); if (s && Array.isArray(s.items)) cart = { ...defaults, ...s, items: s.items.filter(i => dishOf(i.id)) }; } catch (e) {}
  const save = () => { try { localStorage.setItem(KEY, JSON.stringify(cart)); } catch (e) {} };

  let cur = Math.max(0, Math.min(N - 1, (parseInt(location.hash.slice(1), 10) || 1) - 1));
  let portion = MENU.portions[0].id, qty = 1, busy = false, pending = null, shownPrice = 0;

  /* ───────── stage + thumbs ───────── */
  const stage = $('#stage'), rail = $('#rail'), marker = $('#marker');
  const slides = [], thumbs = [], thumbURL = [], ready = [];
  D.forEach((d, i) => {
    const s = document.createElement('div'); s.className = 'slide'; s.setAttribute('role', 'img'); s.setAttribute('aria-label', `${d.name.join(' ')} — overhead view`);
    stage.appendChild(s); slides.push(s);
    const t = document.createElement('button'); t.type = 'button'; t.className = 'thumb'; t.setAttribute('aria-label', `${d.name.join(' ')}, ${money(unitCents(d, 'regular'))}`);
    t.innerHTML = `<em>${pad(i + 1)}</em>`; rail.appendChild(t); thumbs.push(t);
    t.addEventListener('click', () => goTo(i));
  });

  function mountArt(i, source) {
    // source: canvas (procedural) or HTMLImageElement (photo)
    const d = D[i], s = slides[i], t = thumbs[i];
    let main, th;
    if (source instanceof HTMLCanvasElement) {
      main = source;
      th = document.createElement('canvas'); th.width = th.height = 220;
      const W = source.width, a = 70 / 1200 * W, b = 1060 / 1200 * W;
      th.getContext('2d').drawImage(source, a, a, b, b, 0, 0, 220, 220);
      thumbURL[i] = th.toDataURL('image/png');
    } else { main = source; th = new Image(); th.src = source.src; th.alt = ''; s.classList.add('photo'); thumbURL[i] = source.src; }
    main.setAttribute('aria-hidden', 'true'); s.appendChild(main);
    t.prepend(th); requestAnimationFrame(() => t.classList.add('ready'));
    ready[i] = true;
    if (cartOpen) renderCart();
  }
  function load(i) {
    const d = D[i];
    if (d.image) return new Promise(res => { const im = new Image(); im.onload = () => { mountArt(i, im); res(); }; im.onerror = () => res(); im.src = d.image; });
    return PlateArt.render(d.art, 1400).then(c => mountArt(i, c)).catch(e => console.warn('art failed', d.id, e));
  }
  (async () => {
    await load(cur);
    revealFirst();
    for (let k = 1; k < N; k++) await load((cur + k) % N);
  })();

  function revealFirst() {
    const s = slides[cur]; s.classList.add('on');
    if (!reduce) s.animate([{ opacity: 0, transform: 'translate3d(8%,0,0) rotate(5deg) scale(.96)' }, { opacity: 1, transform: 'none' }], { duration: 1000, easing: 'cubic-bezier(.2,.8,.2,1)' });
  }

  /* ───────── info panel ───────── */
  const el = { idx: $('#idxNow'), all: $('#idxAll'), cat: $('#cat'), l1: $('#title .l1'), l2: $('#title .l2'), desc: $('#desc'), price: $('#price'), unit: $('#unit'), portions: $('#portions'), qty: $('#qVal') };
  el.all.textContent = pad(N);
  MENU.portions.forEach(p => {
    const b = document.createElement('button'); b.type = 'button'; b.className = 'portion'; b.dataset.id = p.id; b.setAttribute('role', 'radio'); b.title = p.note; b.textContent = p.label;
    b.addEventListener('click', () => { portion = p.id; qty = Math.max(1, qty); refreshPrice(); });
    el.portions.appendChild(b);
  });
  function fillStatic(i) {
    const d = D[i];
    el.idx.textContent = pad(i + 1); el.cat.textContent = d.category;
    el.l1.textContent = d.name[0]; el.l2.textContent = d.name[1] || '';
    el.desc.textContent = d.description;
    $('#dName').innerHTML = `${d.name[0]} <em>${d.name[1] || ''}</em>`;
    $('#dIng').innerHTML = d.ingredients.map(x => `<li>${esc(x)}</li>`).join('');
    $('#dAll').innerHTML = d.allergens.length ? d.allergens.map(x => `<span class="chip al">${esc(x)}</span>`).join('') : '<span class="chip">None declared</span>';
    $('#dDiet').innerHTML = (d.diet || []).map(x => `<span class="chip">${esc(x)}</span>`).join('') || '<span class="chip">—</span>';
    document.title = `${d.name.join(' ')} — PLATE · The Art of Five`;
    history.replaceState(null, '', '#' + (i + 1));
    thumbs.forEach((t, k) => t.setAttribute('aria-current', k === i));
    marker.style.setProperty('--i', i);
  }
  function refreshPrice(instant) {
    const d = D[cur], u = unitCents(d, portion), total = u * qty;
    $$('.portion').forEach(b => b.setAttribute('aria-checked', b.dataset.id === portion));
    el.qty.textContent = qty;
    el.unit.textContent = qty > 1 ? `${money(u)} × ${qty} · ${portionOf(portion).label}` : `${portionOf(portion).label} · ${portionOf(portion).note}`;
    tween(shownPrice, total, instant ? 0 : 420);
  }
  let tw;
  function tween(a, b, ms) {
    cancelAnimationFrame(tw);
    if (!ms || reduce) { shownPrice = b; el.price.textContent = money(b); return; }
    const t0 = performance.now();
    const step = t => { const p = Math.min(1, (t - t0) / ms), e = 1 - Math.pow(1 - p, 3); shownPrice = Math.round(a + (b - a) * e); el.price.textContent = money(shownPrice); if (p < 1) tw = requestAnimationFrame(step); };
    tw = requestAnimationFrame(step);
  }
  const swapEls = $$('.swap');
  function updateInfo(i, instant) {
    if (instant || reduce) { fillStatic(i); refreshPrice(true); return; }
    swapEls.forEach((e, k) => e.animate([{ opacity: 1, transform: 'none' }, { opacity: 0, transform: 'translateX(-26px)' }], { duration: 260, delay: k * 16, easing: 'cubic-bezier(.5,0,.9,.5)', fill: 'forwards' }));
    setTimeout(() => {
      fillStatic(i); refreshPrice();
      swapEls.forEach((e, k) => { e.getAnimations().forEach(a => a.cancel()); e.animate([{ opacity: 0, transform: 'translateX(34px)' }, { opacity: 1, transform: 'none' }], { duration: 400, delay: k * 18, easing: 'cubic-bezier(.2,.8,.2,1)', fill: 'backwards' }); });
    }, 280);
  }

  /* ───────── slider ───────── */
  async function goTo(n) {
    n = ((n % N) + N) % N;
    if (n === cur) return;
    if (busy) { pending = n; return; }
    closeDetail();
    if (!ready[n]) { await load(n); }
    busy = true;
    const from = cur; cur = n; qty = 1;
    const a = slides[from], b = slides[n], rot = reduce ? 0 : 6;
    b.classList.add('on'); b.style.zIndex = 2; a.style.zIndex = 1;
    const out = a.animate([
      { transform: 'translate3d(0,0,0) rotate(0deg) scale(1)', opacity: 1 },
      { opacity: 1, offset: .35 },
      { transform: `translate3d(${reduce ? 0 : -62}%,0,0) rotate(${-rot}deg) scale(.94)`, opacity: 0 }], { duration: DUR, easing: EASE, fill: 'forwards' });
    const inn = b.animate([
      { transform: `translate3d(${reduce ? 0 : 62}%,0,0) rotate(${rot}deg) scale(.94)`, opacity: 0 },
      { opacity: 1, offset: .5 },
      { transform: 'translate3d(0,0,0) rotate(0deg) scale(1)', opacity: 1 }], { duration: DUR, easing: EASE, fill: 'forwards' });
    thumbs.forEach((t, k) => t.setAttribute('aria-current', k === n));
    marker.style.setProperty('--i', n);
    updateInfo(n);
    await inn.finished.catch(() => {});
    a.classList.remove('on'); out.cancel(); inn.cancel(); a.style.zIndex = b.style.zIndex = '';
    busy = false;
    if (pending !== null) { const p = pending; pending = null; if (p !== cur) goTo(p); }
  }
  const step = d => goTo(cur + d);
  $('#next').onclick = () => step(1); $('#prev').onclick = () => step(-1);
  addEventListener('keydown', e => {
    if (cartOpen || $('#infoDlg').open || /INPUT|SELECT|TEXTAREA/.test(document.activeElement.tagName)) return;
    if (e.key === 'ArrowRight' || e.key === 'ArrowDown') { e.preventDefault(); step(1); }
    if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') { e.preventDefault(); step(-1); }
  });
  let wheelLock = 0;
  addEventListener('wheel', e => {
    if (cartOpen || e.target.closest('.dBody,dialog,.detail')) return;
    const d = Math.abs(e.deltaY) > Math.abs(e.deltaX) ? e.deltaY : e.deltaX;
    if (Math.abs(d) < 12 || performance.now() < wheelLock) return;
    wheelLock = performance.now() + DUR + 250; step(d > 0 ? 1 : -1);
  }, { passive: true });
  let tx = 0, ty = 0;
  addEventListener('touchstart', e => { tx = e.touches[0].clientX; ty = e.touches[0].clientY; }, { passive: true });
  addEventListener('touchend', e => {
    if (cartOpen || e.target.closest('.dBody,.detail,.info')) return;
    const dx = e.changedTouches[0].clientX - tx, dy = e.changedTouches[0].clientY - ty;
    if (Math.abs(dx) > 48 && Math.abs(dx) > Math.abs(dy)) step(dx < 0 ? 1 : -1);
  }, { passive: true });

  /* qty / order / details */
  $('#qMinus').onclick = () => { qty = Math.max(1, qty - 1); refreshPrice(); };
  $('#qPlus').onclick = () => { qty = Math.min(20, qty + 1); refreshPrice(); };
  $('#orderBtn').onclick = () => {
    const d = D[cur], ex = cart.items.find(i => i.id === d.id && i.portion === portion);
    if (ex) ex.qty = Math.min(50, ex.qty + qty); else cart.items.push({ id: d.id, portion, qty });
    save(); renderBadge(true); toast(`<b>${qty}×</b> ${esc(d.name.join(' '))} added`); openCart();
  };
  const detail = $('#detail'), dBtn = $('#detailsBtn');
  function openDetail() { detail.classList.add('open'); dBtn.setAttribute('aria-expanded', 'true'); $('#detailClose').focus({ preventScroll: true }); }
  function closeDetail() { if (!detail.classList.contains('open')) return; detail.classList.remove('open'); dBtn.setAttribute('aria-expanded', 'false'); }
  dBtn.onclick = openDetail; $('#detailClose').onclick = () => { closeDetail(); dBtn.focus(); };

  /* ───────── cart ───────── */
  const drawer = $('#cart'), scrim = $('#scrim'), body = $('#dBody'), foot = $('#dFoot'), cartBtn = $('#cartBtn');
  let cartOpen = false, placed = null, addrErr = false;
  function calc() {
    const sub = cart.items.reduce((s, i) => s + unitCents(dishOf(i.id), i.portion) * i.qty, 0);
    const free = MENU.delivery.freeOver * 100;
    const fee = cart.mode === 'delivery' && sub > 0 && sub < free ? Math.round(MENU.delivery.fee * 100) : 0;
    const tax = Math.round(sub * MENU.taxRate);
    return { sub, fee, tax, total: sub + fee + tax, count: cart.items.reduce((s, i) => s + i.qty, 0), free };
  }
  function renderBadge(bump) {
    const c = calc(); $('#cartN').textContent = c.count; $('#cartTot').textContent = c.count ? money(c.total) : '';
    cartBtn.classList.toggle('has', c.count > 0);
    cartBtn.setAttribute('aria-label', `Cart, ${c.count} item${c.count === 1 ? '' : 's'}`);
    if (bump) { const n = $('#cartN'); n.classList.remove('bump'); void n.offsetWidth; n.classList.add('bump'); }
  }
  function slots() {
    const out = [['asap', `ASAP · ${MENU.pickup.eta}`]]; const t = new Date(Date.now() + 45 * 60000); t.setMinutes(Math.ceil(t.getMinutes() / 15) * 15, 0, 0);
    for (let k = 0; k < 8; k++) { const s = new Date(t.getTime() + k * 15 * 60000); out.push([String(s.getTime()), s.toLocaleTimeString(MENU.locale, { hour: 'numeric', minute: '2-digit' })]); }
    return out;
  }
  function renderCart() {
    if (placed) {
      body.innerHTML = `<div class="done"><div class="ring"><svg viewBox="0 0 24 24" fill="none" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg></div><h3>Thank you, <em>order received</em></h3><p>${placed.mode === 'delivery' ? `Arriving in ${MENU.delivery.eta} at<br>${esc(placed.address)}` : `Ready for pickup in ${MENU.pickup.eta}<br>${esc(MENU.pickup.address)}`}</p><p class="no">№ ${placed.no} · ${money(placed.total)}</p><button type="button" class="ghost" id="again">Back to the menu</button></div>`;
      foot.innerHTML = `<p class="fine">Demo checkout — no payment is processed.</p>`;
      $('#again').onclick = () => { placed = null; closeCart(); };
      return;
    }
    const c = calc();
    if (!cart.items.length) {
      body.innerHTML = `<div class="empty"><h3>Your plate is empty</h3><p>Five dishes, each one made to be the centre of the table. Choose one to begin.</p><button type="button" class="ghost" id="browse">Browse the five</button></div>`;
      foot.innerHTML = ''; $('#browse').onclick = closeCart; return;
    }
    const lines = cart.items.map((it, k) => {
      const d = dishOf(it.id), u = unitCents(d, it.portion), p = portionOf(it.portion), idx = D.indexOf(d);
      return `<li class="line"><div class="ph">${thumbURL[idx] ? `<img src="${thumbURL[idx]}" alt="">` : ''}</div><div><h4>${esc(d.name.join(' '))}</h4><div class="sub">${p.label} · ${money(u)}</div><div class="q"><button type="button" data-k="${k}" data-d="-1" aria-label="Decrease">−</button><output>${it.qty}</output><button type="button" data-k="${k}" data-d="1" aria-label="Increase">+</button></div></div><div class="rt"><b>${money(u * it.qty)}</b><button type="button" class="rm" data-rm="${k}">Remove</button></div></li>`;
    }).join('');
    const del = cart.mode === 'delivery';
    body.innerHTML = `<div class="seg" data-mode="${cart.mode}" role="radiogroup" aria-label="Fulfilment"><i></i><button type="button" role="radio" aria-checked="${del}" data-mode="delivery">Delivery</button><button type="button" role="radio" aria-checked="${!del}" data-mode="pickup">Pickup</button></div>
      <div class="fulfil">${del ? `<label for="addr">Delivery address</label><input id="addr" class="${addrErr ? 'err' : ''}" autocomplete="street-address" placeholder="Street, apartment, city" value="${esc(cart.address)}">${addrErr ? '<div class="errmsg">Please add a delivery address.</div>' : ''}<div class="eta">${MENU.delivery.eta} · ${money(Math.round(MENU.delivery.fee * 100))} fee, free over ${money(c.free)}</div>` : `<label for="pt">Pickup time</label><select id="pt">${slots().map(([v, l]) => `<option value="${v}"${String(cart.pickup) === v ? ' selected' : ''}>${l}</option>`).join('')}</select><div class="eta">${esc(MENU.pickup.address)}</div>`}</div>
      <ul class="lines">${lines}</ul>`;
    foot.innerHTML = `<div class="sum"><div><span>Subtotal</span><span>${money(c.sub)}</span></div><div><span>${del ? 'Delivery' : 'Pickup'}</span><span>${c.fee ? money(c.fee) : 'Free'}</span></div><div><span>Tax (${(MENU.taxRate * 100).toFixed(2).replace(/\.?0+$/, '')}%)</span><span>${money(c.tax)}</span></div>${del && c.sub > 0 && c.sub < c.free ? `<div class="hint"><span>Add <b>${money(c.free - c.sub)}</b> for free delivery</span><span></span></div>` : ''}<div class="total"><span>Total</span><span>${money(c.total)}</span></div></div><button type="button" class="place" id="place">Place order</button><p class="fine">Demo checkout — no payment is processed.</p>`;
    $$('.seg button', body).forEach(b => b.onclick = () => { cart.mode = b.dataset.mode; addrErr = false; save(); renderCart(); renderBadge(); });
    $$('.line .q button', body).forEach(b => b.onclick = () => { const it = cart.items[+b.dataset.k]; it.qty = Math.max(0, Math.min(50, it.qty + +b.dataset.d)); if (!it.qty) cart.items.splice(+b.dataset.k, 1); save(); renderCart(); renderBadge(); });
    $$('.rm', body).forEach(b => b.onclick = () => { cart.items.splice(+b.dataset.rm, 1); save(); renderCart(); renderBadge(); });
    const addr = $('#addr'); if (addr) addr.oninput = () => { cart.address = addr.value; addrErr = false; addr.classList.remove('err'); save(); };
    const pt = $('#pt'); if (pt) pt.onchange = () => { cart.pickup = pt.value; save(); };
    $('#place').onclick = () => {
      if (cart.mode === 'delivery' && cart.address.trim().length < 5) { addrErr = true; renderCart(); $('#addr').focus(); return; }
      placed = { no: Math.random().toString(36).slice(2, 7).toUpperCase(), mode: cart.mode, address: cart.address.trim(), total: calc().total };
      cart.items = []; save(); renderCart(); renderBadge();
    };
  }
  function openCart() { cartOpen = true; placed = null; renderCart(); drawer.classList.add('on'); scrim.classList.add('on'); drawer.setAttribute('aria-hidden', 'false'); setTimeout(() => $('#cartClose').focus({ preventScroll: true }), 50); }
  function closeCart() { cartOpen = false; placed = null; drawer.classList.remove('on'); scrim.classList.remove('on'); drawer.setAttribute('aria-hidden', 'true'); cartBtn.focus({ preventScroll: true }); }
  cartBtn.onclick = () => cartOpen ? closeCart() : openCart(); $('#cartClose').onclick = closeCart; scrim.onclick = closeCart;
  let tt; function toast(h) { const t = $('#toast'); t.innerHTML = h; t.classList.add('on'); clearTimeout(tt); tt = setTimeout(() => t.classList.remove('on'), 2200); }

  /* info dialog */
  const dlg = $('#infoDlg');
  const R = MENU.restaurant;
  $$('[data-nav]').forEach(b => b.onclick = () => {
    const k = b.dataset.nav; if (k === 'menu') return;
    $('#dlgBody').innerHTML = k === 'story'
      ? `<h2>The art <em>of five</em></h2><p>${esc(R.story)}</p>`
      : `<h2>Visit <em>us</em></h2><dl>${R.hours.map(([a, b]) => `<dt>${esc(a)}</dt><dd>${esc(b)}</dd>`).join('')}<dt>Address</dt><dd>${esc(R.address)}</dd><dt>Phone</dt><dd>${esc(R.phone)}</dd></dl>`;
    dlg.showModal();
  });
  $('#dlgClose').onclick = () => dlg.close();
  dlg.addEventListener('click', e => { if (e.target === dlg) dlg.close(); });
  addEventListener('keydown', e => { if (e.key === 'Escape') { if (cartOpen) closeCart(); else closeDetail(); } });

  function esc(s) { return String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c])); }

  /* init */
  fillStatic(cur); refreshPrice(true); renderBadge();
  addEventListener('storage', e => { if (e.key === KEY) { try { cart = { ...defaults, ...JSON.parse(e.newValue) }; renderBadge(); if (cartOpen) renderCart(); } catch (er) {} } });
})();
