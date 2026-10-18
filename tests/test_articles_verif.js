const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const ROOT = "C:\\Users\\abdel\\OneDrive\\Desktop\\Master\\S3\\2- Traitement De Données Multimédia Avancé\\Project";
const vc = new VirtualConsole();
const errs = [];
vc.on('jsdomError', e => errs.push(e.message));

const dom = new JSDOM(fs.readFileSync(path.join(ROOT, "web", "articles.html"), 'utf-8'), {
  runScripts: "dangerously", virtualConsole: vc,
  url: "http://127.0.0.1:8750/web/articles.html"
});

let fail = 0;
const ok = (c, m, x) => { console.log((c ? '  OK   ' : '  ECHEC') + ' ' + m + (x !== undefined ? '  -> ' + x : '')); if (!c) fail++; };

setTimeout(() => {
  const d = dom.window.document;
  const cards = Array.from(d.querySelectorAll('.art-card'));

  console.log('=== Bandeau de verification ===');
  const bar = d.querySelector('.verif-bar');
  ok(!!bar, 'bandeau present');
  if (bar) {
    const txt = bar.textContent.replace(/\s+/g, ' ');
    console.log('  ' + txt.slice(0, 120) + '...');
    ok(/4 lu intégralement/.test(txt), 'compte 4 lus intégralement');
    ok(/1 citation vérifiée/.test(txt), 'compte 1 citation vérifiée');
    ok(/4 non vérifié/.test(txt), 'compte 4 non vérifiés');
    ok(/D2_VERIFICATION/.test(txt), 'renvoie au document D2');
  }

  console.log('\n=== Pastilles par fiche ===');
  ok(d.querySelectorAll('.art-verif').length === 9, 'une pastille sur chacune des 9 fiches',
     d.querySelectorAll('.art-verif').length);

  const expect = [
    [/comprehensive study of the rate/i, 'Lu intégralement', true],
    [/overview of ongoing/i, 'Lu intégralement', true],
    [/MPEG-I/i, 'Non vérifié', false],
    [/Comprehensive Study and Comparison/i, 'Lu intégralement', true],
    [/uvgVPCCenc/i, 'Non vérifié', false],
    [/Modeling the HEVC Encoding Energy/i, 'Non vérifié', false],
    [/Modeling the Energy Consumption/i, 'Non vérifié', false],
    [/short code paths/i, 'Lu intégralement', true],
    [/RAPL in Action/i, 'texte non lu', false]
  ];
  expect.forEach(function (e) {
    const c = cards.find(x => e[0].test(x.textContent));
    const v = c && c.querySelector('.art-verif');
    const pdf = c && c.querySelector('.art-link.pdf');
    const label = v ? v.textContent.trim() : '(absente)';
    ok(label.indexOf(e[1]) !== -1, 'pastille "' + e[1] + '"', label);
    if (e[2]) ok(!!pdf, '  + lien PDF archivé', pdf ? pdf.getAttribute('href') : '(absent)');
    else ok(!pdf, '  + pas de lien PDF (normal)');
  });

  console.log('\n=== Les PDF liés existent sur le disque ===');
  Array.from(d.querySelectorAll('.art-link.pdf')).forEach(function (a) {
    const rel = a.getAttribute('href').replace(/^\.\.\//, '');
    const abs = path.join(ROOT, rel);
    ok(fs.existsSync(abs), rel, fs.existsSync(abs) ? (fs.statSync(abs).size / 1024 / 1024).toFixed(1) + ' Mo' : 'MANQUANT');
  });

  console.log('\nerreurs JS :', errs.filter(e => !/getContext|Not implemented/.test(e)));
  console.log(fail === 0 ? '\nTOUS LES TESTS PASSENT' : '\n' + fail + ' TEST(S) EN ECHEC');
  process.exit(fail === 0 ? 0 : 1);
}, 800);
