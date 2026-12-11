"use strict";
// ============================== scènes animées : nuage de points 3D, séquences ==============================
const Scenes = {};
function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

// silhouette humaine schématique faite de points colorés (les séquences 8i sont des personnes) ; ce n'est PAS l'une des quatre séquences mesurées
Scenes.cloud = function (canvas, o = {}) {
  const w = o.w, hh = o.h, dpr = 2, N = o.n || 1500, R = rng(o.seed || 11);
  canvas.width = w * dpr; canvas.height = hh * dpr; canvas.style.width = w + "px"; canvas.style.height = hh + "px";
  const g = canvas.getContext("2d");
  const zones = [ // [cx,cy,cz, rx,ry,rz, couleurs, poids]
    [0, 1.66, 0, .14, .16, .13, ["#E8B88A", "#D9A074", "#F0C9A2"], 1.1],
    [0, 1.12, 0, .27, .40, .14, ["#EB6834", "#F08A5D", "#D9552A", "#F4A27C"], 4.2],
    [0, .78, 0, .30, .20, .17, ["#EB6834", "#D9552A", "#F08A5D"], 1.8],
    [-.12, .38, 0, .095, .40, .095, ["#2A78D6", "#4C93E6", "#1F5FB0"], 1.9],
    [.12, .38, 0, .095, .40, .095, ["#2A78D6", "#2467B8", "#4C93E6"], 1.9],
    [-.40, 1.08, 0, .07, .34, .07, ["#E8B88A", "#EB6834"], 1],
    [.40, 1.08, 0, .07, .34, .07, ["#E8B88A", "#EB6834"], 1],
  ];
  const tot = zones.reduce((a, z) => a + z[7] * z[3] * z[4] * z[5], 0), P = [];
  zones.forEach((z) => {
    const n = Math.round(N * (z[7] * z[3] * z[4] * z[5]) / tot);
    for (let i = 0; i < n; i++) { let x, y, zz; do { x = R() * 2 - 1; y = R() * 2 - 1; zz = R() * 2 - 1; } while (x * x + y * y + zz * zz > 1);
      P.push({ x: z[0] + x * z[3], y: z[1] + y * z[4], z: z[2] + zz * z[5], c: z[6][Math.floor(R() * z[6].length)], r: .8 + R() * .9 }); }
  });
  let ang = o.angle || 0.6, raf = 0, last = 0, on = false;
  const S = o.scale || hh / 2.0;
  function draw() {
    g.clearRect(0, 0, canvas.width, canvas.height);
    const ca = Math.cos(ang), sa = Math.sin(ang), cx = canvas.width / 2, cy = canvas.height * .53;
    const Q = P.map((p) => { const x = p.x * ca + p.z * sa, z = -p.x * sa + p.z * ca, k = 1 / (1 - z * .55); return { X: cx + x * k * S * dpr, Y: cy - (p.y - .95) * k * S * dpr, z, k, p }; }).sort((a, b) => a.z - b.z);
    Q.forEach((q) => { g.globalAlpha = .55 + .45 * (q.z + .4) / .8; g.fillStyle = q.p.c; g.beginPath(); g.arc(q.X, q.Y, Math.max(1.6, q.p.r * 2.6 * q.k * dpr * (S / 220)), 0, 6.2832); g.fill(); });
    g.globalAlpha = 1;
  }
  function loop(t) { if (!on) return; if (last && t - last < 28) { raf = requestAnimationFrame(loop); return; } const dt = last ? Math.min(t - last, 60) : 16; last = t; ang += dt * 0.00065; draw(); raf = requestAnimationFrame(loop); }
  draw();
  return { draw, start() { if (on || o.still || RM || document.body.classList.contains("lite")) return; on = true; last = 0; raf = requestAnimationFrame(loop); }, stop() { on = false; cancelAnimationFrame(raf); }, setAngle(a) { ang = a; draw(); } };
};

// applique une classe à des éléments l'un après l'autre
Scenes.chain = function (els, cls, gap, hold) {
  const timers = [];
  els.forEach((e, i) => { timers.push(setTimeout(() => e.classList.add(cls), i * gap)); if (hold) timers.push(setTimeout(() => e.classList.remove(cls), i * gap + hold)); });
  return () => { timers.forEach(clearTimeout); els.forEach((e) => e.classList.remove(cls)); };
};
