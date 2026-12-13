"use strict";
// Assemble le fichier unique : polices, CSS, données, code ; aucune ressource externe.
//   node build_deck.js [sortie.html] [--keep-first-part-notes]
const fs = require("fs"), path = require("path");
const D = __dirname, out = process.argv[2] || path.join(D, "out", "soutenance-interactive.html");
const rd = (p) => fs.readFileSync(path.join(D, p), "utf8");
const FONTS = [["Bricolage Grotesque", "bricolage-grotesque-latin-wght-normal.woff2", "200 800"], ["Geist", "geist-latin-wght-normal.woff2", "100 900"], ["Geist Mono", "geist-mono-latin-wght-normal.woff2", "100 900"]]
  .map(([fam, f, w]) => `@font-face{font-family:"${fam}";src:url(data:font/woff2;base64,${fs.readFileSync(path.join(D, "fonts", f)).toString("base64")}) format("woff2");font-weight:${w};font-style:normal;font-display:block}`).join("\n");
// ordre : utilitaires, graphiques, scènes, diapositives (déclarent SPECS), puis le moteur
const JS = ["util", "charts", "scenes", "slides", "engine"].map((n) => `// ---- ${n}.js ----\n` + rd(`src/${n}.js`)).join("\n");
const esc = (s) => s.replace(/<\/(script)/gi, "<\\/$1").replace(/<!--/g, "<\\!--");
const notes = JSON.parse(rd("notes.json"));
if (process.argv[3] === "--keep-first-part-notes") {
  const existing = fs.readFileSync(out, "utf8").match(/^window\.NOTES=(.*);$/m);
  if (!existing) throw new Error(`Notes introuvables dans ${out}`);
  const previous = JSON.parse(existing[1]).slides;
  const ids = Array.from(rd("src/slides.js").matchAll(/SPECS\.push\(\{ id: "([^"]+)"/g), (m) => m[1]);
  const firstSecondPart = ids.indexOf("repro");
  if (firstSecondPart < 0) throw new Error("Passage à la deuxième partie introuvable");
  for (const id of ids.slice(0, firstSecondPart)) {
    if (!previous[id]) throw new Error(`Note de première partie introuvable : ${id}`);
    notes.slides[id] = previous[id];
  }
}
const data = `window.DECK_DATA=${esc(JSON.stringify(JSON.parse(rd("deck_data.json"))))};\nwindow.NOTES=${esc(JSON.stringify(notes))};`;
let html = rd("skeleton.html");
const put = (tag, val) => { const i = html.indexOf(tag); if (i < 0) throw new Error("repère absent : " + tag); html = html.slice(0, i) + val + html.slice(i + tag.length); };
put("/*__FONTS__*/", FONTS); put("/*__CSS__*/", rd("src/style.css")); put("/*__DATA__*/", data); put("/*__JS__*/", JS);
// garde-fous : exactement deux balises script, aucune ressource externe
const nOpen = (html.match(/<script/gi) || []).length, nClose = (html.match(/<\/script/gi) || []).length;
if (nOpen !== 2 || nClose !== 2) throw new Error(`balises script : ${nOpen} ouvrantes / ${nClose} fermantes (attendu 2/2)`);
const ext = html.match(/(?:src|href)\s*=\s*["']https?:|url\(\s*["']?https?:|@import|fetch\(|XMLHttpRequest/gi);
if (ext) throw new Error("ressource externe ou réseau détecté : " + ext.join(", "));
fs.mkdirSync(path.dirname(out), { recursive: true }); fs.writeFileSync(out, html, "utf8");
console.log("écrit", out, (fs.statSync(out).size / 1024).toFixed(0), "Ko");
