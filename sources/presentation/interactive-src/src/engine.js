"use strict";
// ============================== moteur de la présentation ==============================
const Q = new URLSearchParams(location.search);
const PV = Q.has("preview");                          // aperçu : état instantané, sans interface (utilisé par la vue présentateur)
const NOFX = Q.has("fx") && Q.get("fx") === "0";
const RM = matchMedia("(prefers-reduced-motion: reduce)").matches;
const $ = (id) => document.getElementById(id);
const stage = $("stage");
if (PV) document.body.classList.add("pv");

// les six points demandés par l'enseignant, dans l'ordre
const CHAPS = [
  { n: 1, icon: "help", court: "1 PROBLÈME", nom: "Problématique et hypothèse", q: "Où va l’énergie de V-PCC, et peut-on la réduire ?", chip: "1 · Problématique et hypothèse" },
  { n: 2, icon: "book", court: "2 ÉTAT & BASE", nom: "État de l’art et baseline", q: "Que sait-on, et par rapport à quoi compare-t-on ?", chip: "2 · État de l’art et baseline" },
  { n: 3, icon: "bolt", court: "3 CONTRIBUTION", nom: "Contribution et justification", q: "Qu’apportons-nous, et pourquoi ?", chip: "3 · Contribution et justification" },
  { n: 4, icon: "repeat", court: "4 PROTOCOLE", nom: "Protocole et reproductibilité", q: "Comment avons-nous mesuré, et peut-on le refaire ?", chip: "4 · Protocole et reproductibilité" },
  { n: 5, icon: "chart", court: "5 RÉSULTATS", nom: "Résultats et interprétation", q: "Que trouve-t-on, avec quels compromis ?", chip: "5 · Résultats et interprétation" },
  { n: 6, icon: "flag", court: "6 CONCLUSION", nom: "Conclusion et limites", q: "Que retenir, et où s’arrêtent nos résultats ?", chip: "6 · Conclusion et limites" },
];
const LAST_A = 4;                                      // couleur des cartons de point : points 1 à 4 violet, 5 et 6 turquoise
const FIRST_M = SPECS.findIndex((s) => s.id === "protocole");   // première diapositive de Mohamed (diapo 10) : le point 4 est partagé
const NMAIN = SPECS.filter((s) => !s.annex).length;    // les diapositives de secours (annexes) viennent après les références
const posTxt = (i) => (i < NMAIN ? `${i + 1}/${NMAIN}` : `A${i - NMAIN + 1}/${SPECS.length - NMAIN}`);

// ---------- compteurs ----------
function runCount(el, instant) {
  const to = +el.dataset.to, from = +(el.dataset.from || 0), dec = +(el.dataset.dec || 0), dur = +(el.dataset.dur || 1300);
  const pre = el.dataset.pre || "", suf = el.dataset.suf || "";
  const put = (v) => { el.textContent = pre + fr(v, dec) + suf; };
  cancelAnimationFrame(el._raf);
  if (instant || RM || PV) { put(to); return; }
  const t0 = performance.now() + (+(el.dataset.delay || 0));
  const tick = (t) => { const k = clamp((t - t0) / dur, 0, 1); put(from + (to - from) * ease(k)); if (k < 1) el._raf = requestAnimationFrame(tick); };
  put(from); el._raf = requestAnimationFrame(tick);
}
function resetCount(el) { cancelAnimationFrame(el._raf); const dec = +(el.dataset.dec || 0); el.textContent = (el.dataset.pre || "") + fr(+(el.dataset.from || 0), dec) + (el.dataset.suf || ""); }

// ---------- info-bulle ----------
const tip = $("tip");
function tipMove(e) {
  const t = e.target.closest && e.target.closest("[data-tip]");
  if (!t || PV) { tip.classList.remove("on"); return; }
  const sc = stage.getBoundingClientRect(), k = sc.width / 1920;
  tip.innerHTML = t.dataset.tip;
  let x = (e.clientX - sc.left) / k + 26, y = (e.clientY - sc.top) / k + 26;
  const w = tip.offsetWidth, hh = tip.offsetHeight;
  if (x + w > 1880) x = (e.clientX - sc.left) / k - w - 26;
  if (y + hh > 1040) y = (e.clientY - sc.top) / k - hh - 26;
  tip.style.left = x + "px"; tip.style.top = y + "px"; tip.classList.add("on");
}
stage.addEventListener("pointermove", tipMove);
stage.addEventListener("pointerleave", () => tip.classList.remove("on"));

// ---------- construction des diapositives ----------
const NOTES = window.NOTES;
const slideEls = [];
const ctx = { D: window.DECK_DATA, N: NOTES, h, fr, frs, NB, PV, RM, CHAPS, clamp, ease, sleep };
function build() {
  SPECS.forEach((s, i) => {
    const el = document.createElement("section");
    el.className = "slide"; el.id = "s" + i; el.dataset.i = i;
    const title = s.title ? `<h1>${s.title.split("\n").map((l) => `<span class="ln"><span>${l}</span></span>`).join("")}</h1>` : "";
    el.innerHTML = title + (typeof s.html === "function" ? s.html(ctx) : s.html || "");
    stage.insertBefore(el, $("splash"));
    slideEls.push(el);
    s.el = el; s.nsteps = (s.steps || []).length;
    const nt = NOTES.slides[s.id] || {};
    s.speaker = nt.speaker || ""; s.sec = nt.sec || 0;
    const cue = s.nsteps ? "\n▶ CLICS : " + s.steps.map((l, k) => `${k + 1}) ${l}`).join(" · ") : "";
    s.notes = `[${Math.floor(s.sec / 60)}:${String(s.sec % 60).padStart(2, "0")}] (${s.speaker}) ${nt.text || ""}${cue}` + (s.id === "questions" ? "\n" + NOTES.qr : "");
    s.chapter = s.ch ? CHAPS[s.ch - 1] : null;
  });
  // progression dans chaque chapitre
  CHAPS.forEach((c) => { c.slides = SPECS.map((s, i) => (s.ch === c.n ? i : -1)).filter((i) => i >= 0); });
  SPECS.forEach((s) => { if (s.init) s.init(s.el, ctx); });
}

// ---------- repères persistants ----------
const mesh = $("mesh").children;
function meshPos(i) {
  const a = i * 0.62;
  return [[-320 + 118 * i + 60 * Math.sin(a), -380 + 90 * Math.cos(a * 1.3)], [1250 - 80 * i + 70 * Math.cos(a), 560 + 110 * Math.sin(a)], [380 + 50 * i, 520 - 70 * Math.sin(a * 1.1)]];
}
function chrome(i, st, first) {
  const s = SPECS[i], c = s.chapter;
  document.body.classList.toggle("t2", i >= FIRST_M);
  document.body.classList.toggle("cov", s.id === "cover");
  const p = meshPos(i); [...mesh].forEach((m, k) => { m.style.setProperty("--x", p[k][0] + "px"); m.style.setProperty("--y", p[k][1] + "px"); m.style.setProperty("--k", k === 1 ? 1.1 : 1); });
  // pastille du chapitre
  const txt = s.chip || (c ? c.chip : "");
  const tx = $("chipTx");
  if (tx.dataset.v !== txt) {
    tx.dataset.v = txt;
    const nw = document.createElement("span"); nw.textContent = txt;
    if (first || PV) { tx.replaceChildren(nw); } else {
      const olds = [...tx.children];                       // tous les anciens textes (il peut y en avoir deux si les changements se suivent)
      nw.style.transform = "translateY(110%)"; tx.appendChild(nw); void nw.offsetWidth;
      nw.style.transform = "none"; olds.forEach((o) => { o.style.transform = "translateY(-110%)"; o.style.opacity = 0; });
      setTimeout(() => { [...tx.children].forEach((x) => { if (x !== tx.lastElementChild) x.remove(); }); }, 600);   // seul le plus récent reste
    }
  }
  $("chip").style.opacity = txt ? 1 : 0;
  // orateur
  const who = i < FIRST_M ? "A" : (s.id === "references" || s.annex ? "" : "M");
  const wn = $("who"), nm = who === "A" ? "Abdelaali" : who === "M" ? "Mohamed" : "";
  const old = wn.dataset.v;
  if (old !== who) { wn.dataset.v = who; $("whoName").textContent = nm; $("whoAv").textContent = who; wn.style.opacity = who ? 1 : 0; if (!first && who) { wn.classList.add("sw"); setTimeout(() => wn.classList.remove("sw"), 700); } }
  // frise : un segment par chapitre, rempli selon la progression
  const segs = $("track").children;
  CHAPS.forEach((ch, k) => {
    const seg = segs[k]; let f = 0;
    if (c) { if (ch.n < c.n) f = 1; else if (ch.n === c.n) { const idx = ch.slides.indexOf(i); f = (idx + (s.nsteps ? st / s.nsteps : 1)) / ch.slides.length; } }
    else if (s.id === "references" || s.annex) f = 1;
    seg.querySelector("i").style.width = (f * 100).toFixed(1) + "%";
    seg.classList.toggle("on", !!c && ch.n === c.n);
  });
  $("num").innerHTML = i < NMAIN ? `<b>${String(i + 1).padStart(2, "0")}</b>` : `<b>A${i - NMAIN + 1}</b>`;
  $("tot").textContent = "/ " + (i < NMAIN ? NMAIN : SPECS.length - NMAIN);
}

// ---------- états ----------
function setStep(i, st, instant) {
  const s = SPECS[i], el = s.el;
  if (instant) el.classList.add("nofx");
  el.querySelectorAll(".fx").forEach((e) => {
    const need = +(e.dataset.s || 0) <= st;
    e.classList.toggle("in", need);
  });
  el.querySelectorAll(".cnt").forEach((e) => {
    const need = +(e.dataset.s || 0) <= st;
    if (need && !e._on) { e._on = true; runCount(e, instant); } else if (!need && e._on) { e._on = false; resetCount(e); }
  });
  if (s.onStep) s.onStep(el, st, { instant, ctx, dir: 0 });
  if (instant) { void el.offsetWidth; requestAnimationFrame(() => requestAnimationFrame(() => el.classList.remove("nofx"))); }
}
let cur = -1, step = 0, lock = 0, splashOn = !NOFX && !RM, splashTimer = null, splashVis = null, tok = 0;
// Le grand écran de transition doit TOUJOURS disparaître : par un minuteur (même si le navigateur suspend les animations CSS,
// par exemple quand l'autre fenêtre a le focus), et dès qu'on appuie sur une touche ou qu'on clique.
function hideSplash(now) {
  const sp = $("splash"); clearTimeout(splashTimer);
  sp.style.setProperty("--sy", "0%"); sp.classList.remove("on");
  clearTimeout(splashVis); splashVis = setTimeout(() => { sp.style.visibility = "hidden"; }, now ? 0 : 900);
}

function showSlide(i, st, dir, direct) {
  i = clamp(i, 0, SPECS.length - 1);
  const my = ++tok;                                    // un changement de diapositive plus récent annule un changement différé
  const s = SPECS[i], el = s.el, prevI = cur, prev = cur >= 0 && cur !== i ? SPECS[cur] : null;
  const instant = direct || PV || dir <= 0 || !prev;
  const doSwitch = () => {
    slideEls.forEach((e, k) => { if (k !== i && (!prev || e !== prev.el)) e.classList.remove("active", "act", "out", "pre"); });
    if (prev) { prev.el.classList.remove("active", "act"); if (!instant) { prev.el.style.setProperty("--to", dir >= 0 ? "-90px" : "90px"); prev.el.classList.add("out"); } if (prev.onLeave) prev.onLeave(prev.el); }
    el.classList.remove("out");
    el.classList.toggle("nofx", instant);
    if (!instant) { el.style.setProperty("--from", dir >= 0 ? "90px" : "-90px"); el.classList.add("pre"); void el.offsetWidth; el.classList.remove("pre"); }
    el.classList.add("active", "act");
    if (s.onEnter) s.onEnter(el, { instant, ctx });
    cur = i; step = st;
    if (instant) { setStep(i, st, true); } else { el.querySelectorAll(".fx").forEach((e) => e.classList.remove("in")); el.querySelectorAll(".cnt").forEach((e) => { e._on = false; resetCount(e); }); setTimeout(() => { if (cur === i) setStep(i, step, false); }, 260); }
    chrome(i, st, prevI < 0);
    if (prev && !instant) setTimeout(() => { if (cur !== prevI) { prev.el.classList.add("nofx"); prev.el.classList.remove("out"); void prev.el.offsetWidth; prev.el.classList.remove("nofx"); } }, 950);
    ui();
  };
  const chNew = s.chapter && prev && (!prev.chapter || prev.chapter.n !== s.chapter.n);
  const relay = s.id === "protocole" && prev && prev.id === "materiel";          // passage de parole : Abdelaali -> Mohamed (diapo 10)
  if (dir > 0 && (chNew || relay) && splashOn && !instant) {
    const sp = $("splash"), c = s.chapter;
    sp.style.setProperty("--sy", "96%"); sp.style.setProperty("--sx", "50%");
    if (relay) {
      sp.style.setProperty("--sc", "#0F766E");
      sp.querySelector(".n").textContent = "M"; sp.querySelector(".i").innerHTML = ico("repeat", 132, "#fff", 1.5); sp.querySelector(".k").textContent = "Passage de parole"; sp.querySelector(".q").textContent = "Mohamed prend la parole";
    } else {
      sp.style.setProperty("--sc", c.n > LAST_A ? "#0F766E" : "#4F46E5");
      sp.querySelector(".n").textContent = String(c.n); sp.querySelector(".i").innerHTML = ico(c.icon, 132, "#fff", 1.5); sp.querySelector(".k").textContent = "Point " + c.n + " sur 6 · " + c.nom; sp.querySelector(".q").textContent = c.q;
    }
    lock = performance.now() + (relay ? 500 : 700);
    clearTimeout(splashVis); sp.style.visibility = ""; sp.classList.add("on");
    clearTimeout(splashTimer);
    setTimeout(() => { if (my === tok) doSwitch(); }, relay ? 450 : 620);
    splashTimer = setTimeout(() => hideSplash(false), relay ? 900 : 1250);      // passage de parole : écran plus court
  } else { if ($("splash").classList.contains("on")) hideSplash(true); doSwitch(); }
}
function next() {
  if (performance.now() < lock) return;
  if ($("splash").classList.contains("on")) hideSplash(true);
  const s = SPECS[cur];
  if (step < s.nsteps) { step++; setStep(cur, step, false); chrome(cur, step, false); ui(); }
  else if (cur < SPECS.length - 1) showSlide(cur + 1, 0, 1);
}
function prev() {
  if (performance.now() < lock) return;
  if ($("splash").classList.contains("on")) hideSplash(true);
  if (step > 0) { step--; setStep(cur, step, false); chrome(cur, step, false); ui(); }
  else if (cur > 0) showSlide(cur - 1, SPECS[cur - 1].nsteps, -1);
}
function gotoSlide(n, st = 0) { showSlide(clamp(n - 1, 0, SPECS.length - 1), st, 0, true); }

// ---------- interface, notes, présentateur ----------
let pres = null;
function ui() {
  const s = SPECS[cur];
  document.title = `${posTxt(cur)} · Où va l’énergie dans V-PCC ?`;
  $("bPos").textContent = posTxt(cur) + (s.nsteps ? ` · ${step}/${s.nsteps}` : "");
  $("notes").textContent = s.notes;
  if (!PV) { try { history.replaceState(null, "", "#" + (cur + 1) + (step ? "." + step : "")); } catch (e) { location.hash = (cur + 1) + (step ? "." + step : ""); } }
  if (pres && !pres.closed) presUpd();
}
const mmss = (t) => Math.floor(t / 60) + ":" + String(Math.floor(t % 60)).padStart(2, "0");
const PCSS = `*{box-sizing:border-box}body{margin:0;font:18px/1.5 "Segoe UI",system-ui,sans-serif;background:#0b1020;color:#eef1ff;display:grid;grid-template-columns:1fr 520px;grid-template-rows:auto 1fr;height:100vh}
header{grid-column:1/3;display:flex;gap:18px;align-items:center;padding:12px 20px;background:#141b36;font-size:17px;flex-wrap:wrap}header b{font-size:22px;font-variant-numeric:tabular-nums}.sp{margin-left:auto}
button{font:inherit;color:#fff;background:#2a3566;border:0;border-radius:8px;padding:7px 14px;cursor:pointer}button:hover{background:#3a4a8f}
main{padding:18px 24px;overflow:auto}aside{padding:16px;background:#10162e;overflow:auto;display:flex;flex-direction:column;gap:12px}
h2{margin:0 0 4px;font-size:27px;line-height:1.2}.meta{opacity:.75;margin-bottom:12px}.cue{background:#1f2a5a;border-radius:10px;padding:10px 14px;margin:10px 0;font-size:17px}.cue b{color:#9fb0ff}
#nt{white-space:pre-wrap;font-size:21px;line-height:1.55}h3{margin:0;font-size:13px;letter-spacing:.08em;text-transform:uppercase;opacity:.65}
.pv{position:relative;width:100%;aspect-ratio:16/9;border-radius:10px;overflow:hidden;background:#fff;border:1px solid #2a3566}.pv iframe{position:absolute;left:0;top:0;width:1920px;height:1080px;border:0;transform-origin:0 0;transform:scale(.2635);pointer-events:none}
.late{color:#ff9aa8}.ok{color:#8ff0c4}.nx{font-size:18px}`;
function openPresenter() {
  if (pres && !pres.closed) { pres.focus(); return; }
  pres = window.open("", "presenter", "width=1360,height=800");
  if (!pres) { alert("Le navigateur a bloqué la fenêtre. Autorisez les fenêtres pop-up pour ce fichier, puis appuyez de nouveau sur P."); return; }
  const base = location.href.split("#")[0].split("?")[0];
  pres.document.open();
  pres.document.write(`<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>Vue présentateur</title><style>${PCSS}</style></head><body>
<header><span>Diapositive <b id="n"></b></span><span id="who"></span><span>Clic <b id="st"></b></span><span class="sp">Écoulé <b id="el">0:00</b> · visé <b id="tg">0:00</b> <span id="df"></span></span><button id="pp">Pause</button><button id="rs">↺</button><button id="pv">◀</button><button id="nx">▶</button></header>
<main><h2 id="ti"></h2><div class="meta" id="sec"></div><div class="cue" id="cue"></div><div id="nt"></div></main>
<aside><h3>Maintenant (aperçu en direct)</h3><div class="pv"><iframe id="f1" src="${base}?preview"></iframe></div><h3>Après le prochain clic</h3><div class="pv"><iframe id="f2" src="${base}?preview"></iframe></div><h3>Prochain clic</h3><div class="nx" id="nc"></div></aside></body></html>`);
  pres.document.close();
  const d = pres.document; let t = Date.now(), paused = false, acc = 0;
  d.getElementById("nx").onclick = next; d.getElementById("pv").onclick = prev;
  d.getElementById("pp").onclick = () => { paused = !paused; if (paused) acc += Date.now() - t; else t = Date.now(); d.getElementById("pp").textContent = paused ? "Reprendre" : "Pause"; };
  d.getElementById("rs").onclick = () => { acc = 0; t = Date.now(); };
  pres.addEventListener("keydown", (e) => keyHandler(e));
  pres._tick = setInterval(() => {
    if (pres.closed) { clearInterval(pres._tick); return; }
    const s = (acc + (paused ? 0 : Date.now() - t)) / 1000; d.getElementById("el").textContent = mmss(s);
    const tg = pres._tg || 0, df = s - tg, e = d.getElementById("df");
    e.textContent = tg ? (df > 20 ? "(+" + mmss(df) + " de retard)" : df < -20 ? "(" + mmss(-df) + " d’avance)" : "(dans les temps)") : ""; e.className = df > 20 ? "late" : "ok";
  }, 500);
  setTimeout(presUpd, 400);
}
function presUpd() {
  const d = pres.document, s = SPECS[cur]; if (!d.getElementById("ti")) return;
  let cum = 0; for (let k = 0; k <= cur; k++) cum += SPECS[k].sec; pres._tg = cum;
  d.getElementById("n").textContent = posTxt(cur); d.getElementById("who").textContent = s.speaker;
  d.getElementById("st").textContent = s.nsteps ? `${step}/${s.nsteps}` : "—"; d.getElementById("tg").textContent = mmss(cum);
  d.getElementById("ti").textContent = (s.title || s.id).replace(/\n/g, " ");
  d.getElementById("sec").textContent = (s.chapter ? s.chapter.chip + " · " : "") + "durée visée : " + mmss(s.sec);
  const lines = s.notes.split("\n"), cueLine = lines.find((l) => l.startsWith("▶ CLICS")), rest = lines.filter((l) => !l.startsWith("▶ CLICS"));
  const cb = d.getElementById("cue"); cb.textContent = ""; cb.style.display = cueLine ? "block" : "none";
  if (cueLine) { const b = d.createElement("b"); b.textContent = "Clics : "; cb.appendChild(b); cb.appendChild(d.createTextNode(cueLine.replace("▶ CLICS : ", ""))); }
  d.getElementById("nt").textContent = rest.join("\n");
  const nxt = s.nsteps && step < s.nsteps ? s.steps[step] : null;
  d.getElementById("nc").textContent = nxt ? `Clic ${step + 1} : ${nxt}` : cur < SPECS.length - 1 ? `Passer à : ${(SPECS[cur + 1].title || SPECS[cur + 1].id).replace(/\n/g, " ")}` : "Fin";
  const base = location.href.split("#")[0].split("?")[0];
  const nxtState = step < s.nsteps ? `${cur + 1}.${step + 1}` : `${Math.min(cur + 2, SPECS.length)}.0`;
  const f1 = d.getElementById("f1"), f2 = d.getElementById("f2");
  const u1 = `${base}?preview#${cur + 1}.${step}`, u2 = `${base}?preview#${nxtState}`;
  if (f1.dataset.u !== u1) { f1.dataset.u = u1; f1.contentWindow.location.replace(u1); }
  if (f2.dataset.u !== u2) { f2.dataset.u = u2; f2.contentWindow.location.replace(u2); }
}

// ---------- fiche questions-réponses ----------
function buildQR() {
  const box = $("qr"); box.innerHTML = "<h2>Fiche questions-réponses</h2><p style='opacity:.7;margin-bottom:12px'>Cliquez une question pour voir la réponse · Échap pour fermer</p>";
  NOTES.qrItems.forEach((it) => {
    const d = document.createElement("div"); d.className = "it";
    d.innerHTML = `<div class="q"></div><div class="a"></div>`; d.querySelector(".q").textContent = it.q; d.querySelector(".a").textContent = it.a;
    d.onclick = () => d.classList.toggle("open"); box.appendChild(d);
  });
}

// ---------- commandes ----------
const tog = (c) => document.body.classList.toggle(c);
function fullscreen() { if (document.fullscreenElement) document.exitFullscreen(); else document.documentElement.requestFullscreen && document.documentElement.requestFullscreen(); }
function keyHandler(e) {
  if (e.ctrlKey || e.metaKey || e.altKey) return;
  const k = e.key, B = document.body.classList;
  if (B.contains("help") && k !== "h" && k !== "H" && k !== "?") { B.remove("help"); return; }
  if (["ArrowRight", "ArrowDown", "PageDown", " ", "Enter"].includes(k)) next();
  else if (["ArrowLeft", "ArrowUp", "PageUp", "Backspace"].includes(k)) prev();
  else if (k === "Home") gotoSlide(1); else if (k === "End") gotoSlide(NMAIN);
  else if (k === "a" || k === "A") gotoSlide(cur < NMAIN ? NMAIN + 1 : NMAIN - 1);              // A : diapositives de secours ; A depuis une annexe : retour à la diapositive des questions
  else if (k === "n" || k === "N") tog("notes"); else if (k === "p" || k === "P") openPresenter();
  else if (k === "f" || k === "F") fullscreen(); else if (k === "b" || k === "B" || k === ".") tog("blank");
  else if (k === "h" || k === "H" || k === "?") tog("help"); else if (k === "q" || k === "Q") tog("qr");
  else if (k === "t" || k === "T") { splashOn = !splashOn; }
  else if (k === "g" || k === "G") { const v = prompt("Aller à la diapositive (1 à " + SPECS.length + ") :"); if (v) gotoSlide(parseInt(v, 10) || 1); }
  else if (k === "Escape") B.remove("notes", "help", "blank", "qr");
  else return;
  e.preventDefault();
}
// impression : tous les éléments visibles, compteurs et graphiques dans leur état final ; l'état courant est rétabli ensuite
let printSave = null;
addEventListener("beforeprint", () => { printSave = { cur, step }; SPECS.forEach((s, i) => setStep(i, s.nsteps, true)); });
addEventListener("afterprint", () => { if (!printSave) return; SPECS.forEach((s, i) => setStep(i, i === printSave.cur ? printSave.step : 0, true)); printSave = null; });
function fit() { const s = Math.min(innerWidth / 1920, innerHeight / 1080); stage.style.transform = `translate(-50%,-50%) scale(${s})`; }
function boot() {
  document.body.classList.add("boot");
  if (Q.has("lite")) document.body.classList.add("lite");
  build(); buildQR(); fit();
  if (!PV) {
    addEventListener("keydown", keyHandler);
    stage.addEventListener("click", (e) => { if (e.target.closest("[data-int],button,input,a,.chip")) return; next(); });
    stage.addEventListener("contextmenu", (e) => { e.preventDefault(); prev(); });
    let tx = null;
    addEventListener("touchstart", (e) => { tx = e.touches[0].clientX; }, { passive: true });
    addEventListener("touchend", (e) => { if (tx == null) return; const dx = e.changedTouches[0].clientX - tx; tx = null; if (dx < -60) next(); else if (dx > 60) prev(); }, { passive: true });
    $("bNext").onclick = next; $("bPrev").onclick = prev; $("bNotes").onclick = () => tog("notes"); $("bPres").onclick = openPresenter; $("bFull").onclick = fullscreen; $("bHelp").onclick = () => tog("help");
    let idle; addEventListener("mousemove", () => { document.body.classList.add("bar"); document.body.classList.remove("idle"); clearTimeout(idle); idle = setTimeout(() => { document.body.classList.remove("bar"); document.body.classList.add("idle"); }, 2500); });
  }
  addEventListener("resize", fit);
  const fromHash = () => { const m = location.hash.match(/^#(\d+)(?:\.(\d+))?/); if (!m) return false; const i = clamp(+m[1], 1, SPECS.length); showSlide(i - 1, Math.min(+(m[2] || 0), SPECS[i - 1].nsteps), 0, true); return true; };
  addEventListener("hashchange", () => { const m = location.hash.match(/^#(\d+)(?:\.(\d+))?/); if (m && (PV || +m[1] - 1 !== cur || +(m[2] || 0) !== step)) fromHash(); });
  if (!fromHash()) showSlide(0, 0, 0, true);
  requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(() => document.body.classList.remove("boot"), 120)));
  if (Q.has("selftest")) selftest();
  if (!PV && !Q.has("selftest")) {                       // si l'affichage tourne sous 20 images/s pendant 4 s, couper les effets coûteux
    let last = performance.now(), t0 = last, acc = 0, n = 0, bad = 0;
    const tick = (now) => { const d = now - last; last = now; if (d < 250) { acc += d; n++; }
      if (now - t0 > 2000) { bad = n > 3 && acc / n > 50 ? bad + 1 : 0; acc = 0; n = 0; t0 = now;
        if (bad >= 2) { document.body.classList.add("lite"); SPECS.forEach((s) => s._cloud && s._cloud.stop()); return; } }
      requestAnimationFrame(tick); };
    requestAnimationFrame(tick);
  }
  window.__app = { next, prev, goto: gotoSlide, state: () => ({ cur, step }), SPECS, openPresenter, presWin: () => pres, N: SPECS.length };
}

// ---------- auto-test (?selftest) : parcourt tous les clics dans les deux sens et vérifie l'état de chaque élément ----------
async function selftest() {
  const res = { errors: [], bad: [], states: 0 };
  addEventListener("error", (e) => res.errors.push(e.message + " @" + String(e.filename || "").slice(-14) + ":" + e.lineno));
  addEventListener("unhandledrejection", (e) => res.errors.push("rejet " + e.reason));
  const state = () => (cur + 1) + "." + step, total = SPECS.reduce((a, s) => a + 1 + s.nsteps, 0);
  const check = () => {
    const el = SPECS[cur].el;
    el.querySelectorAll(".fx").forEach((e) => { const need = +(e.dataset.s || 0) <= step; if (e.classList.contains("in") !== need) res.bad.push(state() + " fx " + (need ? "absent" : "en trop")); });
    el.querySelectorAll(".cnt").forEach((e) => { if (+(e.dataset.s || 0) <= step) { const x = (e.dataset.pre || "") + fr(+e.dataset.to, +(e.dataset.dec || 0)) + (e.dataset.suf || ""); if (e.textContent !== x) res.bad.push(state() + " compteur " + e.textContent + " ≠ " + x); } });
  };
  const settle = async () => { await sleep(1100); if ([...SPECS[cur].el.querySelectorAll(".cnt")].some((e) => +(e.dataset.s || 0) <= step)) await sleep(1200); };
  await sleep(500);
  const seen = [state()];
  for (let k = 0; k < total + 3; k++) { const b = state(); next(); await settle(); if (state() !== b) seen.push(state()); check(); }
  res.fwd = seen.length + "/" + total; res.fin = state();
  const back = [state()];
  for (let k = 0; k < total + 3; k++) { const b = state(); prev(); await settle(); if (state() !== b) back.push(state()); check(); }
  res.back = back.length + "/" + total; res.start = state();
  res.states = total;
  const pre = document.createElement("pre"); pre.id = "selftest"; pre.textContent = JSON.stringify(res);
  document.body.appendChild(pre);
  document.title = "SELFTEST " + (res.errors.length || res.bad.length || res.fwd !== total + "/" + total || res.back !== total + "/" + total || res.start !== "1.0" ? "ECHEC" : "OK");
}
window.addEventListener("DOMContentLoaded", boot);
