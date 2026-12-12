"use strict";
// ============================== graphiques vivants (SVG), alimentés par les CSV de l'article ==============================
const SEQS = ["longdress", "loot", "redandblack", "soldier"];
const SC = { longdress: "#4A3AA7", loot: "#E0A000", redandblack: "#E87BA4", soldier: "#008300" };
const SHP = { longdress: "c", loot: "s", redandblack: "t", soldier: "d" };
const COL = { patch: "#2A78D6", geo: "#EB6834", att: "#1BAF7A", other: "#B9B8B0", mode: "#0F766E" };
const INKC = "#0B1020";
function mark(shape, x, y, r, fill, extra = "") {
  if (shape === "s") return `<rect x="${x - r}" y="${y - r}" width="${2 * r}" height="${2 * r}" rx="3" fill="${fill}" ${extra}/>`;
  if (shape === "t") return `<path d="M${x},${y - r * 1.2} L${x + r * 1.15},${y + r * .9} L${x - r * 1.15},${y + r * .9}Z" fill="${fill}" ${extra}/>`;
  if (shape === "d") return `<path d="M${x},${y - r * 1.3} L${x + r * 1.3},${y} L${x},${y + r * 1.3} L${x - r * 1.3},${y}Z" fill="${fill}" ${extra}/>`;
  return `<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}" ${extra}/>`;
}
const svgBox = (w, hh, body, cls = "") => `<svg class="chart ${cls}" viewBox="0 0 ${w} ${hh}" width="${w}" height="${hh}" font-family="inherit">${body}</svg>`;
function mount(host, w, hh, body) { host.innerHTML = svgBox(w, hh, body); return host.firstElementChild; }
const niceTicks = (a, b, step) => { const o = []; for (let v = Math.ceil(a / step) * step; v <= b + 1e-9; v += step) o.push(v); return o; };

const Charts = {};

// ---------------------------------------------------------------- 1. carte énergie / temps : barres empilées, deux panneaux
Charts.carte = function (host, D) {
  const all = Object.keys(D.carte.longdress.energie.etapes);
  const rest = all.filter((s) => !["patch_generation", "geometry_video_encoding_d0", "attribute_video_encoding_t0"].includes(s));
  const NOM = { patch_generation: "génération des patches", patch_packing: "empaquetage", occupancy_map_generation: "carte d’occupation", occupancy_video_generation: "vidéo d’occupation",
    geometry_video_generation: "images de géométrie", attribute_video_generation: "images d’attributs", occupancy_video_encoding: "HM occupation", geometry_video_encoding_d0: "HM géométrie",
    attribute_video_encoding_t0: "HM attributs", point_cloud_reconstruction: "reconstruction" };
  const G = [{ k: "patch", n: "Génération des patches", st: ["patch_generation"] }, { k: "geo", n: "HM géométrie", st: ["geometry_video_encoding_d0"] },
    { k: "att", n: "HM attributs", st: ["attribute_video_encoding_t0"] }, { k: "other", n: "Autres (7 étapes)", st: rest }];
  const W = 1640, HH = 552, pw = 640, ox = [250, 250 + pw + 120], top = 64, pitch = 108, bh = 78;
  const panels = [{ key: "energie", u: "J", t: "Énergie par encodage", tick: 100 }, { key: "temps", u: "s", t: "Temps par encodage", tick: 10 }];
  let b = "";
  panels.forEach((P, pi) => {
    const mx = Math.max(...SEQS.map((q) => D.carte[q][P.key].total)) * 1.22, X = scale(0, mx, 0, pw);
    b += `<g class="pn" data-p="${pi + 1}" transform="translate(${ox[pi]},0)"><text x="0" y="22" class="lbl" font-size="28">${P.t}</text>`;
    niceTicks(0, mx, P.tick).forEach((v) => { b += `<line class="gl" x1="${X(v)}" x2="${X(v)}" y1="${top - 14}" y2="${top + 4 * pitch - 30}"/><g class="ax"><text x="${X(v)}" y="${top + 4 * pitch}" text-anchor="middle">${v}</text></g>`; });
    b += `<g class="ax"><text x="${pw / 2}" y="${top + 4 * pitch + 38}" text-anchor="middle" style="font-size:25px">${P.u === "J" ? "énergie (J)" : "temps (s)"}</text></g>`;
    SEQS.forEach((q, i) => {
      const e = D.carte[q][P.key], y = top + i * pitch; let x = 0;
      if (pi === 0) b += `<text class="yl" x="-22" y="${y + bh / 2 + 9}" text-anchor="end">${q}</text>`;
      G.forEach((g, j) => {
        const v = g.st.reduce((a, s) => a + e.etapes[s], 0), w = X(v) - X(0), pct = 100 * v / e.total;
        const detail = g.k === "other" ? "<br>" + g.st.map((s) => `<span class=m>${NOM[s]} : ${fr(e.etapes[s], P.u === "J" ? 1 : 2)} ${P.u}</span>`).join("<br>") : "";
        b += `<g class="seg" data-g="${g.k}"><rect class="grow" x="${X(x)}" y="${y}" width="${Math.max(w - 2, 1)}" height="${bh}" rx="9" fill="${COL[g.k]}" style="--i:${i};--b:${j * 160}ms" ${tipA(`<b>${g.n}</b><br>${fr(pct, 1)} % · ${fr(v, P.u === "J" ? 1 : 2)} ${P.u}<br><span class=m>${q}</span>${detail}`)}/>`;
        if (pct > 10) b += `<text class="fd" x="${X(x) + w / 2}" y="${y + bh / 2 + 10}" text-anchor="middle" font-size="30" font-weight="700" fill="${g.k === "patch" ? "#fff" : INKC}" style="--i:${i};--b:${600 + j * 160}ms;pointer-events:none">${Math.round(pct)} %</text>`;
        b += "</g>"; x += v;
      });
      b += `<text class="fd" x="${X(x) + 14}" y="${y + bh / 2 + 9}" font-size="27" style="--i:${i};--b:1100ms">${Math.round(e.total)} ${P.u}</text>`;
    });
    b += "</g>";
  });
  const root = mount(host, W, HH, b);
  const api = { root, G,
    go(p, on) { root.querySelector(`.pn[data-p="${p}"]`).classList.toggle("go", on); },
    focus(k) { root.querySelectorAll(".seg").forEach((g) => g.classList.toggle("dim", !!k && g.dataset.g !== k)); } };
  return api;
};

// ---------------------------------------------------------------- 2. sous-étapes : barres moyennes + un repère par séquence
Charts.sous = function (host, D, which) {
  const NP = { segmentation_refinement: "raffinement de la segmentation", normal_estimation: "estimation des normales", patch_construction_finalization: "construction des patches", spatial_preparation: "préparation spatiale", connected_components: "composantes connexes" };
  const NH = { prediction_mode_decisions: "décision de mode", transform_quantization_reconstruction: "transformée + quantification", preparation_finalization: "préparation", reconstruction_filtering: "filtre en boucle", final_entropy_coding: "codage entropique" };
  const src = which === "hm" ? D.sous.hm : D.sous.patches, NM = which === "hm" ? NH : NP, col = which === "hm" ? COL.geo : COL.patch;
  const rows = Object.keys(src).map((k) => ({ k, m: mean(SEQS.map((q) => src[k][q])) })).sort((a, b) => b.m - a.m);
  const W = 800, lw = 384, pw = 390, top = 10, pitch = 60, bh = 38, X = scale(0, 72, 0, pw), HH = top + rows.length * pitch + 56;
  let b = `<defs><pattern id="ht${which}" width="12" height="12" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="12" height="12" fill="${col}" opacity=".16"/><rect width="5" height="12" fill="${col}" opacity=".55"/></pattern></defs><g transform="translate(${lw},0)">`;
  niceTicks(0, 72, 25).forEach((v) => { b += `<line class="gl" x1="${X(v)}" x2="${X(v)}" y1="0" y2="${top + rows.length * pitch - 20}"/><g class="ax"><text x="${X(v)}" y="${top + rows.length * pitch + 10}" text-anchor="middle">${v}</text></g>`; });
  b += `<g class="ax"><text x="${pw / 2}" y="${top + rows.length * pitch + 46}" text-anchor="middle" style="font-size:24px">part de l’étape (%)</text></g>`;
  rows.forEach((r, i) => {
    const y = top + i * pitch, court = D.sous.courts.includes(r.k);
    b += `<text class="yl" x="-18" y="${y + bh / 2 + 9}" text-anchor="end" style="font-size:24px">${NM[r.k]}</text>`;
    b += `<rect class="grow" x="0" y="${y}" width="${X(r.m)}" height="${bh}" rx="9" fill="${court ? `url(#ht${which})` : col}" opacity="${court ? 1 : .85}" style="--i:${i}" ${tipA(`<b>${NM[r.k]}</b><br>moyenne : ${fr(r.m, 1)} %${court ? "<br><span class=m>intervalles courts : lecture indicative</span>" : ""}`)}/>`;
    SEQS.forEach((q, j) => {
      const yy = y + bh / 2 + (j - 1.5) * 9;
      b += `<g class="pop sq" data-q="${q}" style="--i:${i};--b:${500 + j * 60}ms" ${tipA(`<b>${q}</b><br>${NM[r.k]} : ${fr(src[r.k][q], 1)} %`)}>${mark(SHP[q], X(src[r.k][q]), yy, 8, SC[q], `stroke="#fff" stroke-width="2"`)}</g>`;
    });
  });
  b += "</g>";
  const root = mount(host, W, HH, b);
  return { root, rows, go(on) { root.classList.toggle("go", on); }, focus(q) { root.querySelectorAll(".sq").forEach((g) => g.classList.toggle("dim", !!q && g.dataset.q !== q)); } };
};

// ---------------------------------------------------------------- 3. sensibilité aux quatre paramètres : plages + extrêmes
Charts.sensibilite = function (host, D, W = 960) {
  const S = [["attributeQP", "QP attribut", "de −12 à 48", COL.att, true], ["geometryQP", "QP géométrie", "de −12 à 38", COL.geo, true], ["nnNormalEstimation", "voisins k", "de 5 à 64", COL.patch, true], ["iterationCountRefineSegmentation", "itérations de raffinement", "de 1 à 50", COL.patch, false]];
  const lw = 290, pw = W - lw - 70, top = 30, pitch = 126, bh = 62, X = scale(-14, 82, 0, pw), HH = top + 4 * pitch + 50;
  let b = `<g transform="translate(${lw},0)">`;
  niceTicks(-10, 80, 20).forEach((v) => { b += `<line class="gl" x1="${X(v)}" x2="${X(v)}" y1="0" y2="${top + 4 * pitch - 30}"/><g class="ax"><text x="${X(v)}" y="${top + 4 * pitch}" text-anchor="middle">${v}</text></g>`; });
  b += `<line class="ab" x1="${X(0)}" x2="${X(0)}" y1="0" y2="${top + 4 * pitch - 30}"/><g class="ax"><text x="${pw / 2}" y="${top + 4 * pitch + 42}" text-anchor="middle" style="font-size:25px">variation de l’énergie (%)</text></g>`;
  S.forEach(([p, nom, dom, c, plein], i) => {
    const d = D.sensibilite[p], y = top + i * pitch;
    b += `<text class="yl" x="-20" y="${y + bh / 2 - 4}" text-anchor="end">${nom}</text><text x="-20" y="${y + bh / 2 + 28}" text-anchor="end" style="font-size:24px">${dom}</text>`;
    const tipS = `<b>${nom}</b> <span class=m>${dom}</span><br>moyenne : de ${frEffet(d.lo)} % à ${frEffet(d.hi)} %<br>extrêmes : ${frEffet(d.lo_min)} % · ${frEffet(d.hi_max)} %<br>` + SEQS.map((q) => `<span class=m>${q} : ${frEffet(d.par_seq[q][0])} à ${frEffet(d.par_seq[q][1])} %</span>`).join("<br>");
    b += `<rect class="grow" x="${X(d.lo)}" y="${y}" width="${X(d.hi) - X(d.lo)}" height="${bh}" rx="10" fill="${plein ? c : "#fff"}" stroke="${c}" stroke-width="4" style="--i:${i}" ${tipA(tipS)}/>`;
    b += `<g class="fd" style="--i:${i};--b:700ms"><line x1="${X(d.lo_min)}" x2="${X(d.hi_max)}" y1="${y + bh / 2}" y2="${y + bh / 2}" stroke="${INKC}" stroke-width="2.5"/><line x1="${X(d.lo_min)}" x2="${X(d.lo_min)}" y1="${y + 14}" y2="${y + bh - 14}" stroke="${INKC}" stroke-width="2.5"/><line x1="${X(d.hi_max)}" x2="${X(d.hi_max)}" y1="${y + 14}" y2="${y + bh - 14}" stroke="${INKC}" stroke-width="2.5"/>`;
    b += `<text x="${X(d.hi_max) + 12}" y="${y + bh / 2 + 8}" font-size="24" font-weight="750" fill="${INKC}">${fr(d.etendue, 2)} %</text></g>`;
  });
  b += "</g>";
  const root = mount(host, W, HH, b);
  return { root, go(on) { root.classList.toggle("go", on); } };
};

// ---------------------------------------------------------------- 4. énergie selon k : courbes par séquence + moyenne, curseur et lecture
Charts.kcurve = function (host, D, W = 780, HH = 520) {
  const L = 108, R = 30, T = 24, B = 70;
  const pts = {}; SEQS.forEach((q) => { pts[q] = D.courbes[q].nnNormalEstimation.slice().sort((a, b) => a.v - b.v); });
  const vs = pts.longdress.map((p) => p.v), i16 = vs.indexOf(16);
  const E = {}, Bp = {}, Pg = {}, Py = {};
  SEQS.forEach((q) => { E[q] = pts[q].map((p) => p.dE); Bp[q] = pts[q].map((p) => p.dB); Pg[q] = pts[q].map((p) => p.dPg); Py[q] = pts[q].map((p) => p.dPy); });
  const avg = (o) => vs.map((_, i) => mean(SEQS.map((q) => o[q][i])));
  const Em = avg(E), Bm = avg(Bp), Pgm = avg(Pg), Pym = avg(Py);
  const X = scale(Math.log2(4.4), Math.log2(70), L, W - R), Y = scale(-10, 40, HH - B, T), xs = (v) => X(Math.log2(v));
  let b = `<g>`;
  niceTicks(-10, 40, 10).forEach((v) => { b += `<line class="gl" x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}"/><g class="ax"><text x="${L - 14}" y="${Y(v) + 8}" text-anchor="end">${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v)}</text></g>`; });
  b += `<line class="ab" x1="${L}" x2="${W - R}" y1="${Y(0)}" y2="${Y(0)}"/>`;
  [5, 8, 16, 32, 64].forEach((v) => { b += `<g class="ax"><text x="${xs(v)}" y="${HH - B + 36}" text-anchor="middle" style="${v === 16 ? "fill:#0B1020;font-weight:700" : ""}">${v}</text></g>`; });
  b += `<g class="ax"><text x="${(L + W - R) / 2}" y="${HH - 8}" text-anchor="middle" style="font-size:25px">k (nombre de voisins, échelle logarithmique)</text><text transform="translate(20,${(T + HH - B) / 2}) rotate(-90)" text-anchor="middle" style="font-size:24px">énergie vs k = 16 (%)</text></g>`;
  SEQS.forEach((q, j) => {
    const d = E[q].map((v, i) => `${i ? "L" : "M"}${xs(vs[i])},${Y(v)}`).join("");
    b += `<path class="draw" pathLength="1" d="${d}" fill="none" stroke="${SC[q]}" stroke-width="3" opacity=".55" style="--i:${j}"/>`;
  });
  b += `<path class="draw" pathLength="1" d="${Em.map((v, i) => `${i ? "L" : "M"}${xs(vs[i])},${Y(v)}`).join("")}" fill="none" stroke="${INKC}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round" style="--i:5"/>`;
  vs.forEach((v, i) => { b += `<g class="pop" style="--i:${i};--b:900ms" ${tipA(`<b>k = ${v}</b><br>énergie ${frEffet(Em[i])} % · débit ${frEffet(Bm[i])} %<br>ΔPSNR géométrie ${frEffet(Pgm[i])} dB · Y ${frEffet(Pym[i])} dB<br><span class=m>moyenne des 4 séquences</span>`)}><circle cx="${xs(v)}" cy="${Y(Em[i])}" r="11" fill="#fff" stroke="${INKC}" stroke-width="4"/></g>`; });
  b += `<g id="kc"><line x1="0" x2="0" y1="${T}" y2="${HH - B}" stroke="#4F46E5" stroke-width="3" stroke-dasharray="8 8"/><circle cx="0" cy="0" r="17" fill="#4F46E5" stroke="#fff" stroke-width="5"/></g></g>`;
  const root = mount(host, W, HH, b);
  const kc = root.querySelector("#kc");
  const api = { root, vs, i16, Em, Bm, Pgm, Pym, E, Bp, Pg,
    go(on) { root.classList.toggle("go", on); },
    set(i) { kc.style.transition = "transform .6s cubic-bezier(.22,.7,.2,1)"; kc.setAttribute("transform", ""); kc.firstElementChild.setAttribute("x1", 0); kc.style.transform = `translateX(${xs(vs[i])}px)`; kc.lastElementChild.setAttribute("cy", Y(Em[i]));
      return { k: vs[i], dE: Em[i], dB: Bm[i], dPg: Pgm[i], dPy: Pym[i], perE: SEQS.map((q) => E[q][i]) }; } };
  return api;
};

// ---------------------------------------------------------------- courbes moyennes d’énergie et de PSNR pour un paramètre
Charts.energieQualite = function (host, points, param, refValue, energyBounds) {
  const panelW = 378, gap = 24, H = 244, L = 56, R = 22, top = 51, bottom = 207;
  const xValue = param.log ? (v) => Math.log2(v) : (v) => v;
  const xScale = scale(xValue(points[0].v), xValue(points.at(-1).v), L + 6, panelW - R - 6);
  const X = (v) => xScale(xValue(v));
  const amplitude = Math.max(.05, ...points.flatMap((p) => [Math.abs(p.dPg), Math.abs(p.dPy)]));
  const unit = 10 ** Math.floor(Math.log10(1.1 * amplitude));
  const limit = [1, 2.5, 5, 10].find((factor) => factor * unit > amplitude) * unit;
  const panels = [
    { label: "Énergie de l’encodeur (J)", bounds: energyBounds, ticks: niceTicks(...energyBounds, 100), decimals: 0,
      curves: [["E", param.color, "c", param.open]] },
    { label: "ΔPSNR (dB)", bounds: [-limit, limit], ticks: [-limit, -limit / 2, 0, limit / 2, limit],
      decimals: limit < 1 ? 2 : 0, curves: [["dPg", COL.geo, "c", false], ["dPy", COL.att, "d", true]] },
  ];
  const tooltip = (p) => tipA(`<b>${param.label} · ${fr(p.v, 0)}</b>${p.v === refValue ? " · référence" : ""}<br>Énergie ${fr(p.E, 1)} J (${frs(p.dE, 1)} %)<br>ΔPSNR géométrie ${frs(p.dPg, 3)} dB<br>ΔPSNR couleur Y ${frs(p.dPy, 3)} dB`);
  const body = panels.map((panel, j) => {
    const Y = scale(...panel.bounds, bottom, top);
    const grid = panel.ticks.map((v) => `<line class="${j === 1 && v === 0 ? "ab" : "gl"}" x1="${L}" x2="${panelW - R}" y1="${Y(v)}" y2="${Y(v)}"/><text x="${L - 10}" y="${Y(v) + 6}" text-anchor="end">${fr(v, panel.decimals)}</text>`).join("");
    const ticks = param.ticks.map((v) => `<text x="${X(v)}" y="${bottom + 26}" text-anchor="middle"${v === refValue ? ' style="fill:var(--ink);font-weight:700"' : ""}>${fr(v, 0)}</text>`).join("");
    const curves = panel.curves.map(([key, color, shape, open], i) => {
      const line = points.map((p, k) => `${k ? "L" : "M"}${X(p.v)},${Y(p[key])}`).join("");
      const marks = points.map((p, k) => `<g class="pop" style="--i:${k * .5};--b:550ms" ${tooltip(p)}>${mark(shape, X(p.v), Y(p[key]), 5.5, open ? "#fff" : color, `stroke="${open ? color : "#fff"}" stroke-width="2.5"`)}</g>`).join("");
      return `<path class="draw" pathLength="1" d="${line}" fill="none" stroke="${color}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round" style="--i:${i}"/>${marks}`;
    }).join("");
    return `<g transform="translate(${j * (panelW + gap)},0)"><text x="${L}" y="25" class="lbl" font-size="23">${panel.label}</text><g class="ax" style="--tick-size:19px">${grid}${ticks}</g><line class="ab" x1="${X(refValue)}" x2="${X(refValue)}" y1="${top}" y2="${bottom}" stroke-dasharray="5 6"/>${curves}</g>`;
  }).join("");
  const root = mount(host, 2 * panelW + gap, H, body);
  root.setAttribute("role", "img");
  root.setAttribute("aria-label", `${param.label} · énergie moyenne en joules et variation du PSNR de géométrie et de couleur`);
  return { go(on) { root.classList.toggle("go", on); } };
};

// ---------------------------------------------------------------- 5. threads : trois panneaux (temps, énergie, puissance) avec barres d'erreur
Charts.threads = function (host, D) {
  const W = 1640, HH = 468, pw = 440, gap = 110, L = 100, top = 56, ph = 322;
  const defs = [{ k: "temps", t: "Temps", c: "d_temps" }, { k: "energie", t: "Énergie", c: "d_energie" }, { k: "puissance", t: "Puissance moyenne", c: "d_puissance" }];
  const TH = [1, 2, 4, 6], X = scale(0.6, 6.4, 0, pw);
  let b = "";
  const rng = {};
  defs.forEach((P, pi) => {
    const all = SEQS.flatMap((q) => D.threads[q].flatMap((r) => [r[P.c + "_pct"] - r[P.c + "_ic"], r[P.c + "_pct"] + r[P.c + "_ic"]]));
    const lo = Math.floor(Math.min(...all) / 5) * 5 - (P.k === "temps" ? 0 : 0), hi = Math.ceil(Math.max(...all, 0) / 5) * 5 + 2, Y = scale(lo, hi, top + ph, top);
    rng[P.k] = { Y, lo, hi };
    const ox = L + pi * (pw + gap);
    b += `<g class="pn" data-pn="${P.k}" transform="translate(${ox},0)"><text x="0" y="28" class="lbl" font-size="30">${P.t}</text>`;
    niceTicks(lo, hi, 5).forEach((v) => { b += `<line class="gl" x1="0" x2="${pw}" y1="${Y(v)}" y2="${Y(v)}"/><g class="ax"><text x="-12" y="${Y(v) + 8}" text-anchor="end">${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v)}</text></g>`; });
    b += `<line class="ab" x1="0" x2="${pw}" y1="${Y(0)}" y2="${Y(0)}"/>`;
    TH.forEach((t) => { b += `<g class="ax"><text x="${X(t)}" y="${top + ph + 40}" text-anchor="middle">${t}</text></g>`; });
    b += `<g class="ax"><text x="${pw / 2}" y="${top + ph + 80}" text-anchor="middle" style="font-size:25px">threads d’encodage</text></g>`;
    b += `<rect class="cur" x="${X(1) - 26}" y="${top}" width="52" height="${ph}" rx="12" fill="#4F46E5" opacity="0"/>`;
    SEQS.forEach((q, j) => {
      const rows = D.threads[q];
      b += `<path class="draw" data-q="${q}" pathLength="1" d="${rows.map((r, i) => `${i ? "L" : "M"}${X(r.nbThread)},${Y(r[P.c + "_pct"])}`).join("")}" fill="none" stroke="${SC[q]}" stroke-width="4.5" stroke-linejoin="round" style="--i:${j}"/>`;
      rows.forEach((r, i) => {
        const v = r[P.c + "_pct"], ic = r[P.c + "_ic"];
        b += `<g class="pop" data-q="${q}" style="--i:${j + i * .2};--b:900ms" ${tipA(`<b>${q}</b> · ${r.nbThread} thread${r.nbThread > 1 ? "s" : ""}<br>${P.t.toLowerCase()} : ${frs(v, 1)} % <span class=m>(± ${fr(ic, 1)})</span>`)}>`
          + (ic > 0 ? `<line x1="${X(r.nbThread)}" x2="${X(r.nbThread)}" y1="${Y(v - ic)}" y2="${Y(v + ic)}" stroke="${SC[q]}" stroke-width="3"/>` : "") + mark(SHP[q], X(r.nbThread), Y(v), 11, SC[q], `stroke="#fff" stroke-width="2"`) + "</g>";
      });
    });
    b += "</g>";
  });
  const root = mount(host, W, HH, b);
  return { root, X, rng, go(on) { root.classList.toggle("go", on); }, focus(q) { root.querySelectorAll("[data-q]").forEach((e) => e.classList.toggle("dim", !!q && e.dataset.q !== q)); },
    cursor(nb) { root.querySelectorAll(".cur").forEach((r) => { r.setAttribute("x", X(nb) - 26); r.setAttribute("opacity", nb ? ".12" : "0"); }); },
    read(nb) { const o = {}; defs.forEach((P) => { const v = SEQS.map((q) => D.threads[q].find((r) => r.nbThread === nb)[P.c + "_pct"]); o[P.k] = [Math.min(...v), Math.max(...v)]; }); return o; } };
};

// ---------------------------------------------------------------- 6. barres groupées (modèles, ablation) avec seuil et légende cliquable
Charts.groups = function (host, o) {
  const W = o.w || 1000, HH = o.h || 560, L = 100, R = 20, T = 20, B = 70, cats = SEQS, n = o.series.length;
  const X = scale(0, cats.length, L, W - R), Y = scale(0, o.ymax, HH - B, T), gw = (W - R - L) / cats.length, bw = Math.min(gw * .8 / n, 64);
  let b = `<defs><pattern id="hg${o.id}" width="12" height="12" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="12" height="12" fill="#fff" opacity=".0"/><rect width="5" height="12" fill="#fff" opacity=".55"/></pattern></defs>`;
  niceTicks(0, o.ymax, o.ytick || 10).forEach((v) => { b += `<line class="gl" x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}"/><g class="ax"><text x="${L - 14}" y="${Y(v) + 8}" text-anchor="end">${v}</text></g>`; });
  b += `<line class="ab" x1="${L}" x2="${W - R}" y1="${Y(0)}" y2="${Y(0)}"/><g class="ax"><text transform="translate(30,${(T + HH - B) / 2}) rotate(-90)" text-anchor="middle" style="font-size:24px">${o.ylabel || "erreur relative moyenne (MAPE, %)"}</text></g>`;
  cats.forEach((q, c) => { b += `<text class="yl" x="${X(c + .5)}" y="${HH - B + 42}" text-anchor="middle">${q}</text>`; });
  o.series.forEach((s, k) => {
    cats.forEach((q, c) => {
      const v = s.vals[q], x = X(c + .5) - (n * bw) / 2 + k * bw + 3, y = Y(v);
      b += `<g class="ser" data-k="${s.key}" ${s.late ? 'data-late="1"' : ""}><rect class="growy" x="${x}" y="${y}" width="${bw - 6}" height="${Y(0) - y}" rx="7" fill="${s.color}" style="--i:${c * n + k};--b:${s.late ? 0 : 0}ms" ${tipA(`<b>${s.label}</b><br>${q} : ${fr(v, 1)} %`)}/>`
        + (s.hatch ? `<rect class="growy" x="${x}" y="${y}" width="${bw - 6}" height="${Y(0) - y}" rx="7" fill="url(#hg${o.id})" style="--i:${c * n + k};pointer-events:none"/>` : "")
        + (s.label_on ? `<text class="fd" x="${x + (bw - 6) / 2}" y="${y - 14}" text-anchor="middle" font-size="${o.lblsz || 28}" font-weight="750" fill="${INKC}" style="--i:${c};--b:900ms">${fr(v, 1)}</text>` : "") + "</g>";
    });
  });
  if (o.threshold) b += `<g class="fd" style="--b:600ms"><line x1="${L}" x2="${W - R}" y1="${Y(o.threshold)}" y2="${Y(o.threshold)}" stroke="#4B5570" stroke-width="3" stroke-dasharray="14 10"/><text x="${L + 14}" y="${Y(o.threshold) - 12}" font-size="25" fill="#4B5570">${o.thrLabel}</text></g>`;
  const root = mount(host, W, HH, b);
  return { root, go(on) { root.classList.toggle("go", on); },
    toggle(key, off) { root.querySelectorAll(`.ser[data-k="${key}"]`).forEach((g) => g.classList.toggle("dim", off)); },
    reveal(key, on) { root.querySelectorAll(`.ser[data-k="${key}"]`).forEach((g) => g.classList.toggle("hid", !on)); } };
};

// ---------------------------------------------------------------- 7. explorateur de prédiction : mesure et M4 selon un paramètre
Charts.m4 = function (host, D, size = {}) {
  const W = size.w || 900, HH = size.h || 470, L = 112, R = 28, T = 24, B = 76;
  const PN = { nnNormalEstimation: ["k (voisins)", "log"], iterationCountRefineSegmentation: ["itérations de raffinement", "log"], geometryQP: ["QP de géométrie", "lin"], attributeQP: ["QP d’attribut", "lin"] };
  let seq = "soldier", par = "nnNormalEstimation", idx = 0, root, g;
  function draw(anim) {
    const pts = D.courbes[seq][par].slice().sort((a, b) => a.v - b.v), [, sc] = PN[par];
    const f = sc === "log" ? (v) => Math.log2(v) : (v) => v, v0 = f(pts[0].v), v1 = f(pts[pts.length - 1].v);
    const all = pts.flatMap((p) => [p.E, p.pred]), lo = Math.floor(Math.min(...all) / 50) * 50, hi = Math.ceil(Math.max(...all) / 50) * 50;
    const X = scale(v0, v1, L + 24, W - R - 24), Y = scale(lo, hi, HH - B, T), xs = (v) => X(f(v));
    let b = "";
    niceTicks(lo, hi, 50).forEach((v) => { b += `<line class="gl" x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}"/><g class="ax"><text x="${L - 14}" y="${Y(v) + 8}" text-anchor="end">${v}</text></g>`; });
    let lastX = -1e9; pts.forEach((p, i) => { const x = xs(p.v); if (x - lastX >= 56 || i === pts.length - 1 && x - lastX >= 40) { lastX = x; b += `<g class="ax"><text x="${x}" y="${HH - B + 36}" text-anchor="middle" style="font-size:24px">${String(p.v).replace("-", "−")}</text></g>`; } });
    b += `<g class="ax"><text x="${(L + W - R) / 2}" y="${HH - 8}" text-anchor="middle" style="font-size:25px">${PN[par][0]}</text><text transform="translate(30,${(T + HH - B) / 2}) rotate(-90)" text-anchor="middle" style="font-size:25px">énergie de l’encodeur (J)</text></g>`;
    const poly = pts.map((p) => `${xs(p.v)},${Y(p.E)}`).concat(pts.slice().reverse().map((p) => `${xs(p.v)},${Y(p.pred)}`)).join(" ");
    b += `<polygon class="fd" points="${poly}" fill="#4F46E5" opacity=".10" style="--b:900ms"/>`;
    b += `<path class="draw" pathLength="1" d="${pts.map((p, i) => `${i ? "L" : "M"}${xs(p.v)},${Y(p.pred)}`).join("")}" fill="none" stroke="#4F46E5" stroke-width="5" stroke-dasharray="1" style="--i:1;stroke-dasharray:14 12;stroke-dashoffset:0"/>`;
    b += `<path class="draw" pathLength="1" d="${pts.map((p, i) => `${i ? "L" : "M"}${xs(p.v)},${Y(p.E)}`).join("")}" fill="none" stroke="${INKC}" stroke-width="6" stroke-linejoin="round" style="--i:0"/>`;
    pts.forEach((p, i) => {
      b += `<g class="pop" style="--i:${i};--b:700ms" ${tipA(`<b>${PN[par][0]} = ${p.v}</b><br>mesuré ${fr(p.E, 0)} J<br>prédit (M4) ${fr(p.pred, 0)} J<br>erreur ${frs(p.err, 1)} %`)}><circle cx="${xs(p.v)}" cy="${Y(p.E)}" r="10" fill="${INKC}"/><circle cx="${xs(p.v)}" cy="${Y(p.pred)}" r="9" fill="#fff" stroke="#4F46E5" stroke-width="4"/></g>`;
    });
    b += `<g id="mc"><line x1="0" x2="0" y1="${T}" y2="${HH - B}" stroke="#B45309" stroke-width="3" stroke-dasharray="8 8"/></g>`;
    host.innerHTML = svgBox(W, HH, b, anim ? "" : "instant"); root = host.firstElementChild; g = { pts, xs };
    return pts;
  }
  const api = {
    get seq() { return seq; }, get par() { return par; }, get n() { return g ? g.pts.length : 0; },
    setSeq(q) { seq = q; draw(true); requestAnimationFrame(() => root.classList.add("go")); return api.set(Math.min(idx, g.pts.length - 1)); },
    setPar(p) { par = p; idx = 0; draw(true); requestAnimationFrame(() => root.classList.add("go")); return api.set(0); },
    start() { draw(true); requestAnimationFrame(() => root.classList.add("go")); return api.set(idx); },
    go(on) { if (!root) { draw(!on); } root.classList.toggle("go", on); },
    set(i) { idx = i; const p = g.pts[i], mc = root.querySelector("#mc"); mc.style.transition = "transform .5s cubic-bezier(.22,.7,.2,1)"; mc.style.transform = `translateX(${g.xs(p.v)}px)`; return p; },
    err() { const e = D.courbes[seq][par].map((p) => Math.abs(p.err)); return mean(e); },
  };
  api.draw = draw;
  return api;
};

// ---------------------------------------------------------------- 8. grilles de points (31 sur 32, 61 sur 64)
Charts.dots = function (host, total, ok, cols, col, d = 54, bad = "#F59E0B") {
  const rows = Math.ceil(total / cols), W = cols * d, HH = rows * d;
  let b = "";
  for (let i = 0; i < total; i++) {
    const x = (i % cols) * d + d / 2, y = Math.floor(i / cols) * d + d / 2, good = i < ok;
    b += `<g class="pop" style="--i:${i * .35};--b:200ms" ${tipA(good ? "effet de même signe" : "<b>exception</b><br>signe différent")}>` + (good ? `<circle cx="${x}" cy="${y}" r="${d * .36}" fill="${col}"/>` : `<circle cx="${x}" cy="${y}" r="${d * .31}" fill="#fff" stroke="${bad}" stroke-width="5"/>`) + "</g>";
  }
  const root = mount(host, W, HH, b);
  return { root, go(on) { root.classList.toggle("go", on); } };
};

// ---------------------------------------------------------------- 9. surcoût des sondes (temps et énergie, par séquence) : barres verticales compactes
Charts.overhead = function (host, D, W = 440, HH = 250) {
  const rows = D.surcout, L = 46, T = 14, B = 44, X = scale(0, rows.length, L, W), Y = scale(0, 6, HH - B, T), gw = (W - L) / rows.length, bw = gw * .34;
  const NM = { longdress: "long.", loot: "loot", redandblack: "red.", soldier: "sold.", moyenne: "moy." };
  let b = "";
  [0, 2, 4, 6].forEach((v) => { b += `<line class="gl" x1="${L}" x2="${W}" y1="${Y(v)}" y2="${Y(v)}"/><g class="ax"><text x="${L - 10}" y="${Y(v) + 7}" text-anchor="end" style="font-size:24px">${v}</text></g>`; });
  rows.forEach((r, i) => {
    const m = r.sequence === "moyenne";
    [["d_temps_pct", "d_temps_ic", "temps", "#9AA3BF"], ["d_energie_pct", "d_energie_ic", "énergie", "#4F46E5"]].forEach(([v, ic, nm, c], k) => {
      const val = r[v], x = X(i) + gw / 2 - bw + k * bw + 2;
      b += `<rect class="growy" x="${x}" y="${Y(val)}" width="${bw - 4}" height="${Y(0) - Y(val)}" rx="6" fill="${c}" style="--i:${i * 2 + k}" ${tipA(`<b>${r.sequence}</b><br>${nm} : ${frs(val, 1)} % <span class=m>(IC ± ${fr(r[ic] || 0, 1)})</span>`)}/>`;
      if (m && k === 1) b += `<text class="fd" x="${x + (bw - 4) / 2}" y="${Y(val) - 8}" text-anchor="middle" font-size="24" font-weight="800" fill="${INKC}" style="--b:900ms">${frs(val, 1)}</text>`;
    });
    b += `<g class="ax"><text x="${X(i) + gw / 2}" y="${HH - 12}" text-anchor="middle" style="font-size:24px;${m ? "fill:#0B1020;font-weight:700" : ""}">${NM[r.sequence]}</text></g>`;
  });
  b += `<g class="ax"><text transform="translate(12,${(T + HH - B) / 2}) rotate(-90)" text-anchor="middle" style="font-size:24px">surcoût (%)</text></g>`;
  const root = mount(host, W, HH, b);
  return { root, go(on) { root.classList.toggle("go", on); } };
};

// ---------------------------------------------------------------- 10. décision de mode contre génération des patches (part des dix étapes) : colonnes
Charts.duelCols = function (host, D, W = 860, HH = 170) {
  const L = 0, B = 40, T = 30, Y = scale(0, 50, HH - B, T), gw = (W - L) / 4, bw = gw * .26;
  let b = `<line class="ab" x1="0" x2="${W}" y1="${Y(0)}" y2="${Y(0)}"/>`;
  SEQS.forEach((q, i) => {
    const m = D.mode_part[q], cx = L + gw * i + gw / 2;
    [[m.decision_mode_pct, COL.mode, "décision de mode (HM)", -1], [m.patches_pct, COL.patch, "génération des patches", 1]].forEach(([v, c, nm, k]) => {
      const x = cx + (k < 0 ? -bw - 4 : 4);
      b += `<rect class="growy" x="${x}" y="${Y(v)}" width="${bw}" height="${Y(0) - Y(v)}" rx="8" fill="${c}" style="--i:${i * 2 + (k > 0 ? 1 : 0)}" ${tipA(`<b>${q}</b><br>${nm} : ${fr(v, 1)} % de l’énergie des dix étapes`)}/>`;
      b += `<text class="fd" x="${x + bw / 2}" y="${Y(v) - 8}" text-anchor="middle" font-size="25" font-weight="${k < 0 ? 800 : 600}" fill="${INKC}" style="--i:${i};--b:900ms">${fr(v, 1)}</text>`;
    });
    b += `<g class="ax"><text x="${cx}" y="${HH - 8}" text-anchor="middle" style="font-size:24px">${q}</text></g>`;
  });
  const root = mount(host, W, HH, b);
  return { root, go(on) { root.classList.toggle("go", on); } };
};

// ---------------------------------------------------------------- 11. les cinq lots (nombre d'encodages)
Charts.lots = function (host, D) {
  const L = [["A", "15/11", D.lots["15/11"], "carte absolue, réplication"], ["B", "21/11", D.lots["21/11"], "sous-étapes (2 séquences)"], ["C", "04/12", D.lots["04/12"], "sous-étapes, paramètres, modèle"], ["D", "07/12", 48, "threads (1, 2, 4 et 6)"], ["E", "07/12", 24, "coût des sondes"]];
  const W = 760, pw = 560, X = scale(0, 480, 0, pw), top = 4, pitch = 96, HH = top + 5 * pitch;
  let b = "";
  L.forEach(([id, dt, n, role], i) => {
    const y = top + i * pitch;
    b += `<g class="fd" style="--i:${i}"><circle cx="34" cy="${y + 34}" r="30" fill="#0F766E"/><text x="34" y="${y + 46}" text-anchor="middle" font-size="32" font-weight="800" fill="#fff">${id}</text><text x="82" y="${y + 26}" font-size="24" font-family="var(--mono)" fill="#5C6684">${dt}</text><text x="190" y="${y + 26}" font-size="27" fill="${INKC}">${role}</text></g>`;
    b += `<rect class="grow" x="82" y="${y + 44}" width="${Math.max(X(n), 8)}" height="30" rx="9" fill="#0F766E" opacity=".85" style="--i:${i}" ${tipA(`<b>Lot ${id}</b> · ${dt}<br>${n} encodages<br><span class=m>${role}</span>`)}/>`;
    b += `<text class="fd" x="${82 + X(n) + 14}" y="${y + 69}" font-size="28" font-weight="800" fill="${INKC}" style="--i:${i};--b:900ms">${n}</text>`;
  });
  const root = mount(host, W, HH, b);
  return { root, go(on) { root.classList.toggle("go", on); } };
};
