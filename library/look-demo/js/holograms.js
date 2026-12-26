/* HOLOGRAMS ─ replaceable plug-ins.
   The Stage, Motion, Interaction and the two first subjects are the approved hologram gallery's own bricks, unchanged save
   where a line below says otherwise: colours follow the theme, charts may have faces, a subject may stay still.
   A screen only holds <div data-holo="name">. Changing the name changes the picture and nothing around it.
   Add one:  Holo.add('name', function (data) { return { points, edges, labels, rest, fit, depth, spin, alt }; });          */
(function () {
'use strict';
function clamp(v, a, b) { return v < a ? a : (v > b ? b : v); }
function c01(v) { return v < 0 ? 0 : (v > 1 ? 1 : v); }
function hexRgb(h, fb) {
  var m = /^#?([0-9a-f]{6})$/i.exec(String(h || '').trim());
  if (!m) return fb;
  var n = parseInt(m[1], 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

/* ════════════════════════════════════════════════════════════════════════
   BRICK 1 · HOLOGRAM STAGE
   Draws a described shape as luminous outlines with depth. It knows no product
   and never moves by itself: it only redraws when asked.
   A shape is: points [[x,y,z]], edges [[from,to,role,fragment]] with role
   0 outline, 1 money total (gold), 2 guide; labels [{at,name,value,money,
   align,stack}]; rest {yaw,pitch}; fit {w,h}; depth; spin; alt.
   stage.view is the viewer's own turn and zoom. stage.frame is an optional
   treatment from a motion brick. With neither, the resting picture is drawn.
   ════════════════════════════════════════════════════════════════════════ */
function createStage(canvas) {
  var ctx = canvas.getContext ? canvas.getContext('2d') : null;
  if (!ctx) throw new Error('no 2D canvas');
  var css = window.getComputedStyle(canvas);
  function token(n, fb) { var v = css.getPropertyValue(n); v = v ? v.trim() : ''; return v || fb; }
  var INK, MUTE, GROUND, GOLD_CSS, GOLD, MIX;
  function readTheme() {
    css = window.getComputedStyle(document.documentElement);
    INK = token('--ink', '#FFFDF7'); MUTE = token('--mute', '#E0DCCE'); GROUND = token('--ground', '#08090a');
    GOLD_CSS = token('--gold', '#FFB01F'); GOLD = hexRgb(GOLD_CSS, [255, 176, 31]);
    MIX = css.colorScheme.indexOf('light') === 0 ? 'source-over' : 'lighter';
    stage.rgb = hexRgb(token('--holo', '#5AB8FF'), [90, 184, 255]);
  }
  var SANS = '-apple-system,BlinkMacSystemFont,"SF Pro Text",Inter,system-ui,sans-serif';
  var SERIF = 'ui-serif,"New York","Iowan Old Style",Georgia,serif';
  var CAM = 5;                       /* camera distance, in shape units */
  var W = 0, H = 0, dpr = 1, raf = 0;
  var cx = 0, cy = 0, S = 1, cyw = 1, syw = 0, cpt = 1, spt = 0, DEP = 1, LW = 1;
  var PX = 0, PY = 0, PN = 0;        /* last projected point: x, y, nearness 0..1 */

  var stage = {
    canvas: canvas, shape: null, rgb: [90, 184, 255],
    view: { yaw: 0, pitch: 0, zoom: 1 },
    frame: null, holdUntil: 0, dead: false, onfail: null
  };

  function proj(x, y, z) {
    var x1 = x * cyw + z * syw, z1 = z * cyw - x * syw;
    var y2 = y * cpt - z1 * spt, z2 = y * spt + z1 * cpt;
    var k = CAM / (CAM - (z2 > CAM - 1.5 ? CAM - 1.5 : z2));
    PX = cx + x1 * S * k;
    PY = cy - y2 * S * k;
    PN = c01((z2 / DEP + 1) / 2);
  }

  /* one luminous line: a wide soft pass, a bloom pass and a crisp core.
     No shadow blur: that is the costly part on a phone. Nearer ends are stronger. */
  function line(ax, ay, an, bx, by, bn, c, alpha, thin) {
    if (!(alpha > 0.004)) return;
    if (!isFinite(ax + ay + bx + by)) return;
    if (Math.abs(ax - bx) + Math.abs(ay - by) < 0.05) return;
    if (alpha > 1) alpha = 1;
    var n = (an + bn) / 2, w = (0.85 + 1.05 * n) * thin * LW;
    var pre = 'rgba(' + c[0] + ',' + c[1] + ',' + c[2] + ',';
    var g = ctx.createLinearGradient(ax, ay, bx, by);
    g.addColorStop(0, pre + (0.24 + 0.76 * an * an).toFixed(3) + ')');
    g.addColorStop(1, pre + (0.24 + 0.76 * bn * bn).toFixed(3) + ')');
    ctx.strokeStyle = g;
    ctx.beginPath();
    ctx.moveTo(ax, ay);
    ctx.lineTo(bx, by);
    if (thin >= 1) {
      ctx.globalAlpha = alpha * 0.09; ctx.lineWidth = w * 6; ctx.stroke();
      ctx.globalAlpha = alpha * 0.26; ctx.lineWidth = w * 2.6; ctx.stroke();
    }
    ctx.globalAlpha = alpha; ctx.lineWidth = w; ctx.stroke();
  }

  /* pale see-through faces, for charts: [[p,p,p,p],role,fragment] */
  function paintFaces(s, f) {
    if (!s.faces) return;
    var k = f && f.seg ? f.face || 0 : 1, i, j, q;
    if (k < 0.01) return;
    for (i = 0; i < s.faces.length; i++) {
      q = s.faces[i]; ctx.beginPath();
      for (j = 0; j < q[0].length; j++) { var p = s.points[q[0][j]]; proj(p[0], p[1], p[2]); if (j) ctx.lineTo(PX, PY); else ctx.moveTo(PX, PY); }
      ctx.closePath();
      var c = q[1] === 1 ? GOLD : stage.rgb;
      ctx.fillStyle = 'rgba(' + c[0] + ',' + c[1] + ',' + c[2] + ',' + (0.13 * k * (stage.lit === undefined || stage.lit === q[2] ? 1.9 : 0.6)).toFixed(3) + ')';
      ctx.fill();
    }
  }

  function paintAll() {
    var s = stage.shape;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, W, H);
    if (!s) return;
    var f = stage.frame, v = stage.view, P = s.points, E = s.edges, L = s.labels;
    var seg = f && f.seg && f.seg.length === E.length * 7 ? f.seg : null;
    var lab = f && f.lab && f.lab.length === L.length ? f.lab : null;
    var yaw = s.rest.yaw + v.yaw + (f ? f.yaw : 0);
    var pitch = clamp(s.rest.pitch + v.pitch + (f ? f.pitch : 0), -1.45, 1.45);
    var zoom = v.zoom * (f ? f.zoom : 1);
    var rgb = stage.rgb, i, o, e, a, b, al, x0, y0, n0;
    cyw = Math.cos(yaw); syw = Math.sin(yaw); cpt = Math.cos(pitch); spt = Math.sin(pitch);
    cx = W / 2; cy = H / 2; DEP = s.depth || 1;
    S = Math.min(W / 2 / s.fit.w, H / 2 / s.fit.h) * zoom;
    LW = clamp(Math.min(W, H) / 300, 1, 1.5);

    ctx.globalCompositeOperation = MIX;
    paintFaces(s, f);
    ctx.lineCap = 'round';
    for (i = 0; i < E.length; i++) {
      e = E[i];
      if (seg) {
        o = i * 7; al = seg[o + 6];
        if (!(al > 0.004)) continue;
        proj(seg[o], seg[o + 1], seg[o + 2]); x0 = PX; y0 = PY; n0 = PN;
        proj(seg[o + 3], seg[o + 4], seg[o + 5]);
      } else {
        a = P[e[0]]; b = P[e[1]]; al = 1;
        proj(a[0], a[1], a[2]); x0 = PX; y0 = PY; n0 = PN;
        proj(b[0], b[1], b[2]);
      }
      if (e[2] === 2) line(x0, y0, n0, PX, PY, PN, rgb, al * 0.55, 0.7);
      else line(x0, y0, n0, PX, PY, PN, e[2] === 1 ? GOLD : rgb, al, 1);
    }
    if (f && f.extraN > 0 && f.extra) {
      for (i = 0; i < f.extraN; i++) {
        o = i * 7;
        proj(f.extra[o], f.extra[o + 1], f.extra[o + 2]); x0 = PX; y0 = PY; n0 = PN;
        proj(f.extra[o + 3], f.extra[o + 4], f.extra[o + 5]);
        line(x0, y0, n0, PX, PY, PN, rgb, f.extra[o + 6], 1);
      }
    }

    /* labels: the exact figures, upright, kept inside the picture */
    ctx.globalAlpha = 1;
    ctx.globalCompositeOperation = 'source-over';
    var fs = clamp(Math.round(Math.min(W, H) / 40), 12, 16), ms = Math.round(fs * 1.45);
    var fName = '500 ' + fs + 'px ' + SANS, fMoney = ms + 'px ' + SERIF;
    ctx.textBaseline = 'middle'; ctx.textAlign = 'left'; ctx.lineJoin = 'round';
    ctx.lineWidth = 3; ctx.strokeStyle = GROUND;
    for (i = 0; i < L.length; i++) {
      var q = L[i];
      al = lab ? lab[i] : 1;
      if (!(al > 0.01)) continue;
      proj(q.at[0], q.at[1], q.at[2]);
      if (!isFinite(PX + PY)) continue;
      var x = PX, y = PY, near = PN;
      var name = q.name ? String(q.name) : '', value = String(q.value);
      var vf = q.money ? fMoney : fName, vs = q.money ? ms : fs;
      ctx.font = fName; var wn = name ? ctx.measureText(name).width : 0;
      ctx.font = vf; var wv = ctx.measureText(value).width;
      var gap = name ? fs * 0.5 : 0;
      var tw = q.stack ? Math.max(wn, wv) : wn + gap + wv;
      /* t: +1 the text hangs to the right of its anchor, -1 to the left, 0 centred on it */
      var t = q.align === 'side' ? clamp((x - cx) / 36, -1, 1) : 0;
      var left = clamp(x + 8 * t - tw * (1 - t) / 2, 6, Math.max(6, W - 6 - tw));
      y = clamp(y, 14, Math.max(14, H - 14));
      var xn = left, xv = left + wn + gap, yn = y, yv = y;
      if (q.stack) {
        xn = left + (tw - wn) * (1 - t) / 2; xv = left + (tw - wv) * (1 - t) / 2;
        yn = y - vs * 0.6; yv = y + fs * 0.6;
      }
      ctx.globalAlpha = c01(al) * (0.66 + 0.34 * near);
      if (name) {
        ctx.font = fName;
        ctx.strokeText(name, xn, yn);
        ctx.fillStyle = MUTE; ctx.fillText(name, xn, yn);
      }
      ctx.font = vf;
      ctx.strokeText(value, xv, yv);
      ctx.fillStyle = q.money ? GOLD_CSS : INK; ctx.fillText(value, xv, yv);
    }
    ctx.globalAlpha = 1;
  }

  function draw() {
    raf = 0;
    if (stage.dead || W < 2 || H < 2) return;
    try { paintAll(); }
    catch (err) { stage.dead = true; if (stage.onfail) stage.onfail(err); }
  }

  stage.invalidate = function () { if (!raf && !stage.dead) raf = window.requestAnimationFrame(draw); };
  stage.drawNow = function () { if (raf) window.cancelAnimationFrame(raf); draw(); };
  stage.setShape = function (s) {
    stage.shape = s; stage.frame = null;
    stage.view.yaw = 0; stage.view.pitch = 0; stage.view.zoom = 1;
    canvas.setAttribute('aria-label', s.alt || 'Picture');
    stage.invalidate();
  };
  stage.setColour = function (rgb) { stage.rgb = rgb; stage.invalidate(); };
  stage.resize = function () {
    var r = canvas.getBoundingClientRect(), w = Math.round(r.width), h = Math.round(r.height);
    if (w < 2 || h < 2) return;
    var d = Math.min(window.devicePixelRatio || 1, 3);
    if (w !== W || h !== H || d !== dpr) {
      W = w; H = h; dpr = d;
      canvas.width = Math.round(w * d); canvas.height = Math.round(h * d);
    }
    stage.drawNow();
  };
  stage.retheme = function () { readTheme(); stage.invalidate(); };
  readTheme();
  return stage;
}

/* ════════════════════════════════════════════════════════════════════════
   BRICK 2 · MOTION
   Plays the named entrance, then rotation and camera movement, and the exit,
   on any Stage. It hands the Stage a treatment each tick and nothing else.
   Without this brick the Stage is simply still.
   The exit is the chosen entrance run backwards, faster.
   ════════════════════════════════════════════════════════════════════════ */
function createMotion(stage) {
  var EXIT_S = 0.55, XCAP = 24, TAU = Math.PI * 2;
  var raf = 0, last = 0, phase = 'off', name = 'scan', p = 0, idleT = 0, pending = null;
  var base = { yaw: 0, pitch: 0, zoom: 1 }, cam = { yaw: 0, pitch: 0, zoom: 1 };
  var frame = { yaw: 0, pitch: 0, zoom: 1, seg: null, lab: null, extra: new Float32Array(XCAP * 7), extraN: 0 };
  var P = [], E = [], L = [], seg = null, lab = null;
  var gOf = [], gN = 0, gc = null, gr = null, yMin = 0, yMax = 0, rMax = 1;
  var TX = 0, TY = 0, TZ = 0;

  function rnd(n) { var x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); }
  function ease(t) { return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; }
  function out3(t) { var u = 1 - t; return 1 - u * u * u; }

  /* read the shape now on the Stage and size the buffers for it */
  function bind() {
    var s = stage.shape, i, g, a, b, r, key, map = {}, cnt;
    P = s.points; E = s.edges; L = s.labels;
    seg = new Float32Array(E.length * 7); lab = new Float32Array(L.length);
    yMin = Infinity; yMax = -Infinity; rMax = 0.1;
    for (i = 0; i < P.length; i++) {
      a = P[i];
      if (a[1] < yMin) yMin = a[1];
      if (a[1] > yMax) yMax = a[1];
      r = Math.sqrt(a[0] * a[0] + a[2] * a[2]);
      if (r > rMax) rMax = r;
    }
    gOf = []; gN = 0;
    for (i = 0; i < E.length; i++) {
      key = E[i][3] == null ? 'e' + i : 'g' + E[i][3];
      if (map[key] === undefined) map[key] = gN++;
      gOf[i] = map[key];
    }
    gc = new Float32Array(gN * 3); cnt = new Float32Array(gN); gr = new Float32Array(gN * 4);
    for (i = 0; i < E.length; i++) {
      g = gOf[i]; a = P[E[i][0]]; b = P[E[i][1]];
      gc[g * 3] += a[0] + b[0]; gc[g * 3 + 1] += a[1] + b[1]; gc[g * 3 + 2] += a[2] + b[2];
      cnt[g] += 2;
    }
    for (g = 0; g < gN; g++) {
      gc[g * 3] /= cnt[g]; gc[g * 3 + 1] /= cnt[g]; gc[g * 3 + 2] /= cnt[g];
      gr[g * 4] = rnd(g * 4 + 1); gr[g * 4 + 1] = rnd(g * 4 + 2); gr[g * 4 + 2] = rnd(g * 4 + 3); gr[g * 4 + 3] = rnd(g * 4 + 4);
    }
  }

  function put(i, ax, ay, az, bx, by, bz, al) {
    var o = i * 7;
    seg[o] = ax; seg[o + 1] = ay; seg[o + 2] = az; seg[o + 3] = bx; seg[o + 4] = by; seg[o + 5] = bz; seg[o + 6] = al;
  }
  function whole(i, al) { var a = P[E[i][0]], b = P[E[i][1]]; put(i, a[0], a[1], a[2], b[0], b[1], b[2], al); }
  function extra(ax, ay, az, bx, by, bz, al) {
    if (frame.extraN >= XCAP) return;
    var o = frame.extraN * 7, X = frame.extra;
    X[o] = ax; X[o + 1] = ay; X[o + 2] = az; X[o + 3] = bx; X[o + 4] = by; X[o + 5] = bz; X[o + 6] = al;
    frame.extraN++;
  }
  /* where a point of fragment g floats when it is k (1 far, 0 home) from its place */
  function fly(pt, g, k, pp) {
    var c = g * 3, r = g * 4, phi = gr[r] * TAU, mag = (0.9 + 0.8 * gr[r + 1]) * k;
    var ry = (gr[r + 3] - 0.5) * 3.2 * k, rz = (gr[r + 1] - 0.5) * 2.2 * k;
    var vx = pt[0] - gc[c], vy = pt[1] - gc[c + 1], vz = pt[2] - gc[c + 2];
    var x1 = vx * Math.cos(ry) + vz * Math.sin(ry), z1 = vz * Math.cos(ry) - vx * Math.sin(ry);
    var x2 = x1 * Math.cos(rz) - vy * Math.sin(rz), y2 = x1 * Math.sin(rz) + vy * Math.cos(rz);
    TX = gc[c] + x2 + Math.cos(phi) * mag;
    TY = gc[c + 1] + y2 + ((gr[r + 2] - 0.5) * 1.5 + 0.08 * Math.sin(pp * 11 + phi)) * k;
    TZ = gc[c + 2] + z1 + Math.sin(phi) * mag * 0.7;
  }

  /* the four entrances. Each writes the picture at progress pp: 0 nothing, 1 complete. */
  var entrances = {

    /* holographic scan and materialisation: a ring of light rises; what it has passed appears, faint then solid */
    scan: { secs: 2.0, at: function (pp) {
      var e = ease(c01(pp / 0.86)), y0 = yMin - 0.06, ys = y0 + (yMax + 0.5 - y0) * e;
      var i, j, a, b, lo, hi, al, t, r, a1, a2;
      for (i = 0; i < E.length; i++) {
        a = P[E[i][0]]; b = P[E[i][1]];
        if (a[1] <= b[1]) { lo = a; hi = b; } else { lo = b; hi = a; }
        if (ys <= lo[1]) { put(i, a[0], a[1], a[2], a[0], a[1], a[2], 0); continue; }
        al = c01(0.3 + 0.7 * (ys - lo[1]) / 0.5);
        if (ys >= hi[1]) put(i, a[0], a[1], a[2], b[0], b[1], b[2], al);
        else {
          t = (ys - lo[1]) / (hi[1] - lo[1]);
          put(i, lo[0], lo[1], lo[2], lo[0] + (hi[0] - lo[0]) * t, ys, lo[2] + (hi[2] - lo[2]) * t, al);
        }
      }
      for (i = 0; i < L.length; i++) lab[i] = c01((ys - L[i].at[1]) / 0.3);
      al = c01((yMax + 0.5 - ys) / 0.4) * c01(pp / 0.06);
      if (al > 0.01) {
        r = rMax * 1.12;
        for (j = 0; j < XCAP; j++) {
          a1 = j / XCAP * TAU; a2 = (j + 1) / XCAP * TAU;
          extra(Math.cos(a1) * r, ys, Math.sin(a1) * r, Math.cos(a2) * r, ys, Math.sin(a2) * r, al);
        }
      }
      cam.zoom = 0.95 + 0.05 * e; cam.yaw = -0.22 * (1 - e);
    } },

    /* progressive line drawing: each line is drawn in turn, in the order the shape lists them */
    draw: { secs: 2.4, at: function (pp) {
      var n = E.length, w = 0.2, q = c01(pp / 0.84), i, a, b, t, u, s0;
      for (i = 0; i < n; i++) {
        a = P[E[i][0]]; b = P[E[i][1]];
        s0 = n > 1 ? (1 - w) * i / (n - 1) : 0;
        t = c01((q - s0) / w); t = t * t * (3 - 2 * t);
        if (t <= 0) { put(i, a[0], a[1], a[2], a[0], a[1], a[2], 0); continue; }
        put(i, a[0], a[1], a[2], a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t, 1);
        if (t < 1) {                 /* a brighter tip where the line is being drawn */
          u = t > 0.14 ? t - 0.14 : 0;
          extra(a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u,
                a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t, 1);
        }
      }
      for (i = 0; i < L.length; i++) lab[i] = c01((pp - 0.8) / 0.2);
    } },

    /* spatial zoom-and-orbit: the whole picture arrives from far off while the camera swings round it */
    orbit: { secs: 2.3, at: function (pp) {
      var e = out3(pp), al = c01(pp / 0.22), i;
      for (i = 0; i < E.length; i++) whole(i, al);
      for (i = 0; i < L.length; i++) lab[i] = c01((pp - 0.72) / 0.28);
      cam.zoom = 0.1 + 0.9 * e; cam.yaw = -2.8 * (1 - e); cam.pitch = 0.5 * (1 - e);
    } },

    /* assembly from floating geometric fragments: the shape's fragments drift, then fly home one after another */
    assemble: { secs: 2.6, at: function (pp) {
      var st = 0.42, fade = c01(pp / 0.12), ee = out3(pp), i, g, q, e, k, al, o, a, b;
      for (i = 0; i < E.length; i++) {
        g = gOf[i]; a = P[E[i][0]]; b = P[E[i][1]];
        q = c01((pp - st * (gN > 1 ? g / (gN - 1) : 0)) / (1 - st));
        e = ease(q); k = 1 - e;
        al = fade * (0.4 + 0.6 * e);
        if (k <= 0) { put(i, a[0], a[1], a[2], b[0], b[1], b[2], al); continue; }
        o = i * 7;
        fly(a, g, k, pp); seg[o] = TX; seg[o + 1] = TY; seg[o + 2] = TZ;
        fly(b, g, k, pp); seg[o + 3] = TX; seg[o + 4] = TY; seg[o + 5] = TZ;
        seg[o + 6] = al;
      }
      for (i = 0; i < L.length; i++) lab[i] = c01((pp - 0.8) / 0.2);
      cam.yaw = -0.5 * (1 - ee); cam.pitch = 0.12 * (1 - ee);
    } }
  };

  /* write the treatment for where we are and ask the Stage to redraw */
  function pose() {
    if (phase === 'idle' && stage.shape.spin === 'still') { stage.frame = null; phase = 'off'; stage.invalidate(); return; }
    if (phase === 'idle') {
      /* rotation (a full turn, or a sway if the shape asks for one) and a slow camera drift */
      frame.seg = null; frame.lab = null; frame.extraN = 0;
      frame.yaw = stage.shape.spin === 'sway' ? 0.25 * Math.sin(idleT * 0.5) : idleT * 0.24;
      frame.pitch = 0.06 * Math.sin(idleT * 0.31);
      frame.zoom = 1 + 0.02 * Math.sin(idleT * 0.23);
    } else {
      cam.yaw = 0; cam.pitch = 0; cam.zoom = 1; frame.extraN = 0;
      entrances[name].at(p);
      frame.seg = seg; frame.lab = lab; frame.face = p * p;
      frame.yaw = base.yaw + cam.yaw; frame.pitch = base.pitch + cam.pitch; frame.zoom = base.zoom * cam.zoom;
    }
    stage.frame = frame;
    stage.invalidate();
  }

  /* the exit has finished: let the host swap what is shown, then come in */
  function turn() {
    var sw = pending && pending.swap;
    if (pending && entrances[pending.name]) name = pending.name;
    pending = null;
    if (sw) sw();
    bind();
    p = 0; phase = 'enter';
    base.yaw = 0; base.pitch = 0; base.zoom = 1;
  }

  function tick(now) {
    raf = 0;
    if (phase === 'off' || stage.dead || !stage.shape) return;
    if (!last) last = now;
    var dt = clamp((now - last) / 1000, 0, 0.05);
    last = now;
    try {
      if (phase === 'exit') { p -= dt / EXIT_S; if (p <= 0) turn(); }
      else if (phase === 'enter') { p += dt / entrances[name].secs; if (p >= 1) { p = 1; phase = 'idle'; idleT = 0; } }
      else if (now > stage.holdUntil) idleT += dt;      /* rotation waits while someone holds the picture */
      pose();
    } catch (err) {
      phase = 'off'; stage.dead = true;
      if (stage.onfail) stage.onfail(err);
      return;
    }
    raf = window.requestAnimationFrame(tick);
  }
  function run() { if (!raf) { last = 0; raf = window.requestAnimationFrame(tick); } }

  return {
    names: Object.keys(entrances),
    /* come in from nothing */
    enter: function (nm) {
      if (entrances[nm]) name = nm;
      pending = null; bind();
      p = 0; phase = 'enter';
      base.yaw = 0; base.pitch = 0; base.zoom = 1;
      pose(); run();
    },
    /* leave, let the host swap the shape if it wants to, then come in with the named entrance */
    leaveThen: function (nm, swap) {
      if (!entrances[nm]) nm = name;
      pending = { name: nm, swap: swap || (pending && pending.swap) || null };
      if (phase === 'idle' || phase === 'off') {
        if (phase === 'idle') { base.yaw = frame.yaw; base.pitch = frame.pitch; base.zoom = frame.zoom; }
        else { base.yaw = 0; base.pitch = 0; base.zoom = 1; }
        bind(); name = nm; p = 1; phase = 'exit'; pose();
      } else if (phase === 'enter') {
        phase = 'exit';
      }
      run();
    },
    /* back to stillness: the Stage shows its resting picture */
    stop: function () {
      if (raf) window.cancelAnimationFrame(raf);
      raf = 0;
      var sw = pending && pending.swap;
      pending = null; phase = 'off';
      stage.frame = null;
      if (sw) sw();
      stage.invalidate();
    }
  };
}

/* ════════════════════════════════════════════════════════════════════════
   BRICK 3 · INTERACTION
   Rotate, pinch and zoom on any Stage, each with a tap twin (the tool buttons)
   and a keyboard twin. It changes the viewer's view and no figure.
   Without this brick nothing is lost: the Stage is simply not turned by hand.
   ════════════════════════════════════════════════════════════════════════ */
function createInteraction(stage, tools) {
  var el = stage.canvas, on = false, pts = {}, n = 0, d0 = 0, z0 = 1;
  var KEYS = { ArrowLeft: 'left', ArrowRight: 'right', ArrowUp: 'up', ArrowDown: 'down', '+': 'in', '=': 'in', '-': 'out', '_': 'out', '0': 'reset', Home: 'reset' };

  function hold(ms) { stage.holdUntil = window.performance.now() + ms; }
  function changed() {
    var v = stage.view;
    v.pitch = clamp(v.pitch, -1.2, 1.2);
    v.zoom = clamp(v.zoom, 0.5, 3);
    stage.invalidate();
  }
  function spread() {
    var k = Object.keys(pts);
    if (k.length < 2) return 0;
    return Math.sqrt(Math.pow(pts[k[0]].x - pts[k[1]].x, 2) + Math.pow(pts[k[0]].y - pts[k[1]].y, 2));
  }
  function down(e) {
    if (e.pointerType === 'mouse' && e.button !== 0) return;
    pts[e.pointerId] = { x: e.clientX, y: e.clientY };
    n = Object.keys(pts).length;
    try { el.setPointerCapture(e.pointerId); } catch (err) { /* capture is a help, not a need */ }
    if (n === 2) { d0 = spread(); z0 = stage.view.zoom; }
    stage.holdUntil = Infinity;
  }
  function move(e) {
    var q = pts[e.pointerId];
    if (!q) return;
    var dx = e.clientX - q.x, dy = e.clientY - q.y;
    q.x = e.clientX; q.y = e.clientY;
    if (n === 1) { stage.view.yaw += dx * 0.01; stage.view.pitch += dy * 0.01; }
    else if (n === 2 && d0 > 0) { stage.view.zoom = z0 * spread() / d0; }
    changed();
  }
  function up(e) {
    if (!pts[e.pointerId]) return;
    delete pts[e.pointerId];
    n = Object.keys(pts).length;
    d0 = 0;
    if (n === 0) hold(1500);
  }
  function wheel(e) {
    e.preventDefault();
    var d = e.deltaY * (e.deltaMode === 1 ? 16 : 1);
    stage.view.zoom *= Math.exp(-d * (e.ctrlKey ? 0.01 : 0.0015));
    hold(1500); changed();
  }
  function act(a) {
    var v = stage.view;
    if (a === 'left') v.yaw -= 0.2;
    else if (a === 'right') v.yaw += 0.2;
    else if (a === 'up') v.pitch -= 0.15;
    else if (a === 'down') v.pitch += 0.15;
    else if (a === 'in') v.zoom *= 1.2;
    else if (a === 'out') v.zoom /= 1.2;
    else if (a === 'reset') { v.yaw = 0; v.pitch = 0; v.zoom = 1; }
    else return false;
    hold(1500); changed();
    return true;
  }
  function key(e) {
    if (e.altKey || e.ctrlKey || e.metaKey) return;
    var a = KEYS[e.key];
    if (a && act(a)) e.preventDefault();
  }
  function tap(e) {
    var b = e.target && e.target.closest ? e.target.closest('[data-act]') : null;
    if (b) act(b.getAttribute('data-act'));
  }
  function noGesture(e) { e.preventDefault(); }

  function listen(add) {
    var f = add ? 'addEventListener' : 'removeEventListener';
    el[f]('pointerdown', down);
    el[f]('pointermove', move);
    el[f]('pointerup', up);
    el[f]('pointercancel', up);
    el[f]('lostpointercapture', up);
    el[f]('keydown', key);
    el[f]('gesturestart', noGesture);
    el[f]('gesturechange', noGesture);
    if (add) el.addEventListener('wheel', wheel, { passive: false });
    else el.removeEventListener('wheel', wheel);
    if (tools) tools[f]('click', tap);
  }

  return {
    enable: function () {
      if (on) return;
      on = true;
      el.style.touchAction = 'none'; el.style.cursor = 'grab';
      el.setAttribute('tabindex', '0');
      listen(true);
      if (tools) tools.hidden = false;
    },
    /* off: the hand lets go and the picture returns to its resting view */
    disable: function () {
      on = false; pts = {}; n = 0; d0 = 0;
      listen(false);
      el.style.touchAction = ''; el.style.cursor = '';
      el.removeAttribute('tabindex');
      if (tools) tools.hidden = true;
      stage.holdUntil = 0;
      stage.view.yaw = 0; stage.view.pitch = 0; stage.view.zoom = 1;
      stage.invalidate();
    }
  };
}

/* ════════════════════════════════════════════════════════════════════════
   BRICK 4 · SUBJECT ADAPTERS
   The only product-aware part. Each turns one subject's figures into a shape.
   They lay figures out as geometry; they do not price, store or approve anything.
   ════════════════════════════════════════════════════════════════════════ */
function altText(d) {
  var parts = d.rows.map(function (r) { return r.name + ' ' + r.text; });
  if (d.total) parts.push(d.total.name + ' ' + d.total.text);
  return d.title + ': ' + parts.join(', ') + '.';
}

/* a cut stone, drawn to its three measurements */
function objectAdapter(d) {
  var by = {}, P = [], E = [], i, a, gi, gp;
  d.rows.forEach(function (r) { by[r.key] = r; });
  var girdle = by.girdle, table = by.table, depth = by.depth;
  if (!girdle || !table || !depth || !(girdle.amount > 0)) throw new Error('object figures missing');
  var u = 2 / girdle.amount;                 /* the girdle is 2 units across */
  var rt = table.amount * u / 2, h = depth.amount * u;
  var yT = h / 2, yG = yT - h * 0.275, yB = -h / 2;
  for (i = 0; i < 8; i++) { a = i * Math.PI / 4; P.push([rt * Math.cos(a), yT, rt * Math.sin(a)]); }                /* 0..7 table */
  for (i = 0; i < 8; i++) { a = i * Math.PI / 4 + Math.PI / 8; P.push([Math.cos(a), yG, Math.sin(a)]); }            /* 8..15 girdle */
  P.push([0, yB, 0]);        /* 16 the point */
  P.push([0.93, yG, 0]);     /* 17 leader start */
  P.push([1.2, yG, 0]);      /* 18 leader end */
  P.push([0, yT, 0]);        /* 19 table centre */
  for (i = 0; i < 8; i++) E.push([i, (i + 1) % 8, 0, 0]);                         /* fragment 0: the table */
  for (i = 0; i < 8; i++) {                                                       /* fragments 1..8: crown triangles */
    gi = 8 + i; gp = 8 + (i + 7) % 8;
    E.push([i, gi, 0, 1 + i]); E.push([gi, gp, 0, 1 + i]); E.push([gp, i, 0, 1 + i]);
  }
  for (i = 0; i < 8; i++) E.push([8 + i, 16, 0, 9 + (i >> 1)]);                   /* fragments 9..12: pavilion pairs */
  E.push([0, 4, 2, 0]);        /* guide: across the table */
  E.push([19, 16, 2, 13]);     /* guide: the depth */
  E.push([17, 18, 2, 1]);      /* guide: leader to the girdle figure */
  return {
    points: P, edges: E,
    labels: [
      { at: [0, yT + 0.2, 0], name: table.name, value: table.text, align: 'c' },
      { at: [1.24, yG, 0], name: girdle.name, value: girdle.text, align: 'side', stack: true },
      { at: [0, yB - 0.2, 0], name: depth.name, value: depth.text, align: 'c' }
    ],
    rest: { yaw: 0.3, pitch: 0.42 }, fit: { w: 1.7, h: 1.1 }, depth: 1.0, spin: 'turn',
    alt: altText(d)
  };
}

/* what makes up a price: one stack, each part as tall as its share, a gold line the height of the total */
function priceAdapter(d) {
  if (!d.total || !(d.total.amount > 0) || !d.rows.length) throw new Error('price figures missing');
  var hw = 0.34, HT = 1.6, y = -HT / 2, P = [], E = [], L = [], mids = [], n = d.rows.length, k, c, top, b0, x;
  function ring(yy) { P.push([-hw, yy, hw], [hw, yy, hw], [hw, yy, -hw], [-hw, yy, -hw]); }
  ring(y);
  for (c = 0; c < 4; c++) E.push([c, (c + 1) % 4, 0, 0]);
  for (k = 0; k < n; k++) {
    top = y + HT * d.rows[k].amount / d.total.amount;
    ring(top);
    for (c = 0; c < 4; c++) E.push([4 * k + c, 4 * (k + 1) + c, 0, k]);
    for (c = 0; c < 4; c++) E.push([4 * (k + 1) + c, 4 * (k + 1) + (c + 1) % 4, 0, k]);
    mids.push((y + top) / 2);
    y = top;
  }
  for (k = 0; k < n; k++) {
    b0 = P.length;
    P.push([hw, mids[k], 0], [hw + 0.2, mids[k], 0]);
    E.push([b0, b0 + 1, 2, k]);
    L.push({ at: [hw + 0.24, mids[k], 0], name: d.rows[k].name, value: d.rows[k].text, align: 'side' });
  }
  /* the money total: the only gold in the picture */
  x = -(hw + 0.32); b0 = P.length;
  P.push([x, -HT / 2, 0], [x, HT / 2, 0], [x - 0.06, -HT / 2, 0], [x + 0.06, -HT / 2, 0], [x - 0.06, HT / 2, 0], [x + 0.06, HT / 2, 0]);
  E.push([b0, b0 + 1, 1, n], [b0 + 2, b0 + 3, 1, n], [b0 + 4, b0 + 5, 1, n]);
  L.push({ at: [x - 0.06, 0, 0], name: d.total.name, value: d.total.text, money: true, align: 'side', stack: true });
  return {
    points: P, edges: E, labels: L,
    rest: { yaw: -0.3, pitch: 0.24 }, fit: { w: 1.3, h: 1.1 }, depth: 0.7, spin: 'sway',
    alt: altText(d)
  };
}
/* ── new subjects ─────────────────────────────────────────────────────── */
/* rings joined by uprights: anything a lathe could turn */
function lathe(profile, sides, o) {
  var P = [], E = [], n = profile.length, i, j, a;
  for (i = 0; i < n; i++) for (j = 0; j < sides; j++) {
    a = j / sides * Math.PI * 2;
    P.push([Math.cos(a) * profile[i][1], profile[i][0], Math.sin(a) * (profile[i][2] === undefined ? profile[i][1] : profile[i][2])]);
  }
  for (i = 0; i < n; i++) for (j = 0; j < sides; j++) {
    E.push([i * sides + j, i * sides + (j + 1) % sides, profile[i][3] || 0, i]);
    if (i < n - 1 && (j % (o.every || 1) === 0)) E.push([i * sides + j, (i + 1) * sides + j, 0, i]);
  }
  return { points: P, edges: E, labels: [], rest: { yaw: 0.5, pitch: 0.2 }, fit: o.fit, depth: 0.8, spin: 'turn', alt: o.alt };
}
function dressForm() {
  var s = lathe([[1.02, .07], [.94, .1], [.86, .12], [.8, .3, .17], [.7, .43, .22], [.52, .42, .27], [.36, .44, .31], [.16, .34, .23], [0, .29, .2], [-.18, .37, .25], [-.36, .46, .31], [-.52, .48, .32], [-.62, .47, .31]], 18,
    { every: 2, fit: { w: .95, h: 1.22 }, alt: 'A tailor’s dress form, drawn in light.' }), b = s.points.length;
  s.points.push([0, -.62, 0], [0, -1.06, 0], [.34, -1.14, 0], [-.17, -1.14, .3], [-.17, -1.14, -.3]);
  s.edges.push([b, b + 1, 0, 13], [b + 1, b + 2, 0, 13], [b + 1, b + 3, 0, 13], [b + 1, b + 4, 0, 13]);
  return s;
}
function spool() {
  var y, p = [[.8, .5], [.68, .5], [.66, .3]];
  for (y = .56; y > -.6; y -= .1) p.push([y, .4, .4, y > .5 ? 0 : 2]);
  p.push([-.66, .3], [-.68, .5], [-.8, .5]);
  return lathe(p, 20, { every: 4, fit: { w: .95, h: 1.05 }, alt: 'A spool of thread, drawn in light.' });
}
/* a listening ball: rings at three angles */
function listening() {
  var P = [], E = [], k, j, a, b, r;
  for (k = 0; k < 9; k++) for (j = 0; j < 36; j++) {
    a = j / 36 * Math.PI * 2; b = k / 9 * Math.PI; r = .92 + .09 * Math.sin(a * 5 + k * 1.3);
    P.push([Math.cos(a) * Math.cos(b) * r, Math.sin(a) * r, Math.cos(a) * Math.sin(b) * r]);
    E.push([k * 36 + j, k * 36 + (j + 1) % 36, k % 3 ? 2 : 0, k]);
  }
  return { points: P, edges: E, labels: [], rest: { yaw: 0, pitch: .3 }, fit: { w: 1.1, h: 1.1 }, depth: 1, spin: 'turn', alt: 'The assistant’s sign: a ball of moving light.' };
}
/* bars in space: rows × columns, with the positions a tap steps through */
function bars(d) {
  var P = [], E = [], F = [], L = [], n = d.cols.length, m = d.rows.length, max = 0, H = 1.15, i, k, b, x, z, h, w = .115, y = -.55, sx = 2 / n, sz = .42;
  d.values.forEach(function (r) { r.forEach(function (v) { max = Math.max(max, v); }); });
  for (k = 0; k < m; k++) for (i = 0; i < n; i++) {
    x = -1 + sx * (i + .5); z = (k - (m - 1) / 2) * sz; h = H * d.values[k][i] / max; b = P.length;
    [[-1, -1], [1, -1], [1, 1], [-1, 1]].forEach(function (c) { P.push([x + c[0] * w, y, z + c[1] * w]); });
    [[-1, -1], [1, -1], [1, 1], [-1, 1]].forEach(function (c) { P.push([x + c[0] * w, y + h, z + c[1] * w]); });
    for (var c = 0; c < 4; c++) { E.push([b + c, b + 4 + c, 0, k * n + i], [b + 4 + c, b + 4 + (c + 1) % 4, 0, k * n + i], [b + c, b + (c + 1) % 4, 2, k * n + i]); F.push([[b + c, b + (c + 1) % 4, b + 4 + (c + 1) % 4, b + 4 + c], 0, k]); }
    F.push([[b + 4, b + 5, b + 6, b + 7], 0, k]);
  }
  for (i = 0; i < n; i++) L.push({ at: [-1 + sx * (i + .5), y - .13, (m / 2) * sz], name: d.cols[i], value: '' });
  for (k = 0; k < m; k++) L.push({ at: [1.08, y + .02, (k - (m - 1) / 2) * sz], name: d.rows[k], value: '', align: 'side' });
  return { points: P, edges: E, faces: F, labels: L, rest: { yaw: -.5, pitch: .42 }, fit: { w: 1.55, h: 1.02 }, depth: 1.4, spin: 'still',
    stops: [{ yaw: 0, pitch: 0, zoom: 1 }, { yaw: .5, pitch: -.32, zoom: 1.06 }, { yaw: 1.72, pitch: -.24, zoom: 1.02 }, { yaw: .5, pitch: .92, zoom: 1 }], alt: d.alt };
}

/* ── the plug-in socket ───────────────────────────────────────────────── */
var kinds = { 'dress-form': dressForm, 'spool': spool, 'listening': listening, 'cut-stone': objectAdapter, 'price-stack': priceAdapter, 'bars': bars };
var live = [];
function still() { return document.documentElement.dataset.motion === 'off'; }
function mount(box, data) {
  var name = box.dataset.holo;
  if (box._holo) box._holo.end();
  box.textContent = '';
  if (!kinds[name]) return null;                     /* no such plug-in: the screen carries on without it */
  var cv = document.createElement('canvas'), stage, motion, hand = null, stop = 0, tw = 0;
  cv.setAttribute('role', 'img'); cv.style.cssText = 'width:100%;height:100%;display:block'; box.appendChild(cv);
  try { stage = createStage(cv); stage.setShape(kinds[name](data)); } catch (e) { box.textContent = ''; return null; }
  stage.onfail = function () { box.textContent = ''; };
  motion = createMotion(stage); stage.resize();
  var ro = new ResizeObserver(function () { stage.resize(); }); ro.observe(cv);
  var me = {
    stage: stage,
    enter: function (how) { if (still()) motion.stop(); else motion.enter(how || box.dataset.enter || 'scan'); },
    pause: function () { motion.stop(); },
    retheme: function () { stage.retheme(); if (still()) motion.stop(); },
    /* a tap steps to the next set position */
    next: function () { return me.to(stop + 1); },
    to: function (i) {
      var q = stage.shape.stops; if (!q) return 0;
      stop = (i + q.length) % q.length;
      var v = stage.view, f = { yaw: v.yaw, pitch: v.pitch, zoom: v.zoom }, t = q[stop], t0 = performance.now(), my = ++tw;
      (function step(now) {
        if (my !== tw) return;
        var k = still() ? 1 : c01((now - t0) / 720); k = 1 - Math.pow(1 - k, 4);
        ['yaw', 'pitch', 'zoom'].forEach(function (a) { v[a] = f[a] + (t[a] - f[a]) * k; }); stage.invalidate();
        if (k < 1) requestAnimationFrame(step);
      })(t0);
      return stop;
    },
    hand: function (on, tools) { if (on) { hand = hand || createInteraction(stage, tools); hand.enable(); } else if (hand) { hand.disable(); me.to(0); } },
    end: function () { motion.stop(); stage.dead = true; ro.disconnect(); live = live.filter(function (l) { return l !== me; }); box._holo = null; }
  };
  live.push(me); box._holo = me; return me;
}
window.Holo = { add: function (n, f) { kinds[n] = f; }, names: function () { return Object.keys(kinds); }, mount: mount, each: function (f) { live.slice().forEach(f); } };
})();
