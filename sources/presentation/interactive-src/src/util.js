"use strict";
// ============================== utilitaires partagés ==============================
const NB = " ";
const fr = (v, d = 1) => (v < 0 && Math.abs(v) >= Math.pow(10, -d) / 2 ? "−" : "") + Math.abs(v).toFixed(d).replace(".", ",");
const frs = (v, d = 1) => (v > 0 ? "+" : "") + fr(v, d);
const frEffet = (v) => frs(Math.abs(v) < .005 ? 0 : v, 2);
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const ease = (t) => 1 - Math.pow(1 - t, 3);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
function h(html) { const t = document.createElement("template"); t.innerHTML = html.trim(); return t.content.firstElementChild; }
const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/"/g, "&quot;").replace(/</g, "&lt;");
const tipA = (html) => `data-tip="${esc(html)}"`;
const scale = (d0, d1, r0, r1) => { const k = (r1 - r0) / (d1 - d0); return (v) => r0 + (v - d0) * k; };
const mean = (a) => a.reduce((x, y) => x + y, 0) / a.length;
