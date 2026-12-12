"use strict";
// ============================== les diapositives (HTML natif), structure demandée : six points ==============================
const SPECS = [];
const POS = (x, y, w, h) => `left:${x}px;top:${y}px;${w != null ? `width:${w}px;` : ""}${h != null ? `height:${h}px;` : ""}`;
const card = (x, y, w, h, inner, o = {}) => `<div class="card fx${o.hl ? " hl" : ""}${o.warn ? " warn" : ""} ${o.cls || ""}" data-s="${o.s ?? 0}" data-fx="${o.fx || "rise"}" style="${POS(x, y, w, h)}--d:${o.d || 0}s;${o.style || ""}"${o.attrs ? " " + o.attrs : ""}>${inner}</div>`;
const box = (x, y, w, h, inner, o = {}) => `<div class="abs fx ${o.cls || ""}" data-s="${o.s ?? 0}" data-fx="${o.fx || "rise"}" style="${POS(x, y, w, h)}--d:${o.d || 0}s;${o.style || ""}"${o.attrs ? " " + o.attrs : ""}>${inner}</div>`;
const host = (id, x, y, w, h, o = {}) => `<div id="${id}" class="abs ${o.cls || ""}" style="${POS(x, y, w, h)}${o.style || ""}"${o.attrs ? " " + o.attrs : ""}></div>`;
const cnt = (to, o = {}) => `<span class="cnt num" data-to="${to}" data-dec="${o.dec || 0}" data-pre="${o.pre || ""}" data-suf="${o.suf || ""}" data-s="${o.s || 0}" data-dur="${o.dur || 1300}" data-delay="${o.delay || 0}">${(o.pre || "") + fr(o.from || 0, o.dec || 0) + (o.suf || "")}</span>`;
const legend = (items, id, extra = "") => `<div id="${id}" class="leg abs" data-int style="${extra}">${items.map(([k, label, c]) => `<button data-k="${k}" style="--c:${c}"><i></i>${label}</button>`).join("")}</div>`;
const seqLegend = (id, extra = "") => `<div id="${id}" class="leg abs" data-int style="${extra}">${SEQS.map((q) => `<button data-k="${q}" style="--c:${SC[q]}"><i style="border-radius:${SHP[q] === "c" ? "50%" : SHP[q] === "d" ? "4px;transform:rotate(45deg) scale(.8)" : "8px"}"></i>${q}</button>`).join("")}</div>`;
function wireLegend(root, onToggle, single) {                       // légende cliquable : un clic isole le groupe, un second clic annule
  const bs = [...root.querySelectorAll("button")]; let cur = null;
  bs.forEach((b) => b.addEventListener("click", () => { cur = cur === b.dataset.k ? null : b.dataset.k; bs.forEach((x) => x.classList.toggle("off", !!cur && x.dataset.k !== cur)); onToggle(cur); }));
  return () => { cur = null; bs.forEach((x) => x.classList.remove("off")); onToggle(null); };
}
const N = () => window.NOTES;

// ---------- pictogrammes : un seul style (trait de 2 px, grille de 24), dessinés ici, sans bibliothèque ----------
const ICONS = {
  cpu: '<rect x="6" y="6" width="12" height="12" rx="2"/><rect x="9.5" y="9.5" width="5" height="5" rx=".6"/><path d="M9 3v3M15 3v3M9 18v3M15 18v3M3 9h3M3 15h3M18 9h3M18 15h3"/>',
  help: '<circle cx="12" cy="12" r="9"/><path d="M9.4 9.3a2.7 2.7 0 1 1 3.7 2.5c-.8.4-1.1.9-1.1 1.7"/><path d="M12 17.2v.1"/>',
  gauge: '<path d="M4 17a8.5 8.5 0 1 1 16 0"/><path d="M12 16.5l4-5.5"/><circle cx="12" cy="16.5" r="1.3"/>',
  chart: '<path d="M4 20h16"/><rect x="5" y="11" width="3.5" height="9" rx="1"/><rect x="10.3" y="5" width="3.5" height="15" rx="1"/><rect x="15.6" y="13" width="3.5" height="7" rx="1"/>',
  sliders: '<path d="M4 7h9M17 7h3M4 17h3M11 17h9"/><circle cx="15" cy="7" r="2"/><circle cx="9" cy="17" r="2"/>',
  trend: '<path d="M3 17l6-6 4 4 8-8"/><path d="M15 7h6v6"/>',
  flag: '<path d="M5 21V4"/><path d="M5 4h12l-2.5 4 2.5 4H5"/>',
  bolt: '<path d="M13 2.5L5 13.5h6l-1 8 8-11h-6z"/>',
  layers: '<path d="M12 3l9 5-9 5-9-5z"/><path d="M3 12.5l9 5 9-5"/><path d="M3 17l9 5 9-5"/>',
  target: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.2"/>',
  book: '<path d="M3 5.5h6.5a2.5 2.5 0 0 1 2.5 2.5v12a2.5 2.5 0 0 0-2.5-2.5H3z"/><path d="M21 5.5h-6.5A2.5 2.5 0 0 0 12 8v12a2.5 2.5 0 0 1 2.5-2.5H21z"/>',
  searchminus: '<circle cx="11" cy="11" r="7"/><path d="M20.5 20.5L16 16M8 11h6"/>',
  cube: '<path d="M12 3l8 4.5v9L12 21l-8-4.5v-9z"/><path d="M12 12l8-4.5M12 12v9M12 12L4 7.5"/>',
  repeat: '<path d="M17 3l4 4-4 4"/><path d="M3 11V10a3 3 0 0 1 3-3h15"/><path d="M7 21l-4-4 4-4"/><path d="M21 13v1a3 3 0 0 1-3 3H3"/>',
  clock: '<circle cx="12" cy="13" r="8"/><path d="M12 8.5V13l3 2"/><path d="M9.5 2.5h5"/>',
  shield: '<path d="M12 3l8 3v6c0 4.8-3.3 7.8-8 9-4.7-1.2-8-4.2-8-9V6z"/><path d="M8.5 12.2l2.5 2.5 4.5-5"/>',
  db: '<ellipse cx="12" cy="5.5" rx="7.5" ry="3"/><path d="M4.5 5.5v6c0 1.7 3.4 3 7.5 3s7.5-1.3 7.5-3v-6"/><path d="M4.5 11.5v6c0 1.7 3.4 3 7.5 3s7.5-1.3 7.5-3v-6"/>',
  checkc: '<circle cx="12" cy="12" r="9"/><path d="M8 12.5l3 3 5-6"/>',
  code: '<path d="M8 7l-5 5 5 5M16 7l5 5-5 5M14 4l-4 16"/>',
  hash: '<path d="M9.5 4L7.5 20M16.5 4l-2 16M4 9h16.5M3.5 15H20"/>',
  check: '<path d="M5 12.5l4.5 4.5L19 7"/>',
  cross: '<path d="M6 6l12 12M18 6L6 18"/>',
};
const ico = (n, size = 40, color = "currentColor", sw = 1.9) => `<svg class="ico" viewBox="0 0 24 24" width="${size}" height="${size}" fill="none" stroke="${color}" stroke-width="${sw}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONS[n]}</svg>`;

const stat = (k) => `<span class="stat ${k}">${{ m: "MESURÉ", e: "ESTIMÉ", c: "CALCULÉ", s: "SIMULÉ" }[k]}</span>`;
// répartition équilibrée : Abdelaali jusqu’aux données et au matériel (diapo 9), Mohamed à partir des paramètres (diapo 10)
const IDS_A = ["cover", "plan", "probleme", "etat", "baseline", "apports", "instrumentation", "validation", "materiel"];
const IDS_M = ["protocole", "repro", "carte", "interieur", "courbes_parametres", "sensibilite", "compromis", "modele", "limites", "conclusion", "questions"];

// ================================================================ couverture
SPECS.push({ id: "cover", ch: 0, steps: ["les deux orateurs"],
  html: (c) => {
    const sec = (ids) => ids.reduce((a, id) => a + (c.N.slides[id] ? c.N.slides[id].sec : 0), 0);
    const A = IDS_A, M = IDS_M;
    const fmin = (s) => { const v = Math.round(s / 30) / 2; return fr(v, Number.isInteger(v) ? 0 : 1) + NB + "min"; };
    const spk = (x, n, who, name, topic, col) => card(x, 752, 800, 212, `<div class="abs" style="left:36px;top:30px;width:64px;height:64px;border-radius:50%;background:${col};color:#fff;display:grid;place-items:center;font:700 30px var(--sans)">${who}</div>
      <div class="kick abs" style="left:122px;top:50px;color:${col}">${n} · ≈ ${fmin(sec(who === "A" ? A : M))}</div>
      <div class="abs" style="left:36px;top:112px;font:700 42px/1 var(--display);color:var(--ink)">${name}</div><div class="abs sm" style="left:36px;top:160px;font-size:27px">${topic}</div>`, { s: 1, fx: "pop", d: who === "A" ? 0 : .18, hl: false, style: `border-color:${col}` });
    return `
 <div class="abs fx" data-s="0" data-fx="fade" style="left:128px;top:184px;--d:.2s"><span class="kick">Soutenance · Master S3 · Traitement de données multimédia avancé</span></div>
 <div class="abs" style="left:128px;top:240px;width:1080px;font:800 156px/1.0 var(--display);letter-spacing:-.04em;color:var(--ink)"><span class="ln"><span>Où va l’énergie</span></span><span class="ln"><span>dans <span style="color:var(--violet)">V-PCC</span>${NB}?</span></span></div>
 ${box(128, 604, 1000, 120, `<span class="txt" style="font-size:36px">Une carte de l’énergie et du temps de l’encodeur MPEG TMC2, par étape et par sous-étape.</span>`, { d: .75 })}
 <div class="abs fx" data-s="0" data-fx="fade" style="left:1090px;top:64px;--d:.35s"><div class="glow"></div><canvas id="cvCover" class="abs" style="left:0;top:0"></canvas></div>
 ${box(1050, 84, 330, 64, `<span class="sm" style="font-size:24px;line-height:1.3">illustration schématique,<br>pas une séquence mesurée</span>`, { s: 0, fx: "fade", d: 1.1 })}
 ${spk(128, "Diapos 1 à 9", "A", "Abdelaali ER-RAFIK", "Problème, état de l’art, contribution, données", "var(--violet)")}
 ${spk(952, "Diapos 10 à 20", "M", "Mohamed MOUSSAAIF", "Paramètres, résultats, conclusion et limites", "var(--teal)")}
 ${box(128, 1000, 1200, 40, `<span class="sm">Encadrant : Dr Othmane Alaoui-Fdili · 14 décembre 2026</span>`, { s: 1, fx: "fade", d: .3 })}`;
  },
  init(el) { const cv = el.querySelector("#cvCover"); el._cloud = Scenes.cloud(cv, { w: 720, h: 680, n: 2600, scale: 400, seed: 5, still: PV }); },
  onEnter(el) { el._cloud.start(); }, onLeave(el) { el._cloud.stop(); },
});

// ================================================================ le plan : les six points demandés
SPECS.push({ id: "plan", ch: 0, chip: "Le plan", title: "Le plan : les six points demandés", steps: ["points 1 à 3 et données (Abdelaali)", "paramètres, résultats, conclusion (Mohamed)"],
  html: (c) => {
    const secs = [["Problématique et hypothèse", "question, hypothèses, objectifs, métriques", "diapo 3", ["probleme"]], ["État de l’art et baseline", "travaux proches, codec de référence", "diapos 4–5", ["etat", "baseline"]],
                  ["Contribution et justification", "ce que nous apportons, et pourquoi", "diapos 6–8", ["apports", "instrumentation", "validation"]], ["Protocole et reproductibilité", "données, matériel (A) puis paramètres, conditions (M)", "diapos 9–11", ["materiel", "protocole", "repro"]],
                  ["Résultats et interprétation", "carte, leviers, compromis, modèle", "diapos 12–17", ["carte", "interieur", "courbes_parametres", "sensibilite", "compromis", "modele"]], ["Conclusion et limites", "gains, ce que nous n’affirmons pas", "diapos 18–20", ["limites", "conclusion", "questions"]]];
    const sec = (ids) => ids.reduce((a, id) => a + (c.N.slides[id] ? c.N.slides[id].sec : 0), 0);
    const fm = (s) => { const v = Math.round(s / 30) / 2; return fr(v, Number.isInteger(v) ? 0 : 1) + NB + "min"; };
    const tA = sec(IDS_A), tM = sec(IDS_M);
    const cw = (1664 - 5 * 24) / 6;
    let s = `<svg class="abs fx" data-s="1" data-fx="wipe" style="left:128px;top:402px;overflow:visible" width="1664" height="10"><line x1="0" y1="5" x2="1664" y2="5" stroke="rgba(27,37,89,.18)" stroke-width="4" stroke-dasharray="3 12" stroke-linecap="round"/></svg>`;
    [[0, 3, "A", "Abdelaali", "var(--violet)", tA, 1, "points 1 à 3 + données"], [3, 3, "M", "Mohamed", "var(--teal)", tM, 2, "fin du point 4, 5 et 6"]].forEach(([i0, n, ini, nom, col, mn, st, lab]) => {
      const bx = 128 + i0 * (cw + 24), bw = n * cw + (n - 1) * 24;
      s += card(bx, 252, bw, 84, `<div class="abs" style="left:18px;top:14px;width:56px;height:56px;border-radius:50%;background:${col};color:#fff;display:grid;place-items:center;font:700 28px var(--sans)">${ini}</div>
        <div class="abs" style="left:92px;top:0;height:84px;display:flex;align-items:center;font:650 27px var(--sans);color:var(--ink);white-space:nowrap">${nom} · ${lab} · ≈ ${fm(mn)}</div>`, { s: st, fx: "pop", style: `border-color:${col}` });
      for (let i = i0; i < i0 + n; i++) {
        const x = 128 + i * (cw + 24), t = secs[i];
        s += card(x, 366, cw, 520, `<div class="abs" style="left:24px;top:14px;font:800 118px/1 var(--display);color:${col};letter-spacing:-.05em">${i + 1}</div>
          <div class="abs" style="right:22px;top:30px">${ico(CHAPS[i].icon, 50, col)}</div>
          <div class="abs" style="left:24px;top:150px;width:${cw - 40}px;font:700 28px/1.12 var(--display);color:var(--ink)">${t[0]}</div>
          <div class="abs txt" style="left:24px;top:262px;width:${cw - 40}px;font-size:23px;line-height:1.28">${t[1]}</div>
          <div class="abs kick" style="left:24px;top:420px;font-size:22px;color:${col}">${t[2]}</div>
          <div class="abs kick" style="left:24px;top:458px;font-size:22px;color:var(--mute)">≈ ${fm(sec(t[3]))}</div>`, { s: st, fx: "rise", d: (i - i0) * .14 + .15 });
      }
    });
    return s;
  },
});

// ================================================================ point 1 : problématique et hypothèse
SPECS.push({ id: "probleme", ch: 1, title: "Problématique : où va l’énergie de V-PCC" + NB + "?", steps: ["la question", "hypothèses H1 et H2", "trois objectifs", "métriques principales"],
  html: () => `
 ${card(128, 252, 1010, 330, `<div class="kick" style="margin:28px 40px 0;display:flex;align-items:center;gap:14px">${ico("help", 34, "var(--violet)")}La question</div>
   <div class="abs" style="left:40px;top:84px;width:930px;font:700 45px/1.12 var(--display);color:var(--ink)">Où va l’énergie de l’encodeur de référence de V-PCC, <span style="color:var(--violet)">étape par étape</span>${NB}?</div>
   <div class="abs txt" style="left:40px;top:250px;width:930px;font-size:31px">Peut-on la <b>réduire</b>, et peut-on la <b>prédire</b>${NB}?</div>`, { s: 1, hl: true })}
 ${card(1162, 252, 630, 158, `<div class="abs big" style="left:30px;top:22px;font-size:84px">H1</div><div class="abs txt" style="left:170px;top:20px;width:430px;font-size:28px;line-height:1.25">Quelques étapes dominent, <b>les mêmes pour tout contenu</b>.</div>`, { s: 2, fx: "pop" })}
 ${card(1162, 424, 630, 158, `<div class="abs big" style="left:30px;top:22px;font-size:84px">H2</div><div class="abs txt" style="left:170px;top:20px;width:430px;font-size:28px;line-height:1.25">L’énergie d’une séquence jamais vue se prédit <b>à 25${NB}% près</b>.</div>`, { s: 2, fx: "pop", d: .15 })}
 ${card(128, 606, 820, 334, `<div class="kick" style="margin:28px 36px 0;display:flex;align-items:center;gap:14px">${ico("target", 34, "var(--violet)")}Trois objectifs</div>
   ${[["1", "Une carte de l’énergie par étape et sous-étape"], ["2", "Les effets de quatre paramètres, et des threads"], ["3", "Un modèle de coût, testé honnêtement"]].map(([n, t], i) => `<div class="obj" style="top:${86 + i * 78}px"><b>${n}</b><span>${t}</span></div>`).join("")}`, { s: 3 })}
 ${card(972, 606, 820, 334, `<div class="kick" style="margin:28px 36px 0;display:flex;align-items:center;gap:14px">${ico("gauge", 34, "var(--violet)")}Métriques principales</div>
   ${[["Énergie", "joules (J)"], ["Temps", "secondes (s)"], ["Puissance", "watts (W)"], ["Débit", "bits par point"], ["Qualité de la forme", "PSNR géométrie (dB)"], ["Qualité de la couleur", "PSNR couleur (dB)"]].map(([a, b], i) => `<div class="met" style="left:${36 + (i % 2) * 376}px;top:${86 + Math.floor(i / 2) * 82}px"><b>${a}</b><span>${b}</span></div>`).join("")}`, { s: 4 })}`,
});

// ================================================================ point 2 : état de l'art
SPECS.push({ id: "etat", ch: 2, title: "État de l’art : ce que l’on sait, ce qui manque", steps: ["pipeline V-PCC", "ce que l’on sait", "ce qui manque"],
  html: () => {
    const T = [[0, 0, 92, 66, "#2A78D6"], [100, 0, 72, 44, "#EB6834"], [100, 52, 72, 70, "#1BAF7A"], [0, 74, 46, 62, "#E87BA4"], [54, 74, 38, 62, "#4F46E5"], [0, 0, 0, 0, ""]].slice(0, 5)
      .map((t, i) => `<i style="left:${t[0] + 4}px;top:${t[1] + 6}px;width:${t[2]}px;height:${t[3]}px;background:${t[4]};transition-delay:${i * .12 + .2}s"></i>`).join("");
    const arrow = (d) => `<svg class="arr fx" data-s="1" data-fx="fade" style="--d:${d}s" viewBox="0 0 96 40"><path class="flow" d="M4 20 H76"/><path d="M68 9 L88 20 L68 31" fill="none" stroke="#4B5570" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
    const node = (d, vis, nm, sub) => `<div class="node fx" data-s="1" data-fx="pop" style="--d:${d}s"><div class="vis">${vis}</div><b>${nm}</b><span>${sub}</span></div>`;
    const imgs = `<div class="imgs"><svg viewBox="0 0 150 120" width="150" height="120"><g class="i1"><rect x="0" y="22" width="88" height="88" rx="9" fill="#0B1020"/><rect x="10" y="34" width="26" height="22" rx="4" fill="#fff"/><rect x="44" y="40" width="26" height="34" rx="4" fill="#fff"/><rect x="14" y="70" width="34" height="26" rx="4" fill="#fff"/></g>
      <g class="i2"><rect x="30" y="10" width="88" height="88" rx="9" fill="#fff" stroke="#C9CFE3" stroke-width="3"/><rect x="40" y="22" width="28" height="24" rx="4" fill="#EB6834"/><rect x="74" y="26" width="26" height="32" rx="4" fill="#2A78D6"/><rect x="44" y="62" width="32" height="24" rx="4" fill="#1BAF7A"/></g>
      <g class="i3"><rect x="60" y="0" width="88" height="88" rx="9" fill="#fff" stroke="#C9CFE3" stroke-width="3"/><rect x="70" y="12" width="28" height="24" rx="4" fill="#5B6478"/><rect x="104" y="16" width="26" height="32" rx="4" fill="#8F97A8"/><rect x="74" y="52" width="32" height="24" rx="4" fill="#3C4458"/></g></svg></div>`;
    const film = `<div class="film"><svg class="hm" viewBox="0 0 190 124" width="190" height="124"><rect x="39" y="6" width="112" height="112" rx="9" fill="#0B1020"/><g class="sp l1"><path d="M95 6V118M39 62H151"/></g><g class="sp l2"><path d="M67 6V62M39 34H95M123 62V118M95 90H151"/></g><g class="sp l3"><path d="M53 6V34M39 20H67M137 90V118M123 104H151"/></g><g class="md"><rect x="101" y="12" width="18" height="18" rx="3" fill="#2A78D6"/><rect x="45" y="40" width="16" height="16" rx="3" fill="#1BAF7A"/><rect x="101" y="68" width="18" height="16" rx="3" fill="#EB6834"/><rect x="127" y="94" width="8" height="8" rx="2" fill="#E87BA4"/><rect x="141" y="108" width="6" height="6" rx="2" fill="#E87BA4"/><rect x="43" y="10" width="8" height="8" rx="2" fill="#F5C242"/><rect x="127" y="40" width="18" height="16" rx="3" fill="#4F46E5"/></g></svg></div>`;
    const bits = `<div class="bits"><div>0110 1001 1100<br>1011 0010 0111<br>0101 1110 0001<br>1100 0101 1010<br>0110 1001 1100<br>1011 0010 0111<br>0101 1110 0001<br>1100 0101 1010</div></div>`;
    return `
 <div class="card fx" data-s="0" style="${POS(128, 252, 1664, 380)}">
   <div class="kick abs" style="left:40px;top:26px">Comment V-PCC compresse un nuage de points [1]</div>
   <div class="pipe" id="pipe">
     ${node(.1, `<canvas id="cvPipe"></canvas>`, "Nuage 3D", "points avec position et couleur")}${arrow(.5)}
     ${node(.7, `<div class="tiles">${T}</div>`, "Patches 2D", "projection sur des plans 2D")}${arrow(1.1)}
     ${node(1.3, imgs, "Trois images", "géométrie, attributs, occupation")}${arrow(1.7)}
     ${node(1.9, film, "Encodeur HM", "découpe en blocs, choisit un mode")}${arrow(2.3)}
     ${node(2.5, bits, "Flux compressé", "ce qui est transmis")}
   </div>
 </div>
 ${card(128, 656, 820, 284, `<div class="kick" style="margin:28px 36px 0;display:flex;align-items:center;gap:14px">${ico("book", 34, "var(--violet)")}Ce que l’on sait</div><div class="txt" style="margin:16px 36px 0;font-size:28px;line-height:1.32">• Temps d’une exécution ou d’un outil [2]–[5]<br>• RAPL sur de courts segments de code [8], [9]<br>• G-PCC, autre codec MPEG [6] ; HEVC sur FPGA [7]</div>`, { s: 2 })}
 ${card(972, 656, 820, 284, `<div class="kick" style="margin:28px 36px 0;display:flex;align-items:center;gap:14px">${ico("searchminus", 34, "var(--violet)")}Ce qui manque</div><div class="txt" style="margin:16px 36px 0;font-size:30px;line-height:1.3"><b>L’énergie de TMC2 étape par étape</b> : à notre connaissance, personne ne l’avait mesurée.<br><br>Sans cette carte, on optimise à l’aveugle.</div>`, { s: 3, hl: true })}`;
  },
  init(el) { el._cloud = Scenes.cloud(el.querySelector("#cvPipe"), { w: 210, h: 160, n: 700, scale: 82, seed: 9, still: PV }); },
  onEnter(el) { el._cloud.start(); }, onLeave(el) { el._cloud.stop(); },
  onStep(el, st) { el.querySelector("#pipe").classList.toggle("live", st >= 1); },
});

// ================================================================ point 2 : baseline
SPECS.push({ id: "baseline", ch: 2, title: "Baseline : TMC2 et HM, réglages par défaut", steps: ["le codec de référence", "la configuration de référence", "la règle de comparaison"],
  html: () => `
 ${card(128, 252, 800, 410, `<div class="kick" style="margin:28px 36px 0;display:flex;align-items:center;gap:14px">${ico("cube", 34, "var(--violet)")}Codec de référence</div>
   ${[["Encodeur", "TMC2 v25.0 (commit d47e6ce)"], ["Vidéo", "HM-16.20 + SCM-8.8"], ["Mode", "all-intra, avec perte"], ["Débit", "point de débit r3"], ["Exécution", "un seul thread"]].map(([a, b], i) => `<div class="kv" style="top:${88 + i * 62}px"><span>${a}</span><b>${b}</b></div>`).join("")}`, { s: 1 })}
 ${card(952, 252, 840, 410, `<div class="kick" style="margin:28px 36px 0;display:flex;align-items:center;gap:14px">${ico("sliders", 34, "var(--violet)")}Configuration de référence</div>
   ${[["k", "voisins", 16], ["it.", "itérations de raffinement", 10], ["QP", "géométrie", 24], ["QP", "attribut", 32]].map(([a, b, v], i) => `<div class="tile4" style="left:${36 + (i % 2) * 388}px;top:${92 + Math.floor(i / 2) * 150}px"><em>${a}</em><span>${b}</span><b>${v}</b></div>`).join("")}`, { s: 2, hl: true })}
 ${card(128, 686, 1664, 254, `<div class="kick" style="margin:28px 40px 0;display:flex;align-items:center;gap:14px">${ico("checkc", 34, "var(--violet)")}Règle de comparaison</div>
   ${["même machine, même binaire", "même lot, ordre mélangé", "effets relatifs, par paires"].map((t, i) => `<span class="chipx amb fx" data-s="3" data-fx="pop" style="position:absolute;left:${40 + i * 532}px;top:92px;--d:${i * .12}s;background:#EEF0FF;border-color:#C7C9FF;color:#3730A3;height:60px;width:510px">${t}</span>`).join("")}
   <div class="abs txt" style="left:40px;top:176px;width:1580px;font-size:30px">Chaque effet est une variation <b>par rapport à cette baseline</b>. Jamais de joules comparés d’un lot à l’autre.</div>`, { s: 3, hl: true })}`,
});

// ================================================================ point 3 : contribution et justification
SPECS.push({ id: "apports", ch: 3, title: "Contribution : ce que nous apportons, et pourquoi", steps: ["la carte de l’énergie", "les effets des leviers", "des effets relatifs, par paires", "un modèle de coût honnête"],
  html: () => {
    const T = [["Carte de l’énergie par étape", "Sondes RAPL dans TMC2 (5 fichiers) et HM (21 lignes) : l’énergie de dix étapes et de leurs sous-étapes.", "On ne peut pas optimiser sans savoir où va l’énergie."],
               ["Effets des leviers", "Quatre paramètres, un à la fois, plus les threads : énergie, temps, débit et qualité.", "Isoler l’effet de chaque levier, par rapport à la baseline."],
               ["Un protocole d’effets relatifs", "Cinq lots, ordre mélangé, comparaisons par paires, intervalles de confiance à 95 %.", "Les joules absolus dérivent d’un lot à l’autre, jusqu’à 23 %."],
               ["Un modèle de coût honnête", "Quatre critères fixés à l’avance. M4 est ajouté après coup, et déclaré.", "Tester si le nombre de points suffit à prédire l’énergie (H2)."]];
    return T.map((t, i) => card(128 + (i % 2) * 844, i < 2 ? 252 : 606, 820, 340, `<div class="abs big" style="left:34px;top:14px;font-size:64px">${i + 1}</div>
      <div class="abs" style="left:112px;top:28px;width:680px;font:700 36px/1.1 var(--display);color:var(--ink)">${t[0]}</div>
      <div class="abs kick" style="left:34px;top:104px;font-size:22px">Apport</div><div class="abs txt" style="left:34px;top:138px;width:752px;font-size:27px;line-height:1.28">${t[1]}</div>
      <div class="abs kick" style="left:34px;top:228px;font-size:22px;color:var(--teal)">Pourquoi</div><div class="abs txt" style="left:34px;top:262px;width:752px;font-size:27px;line-height:1.28">${t[2]}</div>`, { s: i + 1, fx: "pop", hl: i === 0 })).join("");
  },
});

// ================================================================ point 3 : la modification (sondes RAPL)
const STG = [["Génération des patches", "patch"], ["Empaquetage"], ["Carte d’occupation"], ["Vidéo d’occupation"], ["Images de géométrie"], ["Images d’attributs"], ["HM occupation"], ["HM géométrie", "geo"], ["HM attributs", "att"], ["Reconstruction"]];
SPECS.push({ id: "instrumentation", ch: 3, title: "Dix étapes mesurées par un compteur d’énergie", steps: ["les dix étapes de TMC2", "mesure : deux lectures RAPL par étape", "sous-étapes et coût des sondes"],
  html: () => {
    const tw = 272, th = 132, gx = 56, X = (i) => 40 + (i % 5) * (tw + gx), Y = (i) => (i < 5 ? 84 : 84 + th + 52);
    const tiles = STG.map((t, i) => `<div class="tile fx ${t[1] ? "t-" + t[1] : ""}" data-s="1" data-fx="pop" style="${POS(X(i), Y(i), tw, th)}--d:${(i % 5) * .09 + (i > 4 ? .5 : 0)}s"><i class="pd a"></i><i class="pd b"></i><span class="no">${String(i + 1).padStart(2, "0")}</span><b class="nm">${t[0]}</b></div>`).join("");
    let ar = `<defs><marker id="ah" markerWidth="5" markerHeight="5" refX="3.6" refY="2.5" orient="auto" markerUnits="strokeWidth"><path d="M0,0 L5,2.5 L0,5z" fill="#4B5570"/></marker></defs>`;
    for (let i = 0; i < 10; i++) { if (i % 5 === 4) continue; ar += `<path d="M${X(i) + tw + 10} ${Y(i) + th / 2} H${X(i + 1) - 12}" stroke="#4B5570" stroke-width="4" fill="none" marker-end="url(#ah)"/>`; }
    const xa = X(4) + tw / 2, xb = X(5) + tw / 2, ya = Y(4) + th, yb = Y(5);
    ar += `<path d="M${xa} ${ya} V${ya + 24} H${xb} V${yb - 8}" stroke="#4B5570" stroke-width="4" fill="none" stroke-linejoin="round" marker-end="url(#ah)"/>`;
    return `
 <div class="card fx" data-s="0" style="${POS(128, 252, 1664, 436)}">
   <div class="kick abs" style="left:40px;top:26px">10 étapes · 3 détaillées ensuite</div>
   <div class="abs fx" data-s="2" data-fx="pop" style="right:40px;top:14px"><span class="chipx amb" style="background:#EEF0FF;border-color:#C7C9FF;color:#3730A3">énergie d’une étape = lecture 2 − lecture 1</span></div>
   <svg class="abs fx" data-s="1" data-fx="wipe" style="left:0;top:0;--d:.3s" width="1664" height="436">${ar}</svg>
   ${tiles}
 </div>
 ${card(128, 710, 820, 230, `<div class="kick" style="margin:26px 36px 0;display:flex;align-items:center;gap:14px">${ico("bolt", 34, "var(--violet)")}Énergie</div><div class="txt" style="margin:10px 36px 0;font-size:27px;line-height:1.3">Compteur RAPL du package, lu avant et après chaque étape par des sondes ajoutées à TMC2 [8], [9]. Énergie d’une étape = compteur à la fin moins compteur au début.</div>`, { s: 2 })}
 ${card(972, 710, 820, 230, `<div class="kick" style="margin:26px 36px 0;display:flex;align-items:center;gap:14px">${ico("layers", 34, "var(--violet)")}Sous-étapes</div><div class="abs fx" data-s="3" data-fx="pop" style="right:34px;top:14px;--d:.3s"><span class="chipx ok">Sondes : +<span class="cnt num" data-to="3.9" data-dec="1" data-suf="${NB}%" data-s="3" data-delay="300">0,0${NB}%</span> d’énergie</span></div><div class="txt" style="margin:36px 36px 0;font-size:29px">Patches : 5 sous-étapes mesurées. HM : 5 catégories par encodage, énergie estimée à partir du temps (échantillonnage toutes les 5${NB}ms).</div>`, { s: 3, hl: true })}`;
  },
  onStep(el, st, o) {
    const tiles = [...el.querySelectorAll(".tile")];
    if (el._stop) { el._stop(); el._stop = null; }
    tiles.forEach((t) => t.classList.remove("pr", "done"));
    if (st >= 2) { if (o.instant) tiles.forEach((t) => t.classList.add("done")); else { el._stop = Scenes.chain(tiles, "pr", 330, 520); setTimeout(() => { if (el._stop) tiles.forEach((t) => t.classList.add("done")); }, tiles.length * 330 + 500); } }
  },
});

// ================================================================ point 3 : justification de la mesure
SPECS.push({ id: "validation", ch: 3, title: "Justification : peut-on se fier à la mesure" + NB + "?", steps: ["les sondes ajoutent peu", "la réplication entre lots", "la validation interne", "la limite : jamais de joules entre lots"],
  html: () => {
    const q = (x, y, s, inner, o = {}) => card(x, y, 820, 316, inner, Object.assign({ s, fx: "pop" }, o));
    return q(128, 252, 1, `<div class="big" style="margin:22px 34px 0;font-size:104px">${cnt(3.9, { dec: 1, pre: "+", suf: NB + "%", s: 1 })}</div><div class="sm" style="margin:10px 34px 0;width:330px;font-size:26px">d’énergie ajoutée par les sondes (+3,4${NB}% de temps), flux binaires identiques</div>${host("hOver", 372, 30, 440, 250)}`)
      + q(972, 252, 2, `<div class="big" style="margin:22px 34px 0;font-size:104px">${cnt(31, { s: 2 })} / 32</div><div class="sm" style="margin:10px 34px 0;width:340px;font-size:26px">effets de même signe entre deux lots indépendants (r${NB}=${NB}0,96)</div>${host("hDots1", 410, 70, 368, 184)}`)
      + q(128, 592, 3, `<div class="big" style="margin:22px 34px 0;font-size:104px">${cnt(61, { s: 3 })} / 64</div><div class="sm" style="margin:10px 34px 0;width:360px;font-size:26px">prédictions sous-étape → encodage dans l’IC à 95${NB}% (pente 1,02)</div>${host("hDots2", 400, 92, 396, 99)}`)
      + q(972, 592, 4, `<div class="big" style="margin:22px 34px 0;font-size:104px;color:var(--amber)">Jamais</div><div class="sm" style="margin:10px 34px 0;font-size:27px">de joules comparés d’un lot à l’autre : ils dérivent jusqu’à <b>23${NB}%</b></div>
        <div class="gauge" style="left:34px;top:232px;width:752px;--w:${(23 / 25 * 100).toFixed(0)}%"><i></i><span>0</span><em>23${NB}%</em><span style="right:0;left:auto">25${NB}%</span></div>`, { warn: false, style: "border-color:#F59E0B" })
      + box(128, 920, 1664, 40, `<span class="sm" style="font-size:25px">Lot E : 24 encodages appariés · réplication : lots A et C · validation interne : lot B, 64 cellules · flux identiques : 160/160 cellules du lot C</span>`, { s: 4, fx: "fade" });
  },
  init(el, c) {
    el._ov = Charts.overhead(el.querySelector("#hOver"), c.D, 440, 250);
    el._d1 = Charts.dots(el.querySelector("#hDots1"), 32, 31, 8, "#0F766E", 46);
    el._d2 = Charts.dots(el.querySelector("#hDots2"), 64, 61, 16, "#0F766E", 24.75);
  },
  onStep(el, st) { el._ov.go(st >= 1); el._d1.go(st >= 2); el._d2.go(st >= 3); },
});

// ================================================================ point 4 : données et matériel
SPECS.push({ id: "materiel", ch: 4, title: "Données et matériel", steps: ["les quatre séquences", "le matériel", "capteur et logiciel"],
  html: () => {
    const S = [["longdress", 857966], ["loot", 805285], ["redandblack", 757691], ["soldier", 1089091]], gp = (n) => n.toLocaleString("fr-FR").replace(/\s/g, " ");
    return card(128, 252, 800, 688, `<div class="kick" style="margin:28px 36px 0;display:flex;align-items:center;gap:14px">${ico("cube", 34, "var(--violet)")}Quatre séquences MPEG 8i</div>
      ${S.map(([n, v], i) => `<div class="abs mono" style="left:36px;top:${96 + i * 100}px;font:600 26px var(--mono);color:var(--ink)">${n}</div><div class="bar2" style="left:36px;top:${136 + i * 100}px;--w:${(v / 1089091 * 550).toFixed(0)}px;background:${SC[n]}"></div><div class="abs num" style="left:${36 + 592}px;top:${126 + i * 100}px;font:600 26px var(--sans);color:var(--soft);white-space:nowrap">${gp(v)}</div>`).join("")}
      <div class="abs txt" style="left:36px;top:520px;width:728px;font-size:28px;line-height:1.36">Une trame chacune, résolution 1024³.<br><b>all-intra, avec perte</b> : chaque image codée seule.<br>Nombre de points : de 757 000 à 1,09 million.</div>`, { s: 1 })
      + card(952, 252, 840, 440, `<div class="kick" style="margin:28px 36px 0;display:flex;align-items:center;gap:14px">${ico("cpu", 34, "var(--violet)")}Matériel</div>
      ${[["Processeur", "AMD Ryzen 5 5600H (Zen 3)"], ["Cœurs", "6 cœurs, 12 threads, 45 W de TDP"], ["Mémoire", "environ 15 Gio"], ["Système", "Fedora 44, noyau Linux"], ["Alimentation", "secteur, profil balanced"], ["Repos", "package à 3,3–3,5 W"]].map(([a, b], i) => `<div class="kv" style="top:${82 + i * 56}px"><span>${a}</span><b style="font-size:26px">${b}</b></div>`).join("")}`, { s: 2, hl: true })
      + card(952, 716, 840, 224, `<div class="kick" style="margin:26px 36px 0;display:flex;align-items:center;gap:14px">${ico("bolt", 34, "var(--violet)")}Capteur et logiciel</div>
      <div class="txt" style="margin:14px 36px 0;font-size:27px;line-height:1.34">RAPL (package), lu directement, sans sudo<br>TMC2 v25.0 + HM-16.20, un seul thread<br>Empreinte SHA-256 du binaire, par lot</div>`, { s: 3 });
  },
});

// ================================================================ point 4 : paramètres, conditions et lots
SPECS.push({ id: "protocole", ch: 4, title: "Paramètres, conditions et lots d’essais", steps: ["quatre paramètres, un à la fois", "les conditions d’essai", "cinq lots indépendants"],
  html: () => `
 ${card(128, 252, 840, 400, `<div class="kick" style="margin:28px 36px 0;display:flex;align-items:center;gap:14px">${ico("sliders", 34, "var(--violet)")}Paramètres balayés, un à la fois</div>
   <div class="prow head" style="top:84px"><span>paramètre</span><span>domaine</span><span>valeurs</span><span>réf.</span></div>
   ${[["k (voisins)", "5 → 64", "9", "16"], ["itérations", "1 → 50", "9", "10"], ["QP géométrie", "−12 → 38", "11", "24"], ["QP attribut", "−12 → 48", "11", "32"]].map((r, i) => `<div class="prow" style="top:${142 + i * 62}px">${r.map((x, j) => j === 3 ? `<span><i>${x}</i></span>` : `<span>${x}</span>`).join("")}</div>`).join("")}`, { s: 1 })}
 ${card(128, 676, 840, 264, `<div class="kick" style="margin:24px 36px 0;display:flex;align-items:center;gap:14px">${ico("shield", 34, "var(--violet)")}Conditions</div>
   ${["ordre mélangé", "pause de 120 s", "effets par paires", "IC 95 % et Holm", "même binaire par lot (SHA-256)"].map((t, i) => `<span class="chipx fx" data-s="2" data-fx="pop" style="position:absolute;left:${36 + (i % 2) * 388}px;top:${84 + Math.floor(i / 2) * 58}px;--d:${i * .1}s;width:${i === 4 ? 764 : 376}px;height:50px;font-size:24px;background:#EEF0FF;border-color:#C7C9FF;color:#3730A3">${t}</span>`).join("")}`, { s: 2 })}
 ${card(992, 252, 800, 688, `<div class="kick" style="margin:28px 36px 0;display:flex;align-items:center;gap:14px">${ico("repeat", 34, "var(--violet)")}Cinq lots · 1008 encodages</div>${host("hLots", 20, 100, 760, 500)}`, { s: 3, hl: true })}`,
  init(el, c) { el._lots = Charts.lots(el.querySelector("#hLots"), c.D); },
  onStep(el, st) { el._lots.go(st >= 3); },
});

// ================================================================ point 4 : reproductibilité et statut des résultats
SPECS.push({ id: "repro", ch: 4, title: "Reproductibilité et statut de chaque résultat", steps: ["ce qui est public", "mesuré, estimé, calculé"],
  html: () => `
 ${card(128, 252, 760, 688, `<div class="kick" style="margin:28px 36px 0;display:flex;align-items:center;gap:14px">${ico("db", 34, "var(--violet)")}Ce qui est public</div>
   ${[["db", "1008 encodages bruts"], ["code", "patch : 5 fichiers TMC2, 21 lignes dans HM"], ["checkc", "415 tests (7 sautés)"], ["hash", "empreinte SHA-256 des 4 nuages et du binaire, par lot"]].map(([ic, t], i) => `<div class="rp" style="top:${92 + i * 108}px">${ico(ic, 44, "var(--violet)")}<span>${t}</span></div>`).join("")}
   <div class="abs" style="left:36px;right:36px;top:540px;background:#FEF3C7;border:2px solid #F59E0B;border-radius:20px;padding:16px 22px;font:650 26px/1.3 var(--sans);color:#92400E">Non rejoué : la compilation de l’encodeur depuis un clone propre.</div>`, { s: 1 })}
 ${card(912, 252, 880, 688, `<div class="kick" style="margin:28px 36px 0;display:flex;align-items:center;gap:14px">${ico("shield", 34, "var(--violet)")}Mesuré · estimé · calculé</div>
   ${[["m", "énergie et temps par étape (RAPL), sous-étapes des patches, effets des paramètres, threads, coût des sondes"], ["e", "énergie des sous-étapes de HM : partage selon le temps (échantillon de 5 ms)"], ["c", "effets relatifs, intervalles de confiance, erreurs des modèles (validation croisée)"], ["s", "rien n’est simulé"]].map(([k, t], i) => `<div class="stt fx" data-s="2" data-fx="left" style="top:${92 + i * 144}px;--d:${i * .15}s">${stat(k)}<span>${t}</span></div>`).join("")}`, { s: 2, hl: true })}`,
});

// ================================================================ point 5 : la carte de l'énergie
SPECS.push({ id: "carte", ch: 5, title: "Trois étapes portent 94–96" + NB + "% de l’énergie", steps: ["la carte : énergie", "le même trio pour le temps"],
  html: () => `
 ${card(128, 252, 1664, 632, `<div id="lgCarte" class="leg abs" data-int style="left:34px;top:20px;font-size:24px;gap:22px"></div>
   <div class="abs fx" data-s="1" data-fx="pop" style="right:40px;top:14px;--d:.9s"><span class="chipx" style="background:#E7EEFB;border-color:#B8D0F4;color:#1F5FB0">3 premières : <b>94–96${NB}%</b> de l’énergie</span></div>
   ${host("hCarte", 14, 80, 1640, 560)}`, { s: 0 })}
 ${box(128, 898, 1664, 70, `${stat("m")} <span class="sm" style="font-size:25px;margin-left:10px">Baseline, lot A, 20 encodages par séquence · part de chaque étape dans l’énergie des dix étapes · RAPL</span>`, { s: 1, fx: "fade", d: .5 })}`,
  init(el, c) {
    const ch = Charts.carte(el.querySelector("#hCarte"), c.D); el._c = ch;
    const lg = el.querySelector("#lgCarte"); lg.innerHTML = ch.G.map((g) => `<button data-k="${g.k}" style="--c:${COL[g.k]}"><i></i>${g.n}</button>`).join("");
    el._lg = wireLegend(lg, (k) => ch.focus(k));
  },
  onStep(el, st) { el._c.go(1, st >= 1); el._c.go(2, st >= 2); if (st < 1) el._lg(); },
});

// ================================================================ point 5 : à l'intérieur des étapes
SPECS.push({ id: "interieur", ch: 5, title: "À l’intérieur : la décision de mode domine HM", steps: ["génération des patches (mesurée)", "encodage HM (estimé)", "décision de mode, patches"],
  html: () => `
 ${seqLegend("lgSeq", `left:128px;top:236px;z-index:5`)}
 ${box(1010, 238, 782, 40, `<span class="sm" style="font-size:22px;line-height:1.2">barre = moyenne · point = séquence · hachuré = &lt; 10 ms</span>`, { s: 0, fx: "fade", d: .5 })}
 ${card(128, 296, 800, 440, `<div class="kick" style="margin:22px 28px 0;font-size:24px">(a) Patches</div><span class="abs" style="right:24px;top:14px">${stat("m")}</span>${host("hSP", 0, 62, 800, 380)}`, { s: 1 })}
 ${card(952, 296, 840, 440, `<div class="kick" style="margin:22px 28px 0;font-size:24px;color:#C2410C">(b) Encodage HM</div><span class="abs" style="right:24px;top:14px">${stat("e")}</span>${host("hSH", 20, 62, 800, 380)}`, { s: 2 })}
 ${card(128, 756, 1664, 190, `<div class="abs" style="left:36px;top:26px;width:760px"><div class="txt" style="font-size:33px;line-height:1.25"><b>Décision de mode de HM : ${cnt(64, { s: 3 })}–${cnt(67, { s: 3, delay: 150 })}${NB}% de l’énergie de HM</b>, soit <b style="color:var(--teal)">${cnt(38, { s: 3, delay: 300 })}–${cnt(47, { s: 3, delay: 450 })}${NB}% des dix étapes</b></div><div class="leg" style="margin-top:12px;font-size:24px;gap:26px;flex-wrap:nowrap"><span style="display:inline-flex;align-items:center;gap:10px"><i style="width:22px;height:22px;border-radius:6px;background:#0F766E;display:block"></i>décision de mode</span><span style="display:inline-flex;align-items:center;gap:10px"><i style="width:22px;height:22px;border-radius:6px;background:#2A78D6;display:block"></i>génération des patches</span></div><div class="sm" style="font-size:24px;margin-top:4px">colonnes : part des dix étapes (%), lot C</div></div>
   ${host("hDuel", 790, 8, 860, 170)}
   <div class="abs sm" style="left:790px;top:2px;font-size:24px;display:none"></div>`, { s: 3, hl: true })}
 ${box(1100, 738, 690, 20, ``, { s: 3 })}`,
  init(el, c) {
    el._p = Charts.sous(el.querySelector("#hSP"), c.D, "patches"); el._h = Charts.sous(el.querySelector("#hSH"), c.D, "hm"); el._d = Charts.duelCols(el.querySelector("#hDuel"), c.D, 860, 170);
    el._lg = wireLegend(el.querySelector("#lgSeq"), (k) => { el._p.focus(k); el._h.focus(k); });
  },
  onStep(el, st) { el._p.go(st >= 1); el._h.go(st >= 2); el._d.go(st >= 3); if (st < 1) el._lg(); },
});

// ================================================================ point 5 : énergie et qualité sur toute la plage des paramètres
const SWEEP_PANELS = [
  { key: "nnNormalEstimation", label: "Nombre de voisins k", color: COL.patch, log: true, ticks: [5, 8, 16, 32, 64] },
  { key: "iterationCountRefineSegmentation", label: "Itérations de raffinement", color: COL.patch, log: true, open: true, ticks: [1, 2, 5, 10, 20, 50] },
  { key: "geometryQP", label: "QP de géométrie", color: COL.geo, ticks: [-12, 10, 24, 38] },
  { key: "attributeQP", label: "QP d’attribut", color: COL.att, ticks: [-12, 16, 32, 48] },
];
SPECS.push({ id: "courbes_parametres", ch: 5, title: "Énergie et qualité selon les quatre paramètres",
  steps: ["nombre de voisins k", "itérations de raffinement", "QP de géométrie", "QP d’attribut"],
  html: () => `
 ${box(128, 212, 1664, 40, `<span class="sm" style="font-size:25px">Lot C · moyenne des quatre séquences, trois blocs · un paramètre à la fois</span>`, { fx: "fade" })}
 ${SWEEP_PANELS.map((p, i) => card(128 + i % 2 * 844, 266 + Math.floor(i / 2) * 332, 820, 312,
   `<div class="abs" style="left:28px;top:15px;display:flex;align-items:center;gap:14px;font:700 30px var(--display);color:var(--ink)">
      <span style="width:14px;height:14px;border-radius:50%;background:${p.open ? "#fff" : p.color};border:3px solid ${p.color}"></span>${p.label}
    </div>${host("hSweep" + i, 20, 52, 780, 244)}`, { s: i + 1, cls: "sweep-card" })).join("")}
 ${box(128, 928, 1664, 46, `<div class="sm" style="display:flex;align-items:center;gap:32px;font-size:24px">
    <span><b style="color:${COL.geo}">●</b> PSNR géométrie</span><span><b style="color:${COL.att}">◇</b> PSNR couleur Y</span>
    <span>Pointillés&nbsp;: réglage de référence</span><span>k et itérations en échelle log.</span><span>Échelles PSNR par paramètre</span></div>`, { s: 1, fx: "fade" })}`,
  init(el, c) {
    const metrics = ["E", "dE", "dPg", "dPy"];
    const series = SWEEP_PANELS.map(({ key }) => {
      const rows = SEQS.map((q) => new Map(c.D.courbes[q][key].map((p) => [p.v, p])));
      return [...rows[0].keys()].sort((a, b) => a - b).map((v) => ({ v,
        ...Object.fromEntries(metrics.map((metric) => [metric, mean(rows.map((r) => r.get(v)[metric]))])),
      }));
    });
    const energies = series.flatMap((points) => points.map((p) => p.E));
    const bounds = [Math.floor((Math.min(...energies) - 10) / 50) * 50, Math.ceil((Math.max(...energies) + 10) / 50) * 50];
    el._sweeps = SWEEP_PANELS.map((p, i) => Charts.energieQualite(el.querySelector("#hSweep" + i), series[i], p, c.D.ref_vals[p.key], bounds));
  },
  onStep(el, st) { el._sweeps.forEach((chart, i) => chart.go(st > i)); },
});

// ================================================================ point 5 : le levier k, par rapport à la baseline
SPECS.push({ id: "sensibilite", ch: 5, title: "Réduire k de 16 à 8 économise de l’énergie", steps: ["sensibilité aux quatre paramètres", "le levier k : explorateur", "intervalle de confiance"],
  html: () => `
 ${card(128, 252, 880, 688, `<div class="kick" style="margin:26px 36px 0;font-size:24px">Sensibilité aux quatre paramètres</div><span class="abs" style="right:28px;top:20px">${stat("m")}</span>${host("hSens", 40, 84, 800, 590)}`, { s: 1 })}
 ${card(1032, 252, 760, 688, `<div class="kick" style="margin:26px 34px 0;font-size:24px">Explorateur : énergie selon k</div><span class="abs" style="right:26px;top:20px">${stat("m")}</span>
   <div class="abs" style="left:34px;top:82px;width:344px"><div class="big num" id="kdE" style="font-size:52px;white-space:nowrap"></div><div class="sm" style="font-size:24px;margin-top:8px">Énergie de l’encodeur<br>k = <b id="kk"></b> comparé à 16</div></div>
   <div class="abs num" style="right:30px;top:84px;width:330px;display:grid;grid-template-columns:auto 1fr;gap:10px 16px;font:500 23px/1.2 var(--sans);color:var(--soft);white-space:nowrap">
      <span>Débit</span><b id="kdB" style="color:var(--ink);text-align:right"></b>
      <span>ΔPSNR géom.</span><b id="kdP" style="color:var(--ink);text-align:right"></b>
      <span>ΔPSNR Y</span><b id="kdY" style="color:var(--ink);text-align:right"></b></div>
   ${host("hK", 28, 240, 700, 290)}
   <div class="abs" data-int style="left:34px;top:538px;width:692px"><input id="kRange" type="range" min="0" max="8" step="1" value="4"/><div id="kTicks" style="display:flex;justify-content:space-between;font:600 24px var(--mono);color:var(--mute);margin-top:12px"></div></div>
   ${box(34, 600, 692, 52, `<span style="font:650 25px/1.25 var(--sans);color:#92400E">L’IC à 95${NB}% exclut zéro sur 2 séquences sur 4. Comparaison à QP fixé.</span>`, { s: 3, fx: "pop", style: "background:#FEF3C7;border:2px solid #F59E0B;border-radius:18px;padding:7px 16px;height:auto;width:692px" })}`, { s: 2, hl: true })}`,
  init(el, c) {
    el._s = Charts.sensibilite(el.querySelector("#hSens"), c.D, 800);
    const kc = el._k = Charts.kcurve(el.querySelector("#hK"), c.D, 700, 290), rg = el.querySelector("#kRange");
    el.querySelector("#kTicks").innerHTML = kc.vs.map((v) => `<span style="${v === 16 ? "color:var(--ink);font-weight:700" : ""}">${v}</span>`).join("");
    const upd = (i) => { const r = kc.set(i); rg.value = i; rg.style.setProperty("--p", (i / (kc.vs.length - 1) * 100) + "%");
      el.querySelector("#kdE").textContent = frEffet(r.dE) + NB + "%"; el.querySelector("#kk").textContent = r.k;
      el.querySelector("#kdB").textContent = frEffet(r.dB) + NB + "%";
      el.querySelector("#kdP").textContent = frEffet(r.dPg) + NB + "dB";
      el.querySelector("#kdY").textContent = frEffet(r.dPy) + NB + "dB";
      el.querySelector("#kdE").style.color = r.dE < 0 ? "var(--teal)" : r.dE > 0 ? "var(--amber)" : "var(--ink)"; };
    el._upd = upd; rg.addEventListener("input", () => upd(+rg.value)); upd(kc.i16);
  },
  onStep(el, st, o) {
    el._s.go(st >= 1); el._k.go(st >= 2); clearTimeout(el._t);
    const i8 = el._k.vs.indexOf(8), i16 = el._k.i16;
    if (st >= 2) { if (o.instant) el._upd(i8); else { el._upd(i16); el._t = setTimeout(() => el._upd(i8), 1500); } } else el._upd(i16);
  },
});

// ================================================================ point 5 : compromis énergie, temps, débit, qualité
SPECS.push({ id: "compromis", ch: 5, title: "Compromis : énergie, temps, débit, qualité", steps: ["k et les itérations", "les deux QP", "bilan des compromis"],
  html: (c) => {
    const R = c.D.compromis, cols = [["Énergie (%)", 490], ["Temps (%)", 720], ["Débit (%)", 950], ["ΔPSNR géom. (dB)", 1180], ["ΔPSNR Y (dB)", 1410]];
    const cls = (v, th) => (v <= -th ? "g" : v >= th ? "r" : "n"), clsq = (v) => (v <= -.1 ? "r" : v >= .1 ? "g" : "n");
    let s = card(128, 252, 1664, 484, `<span class="abs" style="right:28px;top:22px">${stat("m")}</span>
      <div class="kick abs" style="left:36px;top:30px;font-size:21px">Moyenne appariée des 4 séquences · réf. : k 16, 10 itérations, QP 24 / 32, 1 thread</div>
      ${cols.map(([t, x]) => `<div class="abs kick" style="left:${x}px;top:84px;width:210px;text-align:center;font-size:19px;letter-spacing:.05em;color:var(--mute)">${t}</div>`).join("")}
      <div class="abs" style="left:36px;right:36px;top:122px;height:2px;background:rgba(27,37,89,.14)"></div>`, { s: 0 });
    R.forEach((r, i) => {
      const st = i < 2 ? 1 : 2, y = 136 + i * 80;
      const cells = [[r.E, cls(r.E, 1)], [r.T, cls(r.T, 1)], [r.B, cls(r.B, 1.5)], [r.Pg, clsq(r.Pg)], [r.Py, clsq(r.Py)]];
      s += `<div class="abs fx" data-s="${st}" data-fx="rise" style="left:164px;top:${252 + y}px;width:1592px;height:64px;--d:${(i % 2) * .12}s"><div class="abs" style="left:0;top:0;height:64px;display:flex;align-items:center;font:650 29px var(--sans);color:var(--ink)">${r.label}</div>
        ${cells.map(([v, k], j) => `<div class="cell ${k}" style="left:${cols[j][1] - 36}px">${frEffet(v)}</div>`).join("")}</div>`;
    });
    s += box(164, 700, 1592, 32, `<span class="sm" style="font-size:23px">Lot C · énergie et temps de l’encodeur</span>`, { s: 1, fx: "fade" });
    s += card(128, 758, 1664, 98, `<div class="abs txt" style="left:40px;top:0;width:1584px;height:98px;display:flex;align-items:center;font-size:29px;line-height:1.24"><span><b style="color:var(--teal)">k = 8</b> économise de l’énergie avec un PSNR quasi stable. Les <b>QP</b> échangent qualité, débit et énergie.</span></div>`, { s: 3, hl: true });
    return s;
  },
});

// ================================================================ point 5 : le modèle de coût
const MODELS = [["M0", "M0 naïf", "#B9B8B0"], ["M1", "M1 linéaire", "#E0A000"], ["M2", "M2 par étape", "#4A3AA7"], ["M3", "M3 boosting", "#E87BA4"], ["M4", "M4 (a posteriori)", "#2A78D6"]];
SPECS.push({ id: "modele", ch: 5, title: "Le modèle prévu échoue ; M4 est conçu après coup", steps: ["les erreurs des cinq modèles", "les quatre critères", "pourquoi, et ce qu’est M4"],
  html: () => `
 ${card(128, 252, 1060, 688, `${legend(MODELS.map(([k, l, c]) => [k, l, c]), "lgMod", "left:30px;top:18px;gap:14px;font-size:24px")}${host("hMod", 18, 78, 1030, 520)}
   <div class="abs" style="left:30px;right:30px;top:620px;display:flex;align-items:center;gap:16px">${stat("c")}<span class="sm" style="font-size:25px;line-height:1.25;white-space:nowrap">validation croisée : séquence tenue à part</span></div>`, { s: 1 })}
 ${card(1212, 252, 580, 300, `<div class="kick" style="margin:26px 32px 0;font-size:24px">Critères fixés à l’avance</div>
   <div class="abs" style="left:32px;top:76px;display:grid;grid-template-columns:1fr 1fr;gap:14px;width:516px">${[["C1", 0], ["C2", 0], ["C3", 0], ["C4", 1]].map(([c, ok], i) => `<span class="chipx ${ok ? "ok" : "bad"} fx" data-s="2" data-fx="pop" style="--d:${i * .12}s;height:62px">${ico(ok ? "check" : "cross", 30, "currentColor", 2.6)}${c} · ${ok ? "tenu" : "échec"}</span>`).join("")}</div>
   <div class="abs sm" style="left:32px;top:226px;width:516px;font-size:24px;line-height:1.3">C1 battre M0 · C2 MAPE < 25${NB}% par étape · C3 classement juste · C4 signes attendus</div>`, { s: 2 })}
 ${card(1212, 576, 580, 364, `<div class="kick" style="margin:24px 32px 0;font-size:24px">Pourquoi</div><div class="txt" style="margin:10px 32px 0;font-size:26px;line-height:1.3">Le raffinement varie d’un facteur <b>8,5</b> entre séquences de taille voisine : le nombre de points ne suffit pas. <b>H2 est rejetée.</b></div>
   <div class="abs" style="left:32px;right:32px;bottom:26px;background:#FEF3C7;border:2px solid #F59E0B;border-radius:20px;padding:12px 18px;font:650 24px/1.28 var(--sans);color:#92400E">M4 (hachuré) : 1,6–2,9${NB}%, mais conçu après avoir vu les données</div>`, { s: 3, hl: true })}`,
  init(el, c) {
    const ch = el._g = Charts.groups(el.querySelector("#hMod"), { id: "mod", w: 1030, h: 520, ymax: 52, ytick: 10, threshold: 25, thrLabel: "seuil de 25 % fixé à l’avance (H2)",
      series: MODELS.map(([k, l, col]) => ({ key: k, label: l, color: col, hatch: k === "M4", label_on: k === "M4", vals: c.D.modeles[k] })) });
    el._lg = wireLegend(el.querySelector("#lgMod"), (k) => MODELS.forEach(([m]) => ch.toggle(m, !!k && m !== k)));
  },
  onStep(el, st) { el._g.go(st >= 1); if (st < 1) el._lg(); },
});

// ================================================================ point 6 : limites
SPECS.push({ id: "limites", ch: 6, title: "Limites : ce que l’étude permet, et ne permet pas", steps: ["nous affirmons", "nous n’affirmons pas"],
  html: () => {
    const L = [["Nous affirmons", "var(--teal)", 1, "ok", ["Trois étapes dominent l’énergie, les mêmes sur 4 séquences (H1).", "La mesure est reproductible : effets répliqués, flux identiques.", `Les sondes coûtent peu : +3,9${NB}% d’énergie.`, "Le nombre de points ne suffit pas à prédire le coût (H2 rejetée a priori)."]],
      ["Nous n’affirmons pas", "var(--amber)", 2, "wa", ["Des joules absolus fiables : RAPL est modélisé sur AMD (Zen 2 [10] ; notre Zen 3 peut l’être).", "Une généralisation : 1 portable, 4 séquences, 1 trame, all-intra, 1 thread.", "La précision de M4 sur une nouvelle séquence. Le modèle a été conçu a posteriori.", `Le gain de k${NB}=${NB}8 à qualité égale : BD-rate non réalisé.`]]];
    return L.map(([t, col, s, ic, items], i) => card(128 + i * 844, 252, 820, 688, `<div class="abs" style="left:38px;top:30px;font:700 44px var(--display);color:${col}">${t}</div>` + items.map((x, j) => `<div class="li fx" data-s="${s}" data-fx="left" style="top:${120 + j * 138}px;--d:${.25 + j * .22}s"><i class="ic ${ic}"></i><span>${x}</span></div>`).join(""), { s, hl: false, style: `border-color:${col}` })).join("");
  },
});

// ================================================================ point 6 : conclusion
SPECS.push({ id: "conclusion", ch: 6, title: "Trois étapes portent l’énergie ;\nla décision de mode de HM est une cible stable", steps: ["les trois résultats", "à retenir : la décision de mode de HM", "la suite"],
  html: () => `
 ${[["94–96", "de l’énergie dans trois étapes : patches, HM géométrie, HM attributs", [94, 96], 0], ["−3,7", "d’énergie en passant k de 16 à 8, à QP fixé", [-3.7], 1], ["1,6–2,9", "d’erreur de M4 sur l’énergie, après calibration (a posteriori)", [1.6, 2.9], 2]].map(([big, txt, vals, i]) =>
   card(912, 336 + i * 164, 880, 144, `<div class="abs big" style="left:34px;top:0;height:144px;display:flex;align-items:center;font-size:62px;color:var(--teal)">${vals.length === 2 ? cnt(vals[0], { s: 1, dec: big.includes(",") ? 1 : 0, delay: i * 150 }) + "–" + cnt(vals[1], { s: 1, dec: big.includes(",") ? 1 : 0, delay: i * 150 + 100 }) : cnt(vals[0], { s: 1, dec: 1, delay: i * 150 })}<span style="font-size:48px">${NB}%</span></div><div class="abs txt" style="left:350px;top:0;width:500px;height:144px;display:flex;align-items:center;font-size:29px">${txt}</div>`, { s: 1, d: i * .15, fx: "pop" })).join("")}
 ${card(128, 336, 760, 474, `<div class="kick" style="margin:30px 44px 0">À retenir</div><div class="abs big" style="left:40px;top:70px;font-size:150px;white-space:nowrap">${cnt(38, { s: 2 })}–${cnt(47, { s: 2, delay: 200 })}<span style="font-size:96px">${NB}%</span></div>
   <div class="abs txt" style="left:44px;top:250px;width:680px;font-size:33px;line-height:1.3">de l’énergie des dix étapes : <b>la décision de mode de HM</b>.</div>
   <div class="abs sm" style="left:44px;top:352px;width:680px;font-size:27px">Plus que toute la génération des patches, sur chacune des quatre séquences. Sa part dans HM est la même partout (64–67${NB}%).</div>`, { s: 2, hl: true, fx: "pop", style: "border-width:3px" })}
 ${card(128, 834, 1664, 110, `<div class="abs txt" style="left:44px;top:0;height:110px;width:1580px;display:flex;align-items:center;font-size:29px;line-height:1.25"><span><b style="color:var(--teal);font-family:var(--mono);letter-spacing:.1em">SUITE</b>  Évaluer M4 sur une séquence indépendante et mesurer sur une seconde machine avec un wattmètre. Comparer k à qualité égale et expliquer le coût du raffinement.</span></div>`, { s: 3, hl: true })}`,
});

// ================================================================ questions
SPECS.push({ id: "questions", ch: 6, chip: "Discussion", steps: [],
  html: () => `
 ${box(128, 150, 700, 40, `<span class="kick">Discussion</span>`, { fx: "fade", d: .2 })}
 <div class="abs" style="left:128px;top:204px;width:1500px;font:800 176px/.98 var(--display);letter-spacing:-.04em;color:var(--ink)"><span class="ln"><span>Merci.</span></span><span class="ln"><span>Questions${NB}?</span></span></div>
 ${box(128, 566, 1600, 50, `<span class="txt" style="font-size:33px">Code, données et article : github.com/Abdelali-ErRafik/vpcc-energymap-project</span>`, { d: .8 })}
 ${[["1008", 1008, "encodages bruts publiés"], ["415", 415, "tests automatisés"], ["21", 21, "lignes ajoutées dans HM"], ["4", 4, "nuages identifiés par <span class=\"nw\">SHA-256</span>"]].map(([t, v, l], i) => card(128 + i * 422, 650, 398, 196, `<div class="abs" style="right:26px;top:26px">${ico(["db", "checkc", "code", "hash"][i], 46, "var(--teal)")}</div><div class="abs big" style="left:30px;top:16px;font-size:78px;color:var(--ink)">${cnt(v, { delay: 400 + i * 120 })}</div><div class="abs sm" style="left:30px;top:116px;width:340px;font-size:26px">${l}</div>`, { fx: "pop", d: .9 + i * .1 })).join("")}
 ${box(128, 884, 1664, 70, `<span class="sm" style="font-size:28px"><b style="font-family:var(--mono);color:var(--violet)">Q</b> : fiche questions-réponses · <b style="font-family:var(--mono);color:var(--violet)">A</b> : diapositives de secours (threads, M4)</span>`, { fx: "fade", d: 1.6 })}`,
});

// ================================================================ références
SPECS.push({ id: "references", ch: 0, chip: "Références", title: "Références citées dans l’exposé", steps: [],
  html: () => {
    const R = [["[1]", "S. Schwarz et al., « Emerging MPEG standards for point cloud compression », IEEE JETCAS, 2019."], ["[2]", "H. Liu et al., « A comprehensive study and comparison of core technologies for MPEG 3D point cloud compression », IEEE Trans. Broadcasting, 2019."],
      ["[3]", "S. Rhyu et al., « Low-complexity patch projection method for efficient and lightweight point-cloud compression », ETRI Journal, 2024."], ["[4]", "Q. Jia et al., « Simple grid-based refinement segmentation algorithm for MPEG V-PCC », IEEE Access, 2024."],
      ["[5]", "H. Luo et al., « Improved patch packing and refining segmentation for the V-PCC standard », Applied Sciences, 2024."], ["[6]", "Z. Ying et al., « Pushing point cloud compression to the edge », IEEE/ACM MICRO, 2022."],
      ["[7]", "L. Fréneau et al., « Energy consumption analysis of FPGA-accelerated 2D HEVC encoding in a practical V-PCC encoder », IEEE ICIP, 2026 (titre seul)."], ["[8]", "M. Hähnel et al., « Measuring energy consumption for short code paths using RAPL », ACM SIGMETRICS PER, 2012."],
      ["[9]", "K. N. Khan et al., « RAPL in action: experiences in using RAPL for power measurements », ACM TOMPECS, 2018 (résumé seul)."], ["[10]", "R. Schöne et al., « Energy efficiency aspects of the AMD Zen 2 architecture », IEEE CLUSTER, 2021."],
      ["[11]", "E. d’Eon, B. Harrison, T. Myers, P. A. Chou, « 8i Voxelized Full Bodies (8iVFB v2) », ISO/IEC JTC1/SC29 WG11 M40059 / WG1 M74006, 2017."], ["[12]", "MPEG, mpeg-pcc-tmc2 v25.0 (commit d47e6ce) ; HM-16.20+SCM-8.8 (logiciels)."]];
    return [R.slice(0, 6), R.slice(6)].map((col, ci) => `<div class="abs" style="left:${128 + ci * 856}px;top:240px;width:808px">${col.map((r, j) => `<p class="ref fx" data-s="0" style="--d:${.15 + (ci * 6 + j) * .07}s"><b>${r[0]}</b> ${r[1]}</p>`).join("")}</div>`).join("");
  },
});
// ================================================================ annexe : threads
SPECS.push({ id: "annexe_threads", ch: 0, annex: true, chip: "Annexe · diapositive de secours", title: "Les threads réduisent le temps, pas l’énergie", steps: ["le graphique : temps, énergie, puissance", "les trois chiffres"],
  html: () => `
 ${card(128, 252, 1664, 560, `${seqLegend("lgTh", "left:34px;top:14px")}${host("hTh", 12, 62, 1640, 470)}`, { s: 1 })}
 ${card(128, 836, 470, 104, `<div class="abs" style="left:30px;top:10px;font:600 23px var(--mono);color:var(--mute);letter-spacing:.06em">THREADS</div><div class="abs cores" id="cores" style="left:176px;top:11px">${"<i></i>".repeat(6)}</div><div class="abs seg2" id="thSel" data-int style="left:20px;top:42px;padding:4px">${[1, 2, 4, 6].map((n) => `<button data-n="${n}" class="${n === 6 ? "on" : ""}" style="height:44px;padding:0 22px">${n}</button>`).join("")}</div>`, { s: 2 })}
 ${[["Temps", "temps", 0], ["Énergie", "energie", 1], ["Puissance moyenne", "puissance", 2]].map(([lab, key, i]) => card(622 + i * 394, 836, 370, 104, `<div class="abs" style="left:26px;top:10px;font:500 24px var(--sans);color:var(--mute);display:flex;align-items:center;gap:10px">${ico(["clock", "bolt", "gauge"][i], 26)}${lab}</div><div class="abs num" id="th_${key}" style="left:26px;top:40px;font:800 44px/1.1 var(--display);color:${key === "puissance" ? "var(--amber)" : "var(--teal)"}">–</div>`, { s: 2, d: i * .15, fx: "pop" })).join("")}`,
  init(el, c) {
    const ch = el._t = Charts.threads(el.querySelector("#hTh"), c.D, 470);
    wireLegend(el.querySelector("#lgTh"), (k) => ch.focus(k));
    const out = (n) => { const r = ch.read(n); ["temps", "energie", "puissance"].forEach((k) => { const [a, b] = r[k]; el.querySelector("#th_" + k).textContent = n === 1 ? "référence" : (k === "puissance" ? frs(a, 0) + " à " + frs(b, 0) : frs(b, 0).replace("+", "") + " à " + frs(a, 0).replace("+", "")).replace(/^(−?\d+) à (−?\d+)$/, (m, x, y) => `${x} à ${y}`) + NB + "%"; }); ch.cursor(n === 1 ? 0 : n); el.querySelectorAll("#cores i").forEach((e, i) => e.classList.toggle("on", i < n)); };
    el._out = out; el.querySelectorAll("#thSel button").forEach((b) => b.addEventListener("click", () => { el.querySelectorAll("#thSel button").forEach((x) => x.classList.toggle("on", x === b)); out(+b.dataset.n); }));
    out(6);
  },
  onStep(el, st) { el._t.go(st >= 1); },
});

// ================================================================ annexe : M4, ablation et explorateur
SPECS.push({ id: "annexe_m4", ch: 0, annex: true, chip: "Annexe · diapositive de secours", title: "M4 calibré : 1,6–2,9" + NB + "%, mais a posteriori", steps: ["M4 et ses variantes", "explorateur : mesuré contre prédit", "a posteriori, et la robustesse"],
  html: () => `
 ${box(128, 214, 1664, 46, `<span class="sm" style="font-size:27px">M4 : énergie prédite = moyenne de 4 encodages de référence × effet relatif appris sur les autres séquences.</span>`, { s: 0, fx: "fade", d: .5 })}
 ${card(128, 276, 760, 664, `${legend([["M4 complet", "M4 complet", "#2A78D6"], ["sans effets relatifs", "sans effets relatifs", "#8A93A8"], ["sans calibration", "sans calibration", "#EB6834"]], "lgAbl", "left:24px;top:16px;gap:14px;font-size:24px")}${host("hAbl", 14, 70, 730, 360)}
   <div class="abs fx" data-s="3" data-fx="pop" style="left:26px;top:440px;width:708px;padding:12px 20px;border-radius:20px;background:#FEF3C7;border:2px solid #F59E0B;font:650 25px/1.3 var(--sans);color:#92400E">M4 a été conçu après analyse des résultats. Les erreurs présentées concernent les quatre séquences de l’étude.</div>
   <div class="abs sm fx" data-s="3" style="left:26px;top:584px;width:708px;font-size:24px;--d:.25s">Robuste : effets appris sur une seule séquence, <b>${cnt(2.3, { dec: 1, s: 3 })}–${cnt(3.2, { dec: 1, s: 3 })}${NB}%</b> ; calibration sur une autre configuration, <b>${cnt(2.6, { dec: 1, s: 3 })}–${cnt(3.5, { dec: 1, s: 3 })}${NB}%</b>.</div>`, { s: 1 })}
 ${card(912, 276, 880, 664, `<div class="kick" style="margin:22px 30px 0;font-size:24px">Explorateur de prédiction (M4)</div>
   <div class="abs" data-int style="left:26px;top:60px"><div class="seg2" id="exSeq">${SEQS.map((q) => `<button data-k="${q}" class="${q === "soldier" ? "on" : ""}" style="height:44px;padding:0 16px;font-size:24px">${q}</button>`).join("")}</div></div>
   <div class="abs" data-int style="left:26px;top:128px"><div class="seg2" id="exPar">${[["nnNormalEstimation", "k"], ["iterationCountRefineSegmentation", "itérations"], ["geometryQP", "QP géométrie"], ["attributeQP", "QP attribut"]].map(([k, l], i) => `<button data-k="${k}" class="${i === 0 ? "on" : ""}" style="height:44px;padding:0 16px;font-size:24px">${l}</button>`).join("")}</div></div>
   ${host("hM4", 0, 184, 880, 336)}
   <div class="abs" data-int style="left:112px;top:532px;width:736px"><input id="exRange" type="range" min="0" max="8" step="1" value="0"/></div>
   <div class="abs num" id="exRead" style="left:30px;top:592px;width:820px;font:500 26px/1.3 var(--sans);color:var(--soft)"></div>`, { s: 2, hl: true })}`,
  init(el, c) {
    el._a = Charts.groups(el.querySelector("#hAbl"), { id: "abl", w: 730, h: 360, ylabel: "MAPE (%)", ymax: 21, ytick: 5, lblsz: 24,
      series: [["M4 complet", "M4 complet", "#2A78D6", true], ["sans effets relatifs", "sans effets relatifs", "#8A93A8", false], ["sans calibration", "sans calibration", "#EB6834", false]].map(([k, l, col, b]) => ({ key: k, label: l, color: col, hatch: b, label_on: true, vals: c.D.ablation[k] })) });
    el._lgA = wireLegend(el.querySelector("#lgAbl"), (k) => ["M4 complet", "sans effets relatifs", "sans calibration"].forEach((m) => el._a.toggle(m, !!k && m !== k)));
    const ex = el._m = Charts.m4(el.querySelector("#hM4"), c.D, { w: 880, h: 336 }), rg = el.querySelector("#exRange"), rd = el.querySelector("#exRead");
    const show = (p) => { rg.max = ex.n - 1; rg.style.setProperty("--p", (rg.value / Math.max(ex.n - 1, 1) * 100) + "%");
      rd.innerHTML = `valeur <b style="color:var(--ink)">${String(p.v).replace("-", "−")}</b> · mesuré <b style="color:var(--ink)">${fr(p.E, 0)}${NB}J</b> · prédit <b style="color:#4F46E5">${fr(p.pred, 0)}${NB}J</b> · erreur <b style="color:${Math.abs(p.err) < 3 ? "var(--teal)" : "var(--amber)"}">${frs(p.err, 1)}${NB}%</b> · <span style="font-size:24px">erreur moyenne sur ce paramètre ${fr(ex.err(), 1)}${NB}%</span>`; };
    el._show = show;
    const onSeq = (b) => { el.querySelectorAll("#exSeq button").forEach((x) => x.classList.toggle("on", x === b)); rg.value = 0; show(ex.setSeq(b.dataset.k)); };
    const onPar = (b) => { el.querySelectorAll("#exPar button").forEach((x) => x.classList.toggle("on", x === b)); rg.value = 0; show(ex.setPar(b.dataset.k)); };
    el.querySelectorAll("#exSeq button").forEach((b) => b.addEventListener("click", () => onSeq(b)));
    el.querySelectorAll("#exPar button").forEach((b) => b.addEventListener("click", () => onPar(b)));
    rg.addEventListener("input", () => show(ex.set(+rg.value)));
    ex.draw(false); show(ex.set(0));
  },
  onStep(el, st, o) {
    el._a.go(st >= 1); el._m.go(st >= 2); if (st < 1) el._lgA();
    clearTimeout(el._t); const rg = el.querySelector("#exRange");
    if (st >= 2 && !o.instant) { let i = 0; const n = el._m.n; const tick = () => { rg.value = i; el._show(el._m.set(i)); if (i < n - 1 && el._m) { i++; el._t = setTimeout(tick, 420); } }; el._t = setTimeout(tick, 900); }
    else if (st >= 2) { rg.value = 0; el._show(el._m.set(0)); }
  },
});
