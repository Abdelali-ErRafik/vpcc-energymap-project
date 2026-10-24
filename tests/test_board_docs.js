const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const ROOT = "C:\\Users\\abdel\\OneDrive\\Desktop\\Master\\S3\\2- Traitement De Données Multimédia Avancé\\Project";
const state = fs.readFileSync(path.join(ROOT, "data", "board-state.json"), 'utf-8');
const vc = new VirtualConsole();
const errs = [];
vc.on('jsdomError', e => errs.push(e.message));

const dom = new JSDOM(fs.readFileSync(path.join(ROOT, "web", "taches.html"), 'utf-8'), {
  runScripts: "dangerously", pretendToBeVisual: true, virtualConsole: vc,
  url: "http://127.0.0.1:8750/web/taches.html",
  beforeParse(w) {
    w.fetch = (u) => String(u).includes('board-state.json')
      ? Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve(JSON.parse(state)) })
      : Promise.reject(new Error('no route'));
  }
});

let fail = 0;
const ok = (c, m, x) => { console.log((c ? '  OK   ' : '  ECHEC') + ' ' + m + (x !== undefined ? '  -> ' + x : '')); if (!c) fail++; };

setTimeout(() => {
  const w = dom.window, d = w.document;
  const click = el => el.dispatchEvent(new w.MouseEvent('click', { bubbles: true }));
  const cardOf = id => Array.from(d.querySelectorAll('[data-task-id]')).find(e => e.dataset.taskId === id);

  console.log('=== Cartes rendues ===');
  ok(d.querySelectorAll('[data-task-id]').length === 16, '16 cartes (C1-C4 retirees le 24/10)', d.querySelectorAll('[data-task-id]').length);

  console.log('\n=== Bloc Documents dans le detail ===');
  const expect = { B1: 2, D1: 2, D2: 4, A1: 1, A4: 2 };
  const allHrefs = [];
  Object.keys(expect).forEach(function (id) {
    click(cardOf(id));
    const links = Array.from(d.querySelectorAll('.doc-link'));
    ok(links.length === expect[id], id + ' : ' + expect[id] + ' lien(s) document',
       links.length + ' [' + links.map(a => a.textContent.trim().replace(' ↗', '')).join(' | ') + ']');
    links.forEach(a => allHrefs.push([id, a.getAttribute('href')]));
    const close = d.getElementById('detailCloseBtn');
    if (close) click(close);
  });

  console.log('\n=== Les cibles existent sur le disque ===');
  const seen = new Set();
  allHrefs.forEach(function (pair) {
    const href = pair[1];
    if (seen.has(href)) return;
    seen.add(href);
    // Les href sont relatifs a web/ ; articles.html y est, le reste remonte d'un cran.
    const abs = path.resolve(path.join(ROOT, 'web'), href);
    ok(fs.existsSync(abs), href, fs.existsSync(abs) ? 'existe' : 'MANQUANT');
  });

  console.log('\n=== Une tache sans docs n affiche pas le bloc ===');
  click(cardOf('B3'));
  ok(d.querySelectorAll('.doc-link').length === 0, 'B3 : aucun lien document (normal)',
     d.querySelectorAll('.doc-link').length);

  console.log('\nerreurs JS :', errs.filter(e => !/getContext|Not implemented/.test(e)));
  console.log(fail === 0 ? '\nTOUS LES TESTS PASSENT' : '\n' + fail + ' TEST(S) EN ECHEC');
  process.exit(fail === 0 ? 0 : 1);
}, 900);
