// Movies in a Minute: Interstellar (v2) additions, all original designs:
//  - hat 'space_helmet' (an open glass bubble), hand prop 'watch'
//  - FX2.card      a cream paper card with handwritten text that pops in (the illustrated-history Shorts style)
//  - FX2.dustfall  dust grains falling under gravity and air drag, pulled sideways into stripes on the floor
//  - FX2.fallbook  a book sliding off a shelf: tips, falls under gravity, bounces and settles
//  - FX2.ark       a big cylinder ship lifting off under thrust: a = (T/m - g), smoke puffs left behind
//  - FX2.fuel      a fuel bar draining to red
//  - FX2.spinfall  a tiny figure in a spacesuit tumbling toward a point (into the black hole), shrinking with distance
(function () {
  const ink = '#1d1719';
  Object.assign(HATS, {
    space_helmet(g, R) {                     // a glass bubble with a collar ring; the face stays visible
      g.beginPath(); g.ellipse(0, R * 0.12, R * 1.42, R * 1.36, 0, 0, 7); g.fillStyle = 'rgba(190,220,255,0.16)'; g.fill(); g.lineWidth = 7; g.strokeStyle = ink; g.stroke();
      g.beginPath(); g.ellipse(-R * 0.55, -R * 0.55, R * 0.36, R * 0.16, -0.7, 0, 7); g.fillStyle = 'rgba(255,255,255,0.55)'; g.fill();
      g.beginPath(); g.arc(0, R * 0.12, R * 1.25, 0.35 * Math.PI, 0.55 * Math.PI); g.lineWidth = 5; g.strokeStyle = 'rgba(255,255,255,0.5)'; g.stroke();
    },
  });
  const baseProp = window.drawHandProp;
  window.drawHandProp = function (g, prop, hands, t, st) {
    if (prop !== 'watch') return baseProp(g, prop, hands, t, st);
    const [hx, hy] = hands[1];
    g.save(); g.translate(hx, hy - 6);
    g.fillStyle = '#4a3a2a'; g.fillRect(-7, -34, 14, 68); g.lineWidth = 3; g.strokeStyle = ink; g.strokeRect(-7, -34, 14, 68);
    g.beginPath(); g.arc(0, 0, 21, 0, 7); g.fillStyle = '#d8b860'; g.fill(); g.lineWidth = 4; g.stroke();
    g.beginPath(); g.arc(0, 0, 15, 0, 7); g.fillStyle = '#fbf6e8'; g.fill();
    const a = Math.floor(t) * Math.PI / 30; g.beginPath(); g.moveTo(0, 0); g.lineTo(Math.sin(a) * 13, -Math.cos(a) * 13); g.lineWidth = 2; g.strokeStyle = '#c03020'; g.stroke();
    g.beginPath(); g.moveTo(0, 0); g.lineTo(0, -9); g.moveTo(0, 0); g.lineTo(7, 2); g.lineWidth = 3; g.strokeStyle = ink; g.stroke();
    g.restore();
  };
  const pop = (t, t0, d) => (typeof popScale === 'function' ? popScale(t, t0, d) : Math.min(1, Math.max(0, (t - t0) / d)));
  const C = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));

  FX2.card = function (g, fx, s, t) {          // {text, sub, x, y, rot, size, dur|untilAt}
    const end = fx.until ?? (fx.t0 + (fx.dur || 2.2)); if (t < fx.t0 || t > end + 0.25) return;
    const k = pop(t, fx.t0, 0.32); if (!k) return; const out = C((end + 0.25 - t) / 0.25);
    const sz = fx.size || 92, lines = String(fx.text).split('|');
    g.save(); g.globalAlpha = out; g.translate((fx.x ?? 0.5) * W, (fx.y ?? 0.2) * H); g.scale(k, k); g.rotate(fx.rot ?? -0.035);
    g.font = `${sz}px Hand`; const wTxt = Math.max(...lines.map(l => g.measureText(l).width)); let subW = 0;
    if (fx.sub) { g.font = `${Math.round(sz * 0.5)}px Hand`; subW = g.measureText(fx.sub).width; }
    const w = Math.max(wTxt, subW) + sz * 0.9, h = sz * (lines.length * 1.05 + 0.55) + (fx.sub ? sz * 0.62 : 0);
    g.fillStyle = 'rgba(0,0,0,0.28)'; g.fillRect(-w / 2 + 10, -h / 2 + 12, w, h);
    g.fillStyle = '#f6efd9'; g.fillRect(-w / 2, -h / 2, w, h); g.lineWidth = 6; g.strokeStyle = ink; g.strokeRect(-w / 2, -h / 2, w, h);
    g.fillStyle = 'rgba(160,120,60,0.10)'; for (let i = 0; i < 6; i++) g.fillRect(-w / 2, -h / 2 + (i + 0.5) * h / 6, w, 2);
    g.fillStyle = '#d9cfae'; g.fillRect(-26, -h / 2 - 16, 52, 30);   // a strip of tape
    g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = fx.col || '#1d1719'; g.font = `${sz}px Hand`;
    lines.forEach((l, i) => g.fillText(l, 0, -h / 2 + sz * (0.78 + i * 1.05)));
    if (fx.sub) { g.font = `${Math.round(sz * 0.5)}px Hand`; g.fillStyle = '#6a5a48'; g.fillText(fx.sub, 0, h / 2 - sz * 0.48); }
    g.restore();
  };

  // dust: each grain falls from rest at height y0 with gravity g and linear drag (terminal speed vt),
  // while a sideways pull draws it toward its stripe (an overdamped spring). Screen units: 1 m = fx.ppm px.
  FX2.dustfall = function (g, fx, s, t) {
    const u0 = t - fx.t0; if (u0 < 0) return;
    const N = fx.n || 260, ppm = fx.ppm || 420, G = 9.81, vt = fx.vt || 0.6, kx = fx.kx || 3.0;
    const x0 = (fx.x0 ?? 0.1) * W, x1 = (fx.x1 ?? 0.9) * W, yTop = (fx.yTop ?? 0.05) * H, yFloor = (fx.yFloor ?? 0.86) * H;
    const stripes = fx.stripes || [0.2, 0.28, 0.42, 0.5, 0.66, 0.8];
    const k = G / vt;                                       // drag rate so that the terminal speed is vt
    g.save();
    for (let i = 0; i < N; i++) {
      const h1 = hash(i * 1.37 + 3), h2 = hash(i * 2.91 + 7), h3 = hash(i * 5.13 + 1);
      const born = h3 * (fx.spread || 1.6); const u = u0 - born; if (u < 0) continue;
      const fall = (yFloor - yTop) * (0.25 + 0.75 * h2) / ppm;            // metres to fall
      const y = vt * u - vt * vt / G * (1 - Math.exp(-k * u));          // distance fallen with linear drag
      const landed = y >= fall; const yy = Math.min(y, fall);
      const sx = x0 + (x1 - x0) * h1, target = x0 + (x1 - x0) * stripes[Math.floor(h2 * 997) % stripes.length] + (hash(i * 9.7) - 0.5) * 16;
      let tl = u; if (landed) { // time of landing by bisection on the drag law
        let a = 0, b = u; for (let it = 0; it < 18; it++) { const m = (a + b) / 2; (vt * m - vt * vt / G * (1 - Math.exp(-k * m)) < fall) ? a = m : b = m; } tl = a; }
      const x = target + (sx - target) * Math.exp(-kx * tl);
      const py = yFloor - (fall * ppm) + yy * ppm;
      g.globalAlpha = landed ? 0.95 : 0.8; g.fillStyle = landed ? '#7a5a34' : '#c8a070';
      g.beginPath(); g.arc(x, landed ? yFloor - hash(i * 3.3) * 6 : py, landed ? 3.2 : 2.4, 0, 7); g.fill();
    }
    g.restore();
  };

  // a book on a shelf edge: pushed out it slides, tips over the edge, falls (y = g t^2 / 2), bounces once (e = 0.3) and lies flat
  FX2.fallbook = function (g, fx, s, t) {
    const u = t - fx.t0, ppm = fx.ppm || 520, x = (fx.x ?? 0.3) * W, y0 = (fx.y ?? 0.4) * H, yF = (fx.yFloor ?? 0.88) * H, col = fx.col || '#a83a2a';
    const bw = 34, bh = 118; let px = x, py = y0, rot = 0;
    if (u > 0) {
      const slide = Math.min(u, 0.25), tip = C((u - 0.15) / 0.25);
      px = x + (fx.dir || 1) * (slide * 120 + tip * 30); rot = (fx.dir || 1) * tip * Math.PI / 2;
      const uf = Math.max(0, u - 0.3), drop = (yF - y0) / ppm, tf = Math.sqrt(2 * drop / 9.81);
      if (uf < tf) py = y0 + 0.5 * 9.81 * uf * uf * ppm;
      else { const v = 9.81 * tf * 0.3, ub = uf - tf, hb = Math.max(0, v * ub - 0.5 * 9.81 * ub * ub); py = yF - hb * ppm; rot = (fx.dir || 1) * (Math.PI / 2 + Math.min(ub, 0.3) * 0.6); }
      px += (fx.dir || 1) * Math.min(uf, 0.6) * 80;
    }
    g.save(); g.translate(px, py); g.rotate(rot);
    g.fillStyle = col; g.fillRect(-bw / 2, -bh, bw, bh); g.lineWidth = 4; g.strokeStyle = ink; g.strokeRect(-bw / 2, -bh, bw, bh);
    g.fillStyle = '#f0d890'; g.fillRect(-bw / 2 + 4, -bh * 0.8, bw - 8, 8); g.fillRect(-bw / 2 + 4, -bh * 0.25, bw - 8, 8);
    g.restore();
  };

  FX2.ark = function (g, fx, s, t) {           // {x, y (base on the ground), scale, thrust (in g), dur}
    const u = t - fx.t0; if (u < -0.1) return; const sc = fx.scale || 1, a = ((fx.thrust || 1.6) - 1) * 9.81, ppm = (fx.ppm || 9) * sc;
    const rise = u > 0 ? 0.5 * a * u * u * ppm : 0, x = (fx.x ?? 0.5) * W, y = (fx.y ?? 0.8) * H - rise;
    for (let k = 0; k < 18; k++) {                   // smoke left behind where the ship was
      const tk = k * 0.12; if (tk > u) break; const yk = (fx.y ?? 0.8) * H - 0.5 * a * tk * tk * ppm, age = u - tk, r = (40 + age * 70) * sc;
      g.beginPath(); g.arc(x + Math.sin(k * 2.3) * 30 * sc, yk + 60 * sc, r, 0, 7); g.fillStyle = `rgba(235,225,215,${Math.max(0, 0.55 - age * 0.12)})`; g.fill();
    }
    g.save(); g.translate(x, y); g.scale(sc, sc);
    if (u > 0) { const fl = 140 + Math.sin(t * 40) * 18; const gr = g.createLinearGradient(0, 0, 0, fl); gr.addColorStop(0, '#fff6c8'); gr.addColorStop(0.4, '#ffb040'); gr.addColorStop(1, 'rgba(255,90,20,0)');
      g.beginPath(); g.moveTo(-70, 0); g.quadraticCurveTo(0, fl * 1.4, 70, 0); g.closePath(); g.fillStyle = gr; g.fill(); }
    const w = 180, h = 420; const gr = g.createLinearGradient(-w / 2, 0, w / 2, 0); gr.addColorStop(0, '#d9d7d0'); gr.addColorStop(0.4, '#f4f2ec'); gr.addColorStop(1, '#9e9b94');
    g.beginPath(); g.roundRect(-w / 2, -h, w, h, 30); g.fillStyle = gr; g.fill(); g.lineWidth = 7; g.strokeStyle = ink; g.stroke();
    for (let r = 0; r < 7; r++) for (let c = 0; c < 4; c++) { if (hash(r * 7 + c) < 0.35) continue; g.fillStyle = hash(r * 3 + c * 5) < 0.6 ? '#ffd27a' : '#3a4a6a'; g.fillRect(-w / 2 + 24 + c * 36, -h + 40 + r * 52, 20, 26); }
    for (const yy of [-h * 0.2, -h * 0.55, -h * 0.85]) { g.fillStyle = '#8a877f'; g.fillRect(-w / 2, yy, w, 12); }
    g.beginPath(); g.moveTo(-w / 2 + 20, -h); g.lineTo(0, -h - 80); g.lineTo(w / 2 - 20, -h); g.closePath(); g.fillStyle = '#c9c6bf'; g.fill(); g.lineWidth = 6; g.stroke();
    g.restore();
  };

  FX2.cardcount = function (g, fx, s, t) {     // a paper card whose number counts up on keys: {keys:[{at,n}], prefix, suffix, sub}
    const K = fx.keys || []; let n = K.length ? K[0].n : 0;
    for (let i = 0; i < K.length; i++) { if (t >= K[i].t) n = K[i].n; else { if (i) { const u = C((t - K[i - 1].t) / (K[i].t - K[i - 1].t)); n = Math.round(K[i - 1].n + (K[i].n - K[i - 1].n) * u * u * (3 - 2 * u)); } break; } }
    FX2.card(g, Object.assign({}, fx, { text: (fx.prefix || '') + n + (fx.suffix || '') }), s, t);
  };

  // the giant wave: a solitary wave of height A coming in at c = sqrt(g (h + A)); its screen height grows as 1/distance
  FX2.bigwave = function (g, fx, s, t) {        // {yH (horizon), d0 (m), A (m), h (m), until}
    const u = t - fx.t0; if (u < 0 || (fx.until && t > fx.until)) return;
    const A = fx.A || 120, h = fx.h || 30, c = Math.sqrt(9.81 * (h + A)), d = Math.max(25, (fx.d0 || 400) - c * u);
    const yH = (fx.yH ?? 0.44) * H, f = fx.f || 1500, top = yH - f * A / d, sway = Math.sin(t * 2) * 6;
    const gr = g.createLinearGradient(0, top, 0, yH + 40); gr.addColorStop(0, '#2f8a96'); gr.addColorStop(0.5, '#1d5f70'); gr.addColorStop(1, '#174a5a');
    g.beginPath(); g.moveTo(-40, yH + 60); g.lineTo(-40, top + 40);
    for (let x = -40; x <= W + 40; x += 40) g.lineTo(x, top + 22 * Math.sin(x * 0.012 + t * 1.5) + sway);
    g.lineTo(W + 40, yH + 60); g.closePath(); g.fillStyle = gr; g.fill(); g.lineWidth = 6; g.strokeStyle = ink; g.stroke();
    for (let k = 0; k < 9; k++) { g.beginPath(); g.moveTo(-40, top + (k + 1) * (yH - top) / 10); g.quadraticCurveTo(W / 2, top + (k + 1.4) * (yH - top) / 10, W + 40, top + (k + 1) * (yH - top) / 10); g.lineWidth = 3; g.strokeStyle = 'rgba(160,230,235,0.25)'; g.stroke(); }
    for (let x = -20; x <= W + 40; x += 46) { const y = top + 22 * Math.sin(x * 0.012 + t * 1.5) + sway; g.beginPath(); g.arc(x, y - 6, 26 + 8 * hash(x), Math.PI, 0); g.fillStyle = '#f2f8f8'; g.fill(); g.lineWidth = 4; g.strokeStyle = ink; g.stroke(); }
  };

  FX2.fuel = function (g, fx, s, t) {          // {x, y, from, to, dur}
    if (t < fx.t0 || (fx.until && t > fx.until)) return; const k = pop(t, fx.t0, 0.3); const v = (fx.from ?? 0.4) + ((fx.to ?? 0.08) - (fx.from ?? 0.4)) * C((t - fx.t0 - 0.3) / (fx.dur || 1.4));
    g.save(); g.translate((fx.x ?? 0.5) * W, (fx.y ?? 0.2) * H); g.scale(k, k); g.rotate(-0.03);
    const w = 520, h = 84; g.fillStyle = '#f6efd9'; g.fillRect(-w / 2 - 20, -h / 2 - 70, w + 40, h + 100); g.lineWidth = 6; g.strokeStyle = ink; g.strokeRect(-w / 2 - 20, -h / 2 - 70, w + 40, h + 100);
    g.font = '64px Hand'; g.textAlign = 'center'; g.fillStyle = ink; g.fillText('FUEL', 0, -h / 2 - 18);
    g.fillStyle = '#e8e0c8'; g.fillRect(-w / 2, -h / 2 + 10, w, h - 20); const red = v < 0.2, blink = red && Math.sin(t * 18) > 0;
    g.fillStyle = red ? (blink ? '#ff5a3a' : '#c8301c') : '#3ab070'; g.fillRect(-w / 2, -h / 2 + 10, w * v, h - 20); g.lineWidth = 5; g.strokeRect(-w / 2, -h / 2 + 10, w, h - 20);
    g.restore();
  };

  FX2.spinfall = function (g, fx, s, t) {      // a tiny tumbling figure falling toward (tx, ty): the screen distance shrinks like 1/(1+z)
    const u = t - fx.t0, d = fx.dur || 3; if (u < 0) return; const p = C(u / d), e = p * p * (3 - 2 * p);
    const x = ((fx.x ?? 0.3) + ((fx.tx ?? 0.5) - (fx.x ?? 0.3)) * e) * W, y = ((fx.y ?? 0.7) + ((fx.ty ?? 0.45) - (fx.y ?? 0.7)) * e) * H, sc = (fx.scale || 0.5) / (1 + 5 * e);
    if (sc < 0.01) return; g.save(); g.translate(x, y); g.rotate(u * 2.4); g.scale(sc, sc);
    if (window.drawCharacterRC && CAST()[fx.cast]) drawCharacterRC(g, CAST()[fx.cast], { x: 0, y: 150, scale: 1, t, mood: 'scared', action: 'float', blink: 0 });
    g.restore();
  };
})();
