/* THE SHELL: preferences, words, the void, levels, the map, sheets, search, keys and swipes. Screens live in screens.js. */
'use strict';
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)], root = document.documentElement;
const esc = s => String(s).replace(/[&<>"']/g, c => '&#' + c.charCodeAt(0) + ';'), clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const mq = q => matchMedia(q);

/* ── preferences: each person's own, remembered on this device ── */
const P = { theme: 'dark', icons: 'line', motion: 'auto', solid: 'auto', density: 'comfortable', lang: 'en', voice: 'en', deep: 'trail', view: 'stacked', hand: false, holo: 'dress-form', small: '12', land: 'map' };
try { Object.assign(P, JSON.parse(localStorage.getItem('juku-look') || '{}')); } catch (e) { /* a private window simply forgets */ }
function setPref(k, v) { P[k] = v; try { localStorage.setItem('juku-look', JSON.stringify(P)); } catch (e) { } applyPrefs(); refresh(); }
const light = () => P.theme === 'light' || (P.theme === 'auto' && mq('(prefers-color-scheme: light)').matches);
const calm = () => P.motion === 'off' || (P.motion === 'auto' && mq('(prefers-reduced-motion: reduce)').matches);
const weak = () => mq('(prefers-reduced-transparency: reduce)').matches || mq('(prefers-contrast: more)').matches || !CSS.supports('(backdrop-filter:blur(1px)) or (-webkit-backdrop-filter:blur(1px))') || (navigator.deviceMemory || 8) <= 2;
const solid = () => P.solid === 'on' || (P.solid === 'auto' && weak());
function applyPrefs() {
  root.dataset.theme = light() ? 'light' : 'dark'; root.dataset.motion = calm() ? 'off' : 'on'; root.dataset.density = P.density;
  root.toggleAttribute('data-solid', solid());
  root.lang = P.lang; root.dir = /^(ar|fa|ur)$/.test(P.lang) ? 'rtl' : 'ltr';
  Void.draw(); Holo.each(h => h.retheme());
}
['(prefers-color-scheme: light)', '(prefers-reduced-motion: reduce)', '(prefers-contrast: more)', '(prefers-reduced-transparency: reduce)'].forEach(q => mq(q).addEventListener('change', () => { applyPrefs(); refresh(); }));

/* ── words, dates and money ── */
const t = s => (window.WORDS && WORDS[P.lang] && WORDS[P.lang][s]) || s;
const loc = () => (P.lang === 'en' ? 'en-GB' : P.lang) + '-u-nu-latn';
const date = (d, o) => new Intl.DateTimeFormat(loc(), o).format(d);
const money = (v, dp = 2) => new Intl.NumberFormat(loc(), { style: 'currency', currency: 'GBP', minimumFractionDigits: dp, maximumFractionDigits: dp }).format(v);
const num = (v, dp = 1) => new Intl.NumberFormat(loc(), { maximumFractionDigits: dp }).format(v);
const hour = h => { const d = new Date(TODAY); d.setHours(Math.floor(h), Math.round(h % 1 * 60)); return date(d, { hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }); };
const THEME_NAME = () => t({ dark: 'Dark', light: 'Light', auto: 'Follow my device' }[P.theme]);
const ic = (n, c = '') => { const s = ICONS[P.icons]; return `<svg class="ic ${/^(back|chevron|arrow-right|sign-out)$/.test(n) ? 'flip' : ''} ${c}" viewBox="0 0 24 24" ${s.a} aria-hidden="true">${s.d[n] || ''}</svg>`; };
const go = (id, p = {}) => `data-go='${JSON.stringify([id, p])}'`;

/* ── the void: points and a floor in perspective. It moves only when a person moves. ── */
const Void = (() => {
  const cv = $('#void canvas'), c = cv.getContext('2d'); let W = 0, H = 0, z = 0, px = 0, py = 0, run = 0;
  const pts = Array.from({ length: 150 }, (_, i) => { const r = n => { const x = Math.sin(i * 91.7 + n * 37.3) * 43758.5; return x - Math.floor(x); }; return [r(1) * 2 - 1, r(2) * 2 - 1, r(3)]; });
  function draw() {
    W = innerWidth; H = innerHeight; const d = Math.min(devicePixelRatio || 1, 2);
    if (cv.width !== W * d || cv.height !== H * d) { cv.width = W * d; cv.height = H * d; }
    c.setTransform(d, 0, 0, d, 0, 0); c.clearRect(0, 0, W, H);
    const s = getComputedStyle(root), day = root.dataset.theme === 'light', far = Math.max(W, H);
    c.strokeStyle = s.getPropertyValue('--holo'); c.lineWidth = 1;
    const hy = H * .62 + py * 18, vx = W / 2 + px * 40;                              // the floor
    for (let i = -14; i <= 14; i++) { c.globalAlpha = (day ? .10 : .13) * (1 - Math.abs(i) / 17); c.beginPath(); c.moveTo(vx + i * 16, hy); c.lineTo(vx + i * far * .17, H + 40); c.stroke(); }
    for (let i = 0; i < 12; i++) { const k = ((i + (z * 6 % 1 + 1) % 1) / 12) ** 2.4; c.globalAlpha = (day ? .12 : .16) * k; const y = hy + (H + 40 - hy) * k; c.beginPath(); c.moveTo(0, y); c.lineTo(W, y); c.stroke(); }
    c.fillStyle = s.getPropertyValue('--star');
    for (const p of pts) { const q = ((p[2] - z) % 1 + 1) % 1, k = 1 / (.25 + q * 1.5); const x = W / 2 + (p[0] * far * .34 + px * 30) * k, y = H / 2 + (p[1] * far * .34 + py * 30) * k; if (x < 0 || y < 0 || x > W || y > H) continue; c.globalAlpha = (1 - q) * (day ? .55 : .8); const r = (.5 + 1.1 * (1 - q)); c.beginPath(); c.arc(x, y, r, 0, 7); c.fill(); }
    c.globalAlpha = 1;
  }
  function travel(dir) { if (root.dataset.motion === 'off') return draw(); const a = z, t0 = performance.now(), my = ++run; (function f(n) { if (my !== run) return; const k = clamp((n - t0) / 700, 0, 1); z = a + dir * .3 * (1 - (1 - k) ** 4); draw(); if (k < 1) requestAnimationFrame(f); })(t0); }
  return { draw, travel, pan(x, y) { px = x; py = y; draw(); } };
})();

/* ── levels: the approved drill-in ── */
const SCREENS = {}, stack = [];
const top_ = () => stack[stack.length - 1];
const title = l => (l.place && PLACES.find(p => p.id === l.place && p.go)) ? t(PLACES.find(p => p.id === l.place).name) : SCREENS[l.id].title(l.p);
let paint = function (l) {
  const y = l.el.scrollTop; $$('[data-holo]', l.el).forEach(h => h._holo && h._holo.end());
  l.el.innerHTML = SCREENS[l.id].html(l.p, l); l.el.setAttribute('aria-label', title(l)); l.el.scrollTop = y;
  if (SCREENS[l.id].ready) SCREENS[l.id].ready(l.el, l.p, l);
};
function make(id, p, place) {
  const el = document.createElement('section'); el.className = 'lv off ' + (SCREENS[id].cls || ''); el.tabIndex = -1; const l = { id, p: { ...p }, place, el };
  $('#levels').append(el); return l;
}
function settle() {
  const n = stack.length - 1;
  stack.forEach((l, i) => {
    const d = n - i, far = d > 2 && !(P.deep === 'layers' && d < 5);
    l.el.className = 'lv ' + (SCREENS[l.id].cls || '') + (i ? ' deep ' : ' ') + (d === 0 ? 'on' : far ? 'gone' : 'b' + d);
    l.el.inert = d > 0; if (d) $$('[data-holo]', l.el).forEach(h => h._holo && h._holo.pause());
  });
  bar();
}
function open_(id, p = {}, from, place) {
  if (id === 'map') return home(); if (id === 'assistant') return Sheet.open('assistant'); if (id[0] === '!') return setPref(id.slice(1), p);
  Sheet.close(); top_().focus = document.activeElement;
  const l = make(id, p, place); stack.push(l); paint(l);
  if (from) { const r = from.getBoundingClientRect(); l.el.style.setProperty('--ox', clamp((r.x + r.width / 2) / innerWidth * 100, 5, 95) + '%'); l.el.style.setProperty('--oy', clamp((r.y + r.height / 2) / innerHeight * 100, 5, 95) + '%'); }
  l.el.getBoundingClientRect(); settle(); l.el.classList.add('fresh'); Void.travel(1); enterHolos(l); l.el.focus({ preventScroll: true });
}
const enterHolos = l => $$('[data-holo]', l.el).forEach(h => h._holo && h._holo.enter());
function back(n = 1) {
  if (Sheet.on) return Sheet.close(); n = Math.min(n, stack.length - 1); if (n < 1) return;
  const gone = stack.splice(stack.length - n, n); gone.forEach(l => { $$('[data-holo]', l.el).forEach(h => h._holo && h._holo.end()); l.el.inert = true; l.el.className = 'lv deep off ' + (SCREENS[l.id].cls || ''); setTimeout(() => l.el.remove(), calm() ? 0 : 440); });
  settle(); Void.travel(-1); const l = top_(); enterHolos(l); (l.focus && l.focus.isConnected ? l.focus : l.el).focus({ preventScroll: true });
}
const home = () => { if (Sheet.on) Sheet.close(); back(stack.length - 1); };
/* sideways: the place beside this one */
const ring = PLACES.filter(p => p.id !== 'assistant');
function beside(d) {
  const l = stack[1]; if (stack.length !== 2 || !l.place) return; const p = ring[(ring.findIndex(x => x.id === l.place) + d + ring.length) % ring.length], g = p.go || [p.id, {}];
  const n = make(g[0], g[1], p.id), r = root.dir === 'rtl' ? -d : d; n.el.classList.replace('off', r > 0 ? 'off-r' : 'off-l'); paint(n); n.el.getBoundingClientRect();
  l.el.inert = true; l.el.className = 'lv deep ' + (r > 0 ? 'off-l' : 'off-r'); setTimeout(() => { $$('[data-holo]', l.el).forEach(h => h._holo && h._holo.end()); l.el.remove(); }, calm() ? 0 : 440);
  stack[1] = n; settle(); enterHolos(n); n.el.focus({ preventScroll: true });
}
function refresh() { stack.forEach(paint); settle(); enterHolos(top_()); if (Sheet.on) Sheet.paint(); dock(); }
const trail = l => { const i = stack.indexOf(l); return P.deep !== 'trail' || i < 2 ? '' : `<nav class="trail" aria-label="${t('Earlier levels')}">${stack.slice(0, i).map((s, k) => `<button data-do="jump:${i - k}">${esc(title(s))}</button>${ic('chevron', 'chev')}`).join('')}<b aria-current="page">${esc(title(l))}</b></nav>`; };
const head = (l, lead) => `${trail(l)}<header class="head in"><h1>${esc(title(l))}</h1>${lead ? `<p class="lead">${lead}</p>` : ''}</header>`;

function bar() {
  const n = stack.length, l = top_();
  $('#bar').innerHTML = (n > 1 ? `<button class="back" data-do="back" >${ic('back')}<span>${esc(title(stack[n - 2]))}</span></button>` : `<div class="brand">Thimble &amp; Thread <span class="tag">${t('Sample data')}</span></div>`) + '<i></i>'
    + (n === 2 && l.place ? `<button class="sq" data-do="beside:-1" aria-label="${t('Previous place')}" title="[">${ic('back')}</button><button class="sq" data-do="beside:1" aria-label="${t('Next place')}" title="]">${ic('chevron')}</button>` : '')
    + `<button class="sq w" data-do="theme" aria-label="${t('Theme')}: ${light() ? t('Light') : t('Dark')}">${light() ? t('Light') : t('Dark')}</button><button class="sq" data-do="sheet:info" aria-label="${t('About this screen')}">${ic('info')}</button>`;
  $$('#dock button').forEach(b => b.setAttribute('aria-current', b.dataset.k === (l.id === 'menu' ? 'menu' : n === 1 ? 'map' : '')));
}
function dock() { $('#dock').innerHTML = [['map', 'home', 'Map', 'home'], ['menu', 'options', 'Menu', 'menu'], ['search', 'search', 'Search', 'sheet:search'], ['assistant', 'extras', 'Assistant', 'sheet:assistant']].map(d => `<button data-k="${d[0]}" data-do="${d[3]}">${ic(d[1])}<span>${t(d[2])}</span></button>`).join(''); }

/* ── one sheet at a time, over a still, dimmed parent ── */
const SHEETS = {};
const Sheet = {
  on: null, open(id) { this.was = document.activeElement; this.on = id; this.paint(); $('#sheet').classList.add('open'); $('#levels').inert = $('#dock').inert = $('#bar').inert = true; $$('[data-holo]', $('#sheet')).forEach(h => h._holo && h._holo.enter()); ($('[autofocus]', $('#sheet')) || $('.sheet')).focus({ preventScroll: true }); },
  paint() { const b = $('.sheet'); b.innerHTML = `<div style="display:flex;justify-content:flex-end;margin-inline-end:-10px"><button class="sq" data-do="shut" aria-label="${t('Close')}">${ic('close')}</button></div><div class="body">${SHEETS[this.on].html()}</div>`; SHEETS[this.on].ready && SHEETS[this.on].ready(b); },
  close() { if (!this.on) return; $$('[data-holo]', $('#sheet')).forEach(h => h._holo && h._holo.end()); this.on = null; $('#sheet').classList.remove('open'); $('#levels').inert = $('#dock').inert = $('#bar').inert = false; if (this.was && this.was.isConnected) this.was.focus({ preventScroll: true }); }
};
let undo_, tt; function toast(s, undo) { undo_ = undo; $('#toast').innerHTML = `<span role="status">${esc(s)}</span>${undo ? `<button class="btn plain" data-do="undo">${t('Undo')}</button>` : ''}`; $('#toast').classList.add('open'); clearTimeout(tt); tt = setTimeout(() => $('#toast').classList.remove('open'), 6000); }

/* ── the map ── */
const Map_ = {
  x: .5, y: .5, s: 1, sel: 0, list: false, el: null, run: 0,
  tall() { return this.W < 720 || this.W / this.H < 1; },
  spot(p, i) { const tall = this.tall(), r = Math.floor(i / 2); let u = tall ? (i % 2 ? .755 : .245) : p.at[0], v = tall ? .255 + (r + .5) * .149 : p.at[1]; return [root.dir === 'rtl' ? 1 - u : u, v]; },
  mount(el) {
    this.el = $('.world', el); if (!this.el) return; const r = this.el.getBoundingClientRect(); this.W = this.el.clientWidth || r.width; this.H = this.el.clientHeight; this.tiles = $$('.place', this.el); this.hub = $('.hub', this.el); this.lines = $$('line', this.el);
    const box = $('[data-holo]', el); if (box) Holo.mount(box); this.frame();
    if (el._wired) return; el._wired = 1; const pt = new Map(); let sx, sy, moved = false, d0, s0;
    el.addEventListener('pointerdown', e => { if (this.list || e.button) return; pt.set(e.pointerId, [e.clientX, e.clientY]); if (pt.size === 1) { sx = e.clientX; sy = e.clientY; moved = false; } else { d0 = this.gap(pt); s0 = this.s; moved = true; } this.run++; });
    el.addEventListener('pointermove', e => {
      const a = pt.get(e.pointerId); if (!a) return; const dx = e.clientX - a[0], dy = e.clientY - a[1]; if (!moved && Math.hypot(e.clientX - sx, e.clientY - sy) < 8) return;
      if (!moved) { moved = true; try { el.setPointerCapture(e.pointerId); } catch (x) { } } a[0] = e.clientX; a[1] = e.clientY;
      if (pt.size === 2) { this.s = clamp(s0 * this.gap(pt) / d0, 1, 3); } else { const k = this.s > 1.02 ? 1 : .22; this.x -= dx * k / (this.W * this.s); this.y -= dy * k / (this.H * this.s); } this.frame();
    });
    const up = e => { if (!pt.delete(e.pointerId) || pt.size) return; if (!moved) return; el._drag = performance.now(); if (this.s <= 1.02 && e.type === 'pointerup') { const dx = e.clientX - sx, dy = e.clientY - sy; if (Math.max(Math.abs(dx), Math.abs(dy)) > 36) this.step(Math.abs(dx) > Math.abs(dy) ? [-Math.sign(dx), 0] : [0, -Math.sign(dy)]); this.fly(.5, .5, 1); } else this.fly(...this.keep(this.x, this.y, this.s)); };
    el.addEventListener('pointerup', up); el.addEventListener('pointercancel', up);
    el.addEventListener('click', e => { if (performance.now() - (el._drag || -999) < 90) { e.stopPropagation(); e.preventDefault(); } }, true);
    el.addEventListener('wheel', e => { if (this.list) return; e.preventDefault(); this.run++; if (e.ctrlKey) this.s = clamp(this.s * Math.exp(-e.deltaY * .01), 1, 3); else { this.x += e.deltaX / (this.W * this.s); this.y += e.deltaY / (this.H * this.s); } [this.x, this.y, this.s] = this.keep(this.x, this.y, this.s); this.frame(); }, { passive: false });
    el.addEventListener('focusin', e => { const p = e.target.closest('.place'); if (p && e.target.matches(':focus-visible')) this.pick(+p.dataset.i, true); });
  },
  gap(pt) { const [a, b] = [...pt.values()]; return Math.hypot(a[0] - b[0], a[1] - b[1]) || 1; },
  keep(x, y, s) { const h = .5 / s; return [clamp(x, h, 1 - h), clamp(y, h, 1 - h), s]; },
  frame() {
    if (!this.el || !this.tiles.length) return; const { W, H, s } = this, tall = this.tall(), near = s >= 1.9, mid = s >= 1.35, hub = tall ? [.5, .115] : [.5, .5], hx = W / 2 + (hub[0] - this.x) * W * s, hy = H / 2 + (hub[1] - this.y) * H * s;
    const g = Math.min(s, 1.9), w = (tall ? .455 * W : Math.min(.23 * W, 290)) * g, h = (tall ? .138 * H : Math.min(.2 * H, 142)) * g;
    this.tiles.forEach((el, i) => { const p = PLACES[i], [u, v] = this.spot(p, i), k = 1 + p.z * 1.6, X = W / 2 + (u - this.x) * W * s * k + (u - .5) * W * s * (1 - k), Y = H / 2 + (v - this.y) * H * s * k + (v - .5) * H * s * (1 - k), hh = near ? Math.max(h, 176) : h; el.style.cssText = `width:${w}px;height:${hh}px;transform:translate(${X - w / 2}px,${Y - hh / 2}px)`; el.classList.toggle('near', near); el.classList.toggle('mid', mid); el.classList.toggle('sel', i === this.sel); this.lines[i].setAttribute('x1', hx); this.lines[i].setAttribute('y1', hy); this.lines[i].setAttribute('x2', X); this.lines[i].setAttribute('y2', Y); });
    const hw = (tall ? .96 * W : Math.min(.4 * W, 560)) * g, hh = (tall ? .22 : .56) * H * g; this.hub.style.cssText = `width:${hw}px;height:${hh}px;transform:translate(${hx - hw / 2}px,${hy - hh / 2}px)`; this.hub.classList.toggle('tall', tall); this.el.classList.toggle('tall', tall);
    Void.pan((.5 - this.x) * s, (.5 - this.y) * s); const z = $('.zoom', this.el.parentNode); if (z) { $('[data-do="zoom:1"]', z).disabled = s >= 2.99; $('[data-do="zoom:-1"]', z).disabled = $('[data-do="zoom:0"]', z).disabled = s <= 1.001; }
  },
  fly(x, y, s) { const a = [this.x, this.y, this.s], t0 = performance.now(), my = ++this.run; const f = n => { if (my !== this.run) return; const k = calm() ? 1 : clamp((n - t0) / 520, 0, 1), e = 1 - (1 - k) ** 4; this.x = a[0] + (x - a[0]) * e; this.y = a[1] + (y - a[1]) * e; this.s = a[2] + (s - a[2]) * e; this.frame(); if (k < 1) requestAnimationFrame(f); }; f(t0); },
  zoom(d) { const s = d ? clamp(this.s * (d > 0 ? 1.45 : 1 / 1.45), 1, 3) : 1, [u, v] = this.spot(PLACES[this.sel], this.sel); this.fly(...this.keep(d > 0 ? u : this.x, d > 0 ? v : this.y, s < 1.1 ? 1 : s)); },
  pick(i, keep) { this.sel = i; if (this.s > 1.02) { const [u, v] = this.spot(PLACES[i], i); this.fly(...this.keep(u, v, this.s)); } else this.frame(); if (!keep) $('.hit', this.tiles[i]).focus({ preventScroll: true }); },
  step([dx, dy]) { const c = this.spot(PLACES[this.sel], this.sel); let best = -1, b = 9; PLACES.forEach((p, i) => { if (i === this.sel) return; const q = this.spot(p, i), a = (q[0] - c[0]) * dx + (q[1] - c[1]) * dy, o = Math.abs((q[0] - c[0]) * dy) + Math.abs((q[1] - c[1]) * dx); if (a > .04 && a + o * 1.6 < b) { b = a + o * 1.6; best = i; } }); if (best >= 0) this.pick(best); }
};

/* ── what a tap does ── */
const DO = {
  back: () => back(), jump: n => back(+n), home, beside: d => beside(+d), shut: () => Sheet.close(), sheet: id => Sheet.open(id), undo: () => { undo_ && undo_(); $('#toast').classList.remove('open'); },
  theme: () => setPref('theme', light() ? 'dark' : 'light'), menu: () => top_().id === 'menu' && !top_().p.path.length ? back() : open_('menu', { path: [], at: 0 }),
  zoom: d => Map_.zoom(+d), list: () => { Map_.list = !Map_.list; paint(stack[0]); enterHolos(stack[0]); $('.maplist button,.hit', stack[0].el)?.focus(); }, pref: a => { const [k, v] = a.split('='); setPref(k, v === 'true' ? true : v === 'false' ? false : v); }
};
document.addEventListener('click', e => {
  const g = e.target.closest('[data-go]'), d = e.target.closest('[data-do]');
  if (g && (!d || d.contains(g))) { const [id, p] = JSON.parse(g.dataset.go), tile = g.closest('.place'); return open_(id, p, tile || g, g.dataset.place || (tile && stack.length === 1 ? tile.dataset.place : undefined)); }
  if (d) { const i = d.dataset.do.indexOf(':'), k = i < 0 ? d.dataset.do : d.dataset.do.slice(0, i), key = d.dataset.do; if (!DO[k]) return; const inTop = top_().el.contains(d), inSheet = $('#sheet').contains(d); DO[k](i < 0 ? '' : d.dataset.do.slice(i + 1), d); if (!d.isConnected) { const again = $$(`[data-do="${CSS.escape(key)}"]`, inSheet ? $('#sheet') : inTop ? top_().el : document)[0]; again && again.focus({ preventScroll: true }); } }
});
/* keys: every gesture has one */
document.addEventListener('keydown', e => {
  if (e.key === 'Escape') { e.preventDefault(); return Sheet.on ? Sheet.close() : back(); }
  if (e.target.matches('input,select,textarea') || e.metaKey || e.ctrlKey || e.altKey || Sheet.on) return;
  const l = top_(), A = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key];
  if (e.key === '/') { e.preventDefault(); return Sheet.open('search'); } if (e.key === 'm') return DO.menu(); if (e.key === 'h') return home(); if (e.key === '[') return beside(-1); if (e.key === ']') return beside(1);
  if (l.id === 'map' && !Map_.list) { if (A) { e.preventDefault(); return Map_.step(A); } if ('+=-0'.includes(e.key)) return Map_.zoom(e.key === '0' ? 0 : e.key === '-' ? -1 : 1); }
  if (A && SCREENS[l.id].arrows && !e.target.closest('.tabs,.chips')) { e.preventDefault(); SCREENS[l.id].arrows(A, l); }
});
/* swipes on a level: sideways belongs to the calendar's day first, then to the place beside this one */
let tch; addEventListener('touchstart', e => { tch = e.touches.length === 1 && [e.touches[0].clientX, e.touches[0].clientY, e.target]; }, { passive: true });
addEventListener('touchend', e => { if (!tch || Sheet.on || stack.length < 2) return; const dx = e.changedTouches[0].clientX - tch[0], dy = e.changedTouches[0].clientY - tch[1], from = tch[2]; tch = null; if (Math.abs(dx) < 64 || Math.abs(dx) < 1.8 * Math.abs(dy) || !from.closest || from.closest('[data-x],input,canvas')) return; const d = (dx < 0 ? 1 : -1) * (root.dir === 'rtl' ? -1 : 1); const s = SCREENS[top_().id]; if (s.swipe && from.closest('[data-swipe]')) s.swipe(d, top_()); else beside(d); }, { passive: true });
let rz; addEventListener('resize', () => { Void.draw(); cancelAnimationFrame(rz); rz = requestAnimationFrame(() => { paint(stack[0]); if (stack.length === 1) enterHolos(stack[0]); }); });

function start() {
  applyPrefs(); dock(); const m = make('map', {}); stack.push(m); paint(m); settle();
  root.dataset.ready = Math.round(performance.now());                               // usable from here; the pictures come after
  requestAnimationFrame(() => { enterHolos(m); const h = location.hash.slice(1), pl = PLACES.find(p => p.id === h); if (h && h !== 'map') { if (h === 'menu') DO.menu(); else if (pl) open_(...(pl.go || [pl.id, {}]), null, pl.id); else if (SCREENS[h] || h === 'assistant') open_(h, {}); } });
}
