const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const ROOT = "C:\\Users\\abdel\\OneDrive\\Desktop\\Master\\S3\\2- Traitement De Données Multimédia Avancé\\Project";
const html = fs.readFileSync(path.join(ROOT, "web", "taches.html"), 'utf-8');
const state = fs.readFileSync(path.join(ROOT, "data", "board-state.json"), 'utf-8');

const vc = new VirtualConsole();
const errors = [];
vc.on('jsdomError', e => errors.push(e.message));

// Le script de la page vit dans une IIFE : on teste donc par le DOM,
// avec de vrais clics, ce qui est de toute facon plus proche de l'usage.
// On intercepte le POST vers le serveur pour inspecter ce qui serait ecrit.
let lastPost = null;
const dom = new JSDOM(html, {
  runScripts: "dangerously", pretendToBeVisual: true, virtualConsole: vc,
  url: "http://127.0.0.1:8750/web/taches.html",
  beforeParse(w) {
    w.fetch = (u, opt) => {
      u = String(u);
      if (u.includes('/api/board-state/ping'))
        return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve({ boardServer: true, port: 8750 }) });
      if (u.includes('/api/board-state') && opt && opt.method === 'POST') {
        lastPost = JSON.parse(opt.body);
        return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve({ ok: true }) });
      }
      if (u.includes('board-state.json'))
        return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve(JSON.parse(state)) });
      return Promise.reject(new Error('no route: ' + u));
    };
  }
});

let fail = 0;
const ok = (c, msg, extra) => {
  console.log((c ? '  OK   ' : '  ECHEC') + ' ' + msg + (extra !== undefined ? '  -> ' + extra : ''));
  if (!c) fail++;
};

const w = dom.window, doc = () => dom.window.document;
const click = el => el.dispatchEvent(new w.MouseEvent('click', { bubbles: true }));
const bars = () => Array.from(doc().querySelectorAll('.card-sub')).map(e => e.textContent.trim().split(/\s+/)[0]);
const cardOf = id => Array.from(doc().querySelectorAll('[data-task-id]')).find(e => e.dataset.taskId === id);

// Ouvre le detail d'une tache et renvoie les lignes de sous-taches.
function openCard(id) {
  const c = cardOf(id);
  if (!c) throw new Error('carte introuvable : ' + id);
  click(c);
  return Array.from(doc().querySelectorAll('.sub-item'));
}
const checkedIn = items => items.map((li, i) => [i, li]).filter(([, li]) => /done/.test(li.className)).map(([i]) => i);
const closeDetail = () => { const b = doc().getElementById('detailCloseBtn'); if (b) click(b); };

setTimeout(() => {
  console.log('=== 1. Les sous-taches sont lues depuis le fichier versionne ===');
  const b = bars();
  console.log('  barres rendues :', b.join(' '));
  [['B1', '5/5'], ['B2', '9/9'], ['B3', '6/6'], ['B4', '7/7'], ['B5', '5/5'], ['D1', '4/5']].forEach(([id, exp]) => {
    const bar = cardOf(id) && cardOf(id).querySelector('.card-sub');
    const got = bar ? bar.textContent.trim().split(/\s+/)[0] : '(aucune)';
    ok(got === exp, `${id} affiche ${exp}`, got);
  });
  ok(b.filter(x => x === '0/9').length === 0, 'plus aucune tache "done" affichee a 0/9');

  console.log('\n=== 2. Les coches apparaissent dans le detail ===');
  let items = openCard('B2');
  ok(items.length === 9, 'B2 : 9 lignes de sous-taches', items.length);
  ok(checkedIn(items).length === 9, 'B2 : les 9 sont cochees', JSON.stringify(checkedIn(items)));
  closeDetail();

  items = openCard('D1');
  ok(JSON.stringify(checkedIn(items)) === '[0,1,2,3]', 'D1 : les 4 premieres sont cochees', JSON.stringify(checkedIn(items)));

  console.log('\n=== 3. Un clic coche, et la carte se met a jour ===');
  click(items[4]);                                  // coche la 5e sous-tache de D1
  items = Array.from(doc().querySelectorAll('.sub-item'));
  ok(JSON.stringify(checkedIn(items)) === '[0,1,2,3,4]', 'D1 : la 5e est cochee', JSON.stringify(checkedIn(items)));
  closeDetail();
  ok((cardOf('D1').querySelector('.card-sub').textContent.trim().split(/\s+/)[0]) === '5/5',
     'la carte D1 affiche 5/5', cardOf('D1').querySelector('.card-sub').textContent.trim().split(/\s+/)[0]);

  console.log('\n=== 4. Le bouton Enregistrer envoie les sous-taches ===');
  const saveBtn = doc().getElementById('saveBtn') ||
    Array.from(doc().querySelectorAll('button')).find(x => /enregistrer/i.test(x.textContent));
  ok(!!saveBtn, 'bouton Enregistrer present', saveBtn ? saveBtn.textContent.trim() : '(absent)');
  if (saveBtn) click(saveBtn);

  setTimeout(() => {
    ok(!!lastPost, 'un POST a bien ete envoye au serveur');
    if (lastPost) {
      const T = lastPost.tasks;
      ok(JSON.stringify(T.D1.subs) === '[0,1,2,3,4]', 'D1.subs envoye trie', JSON.stringify(T.D1.subs));

      console.log('\n=== 5. Regression : notes et statuts survivent ===');
      ok(!!T.D1.note && T.D1.note.includes('D1_COMPARAISON'), 'la note de D1 est preservee',
         T.D1.note ? T.D1.note.slice(0, 45) + '...' : '(PERDUE)');
      ok(T.D1.status === 'done', 'le statut de D1 est preserve (done)', T.D1.status);
      ok(!!T.B2.note && T.B2.note.includes('40 tests'), 'la note de B2 est intacte');
      ok(T.B2.subs.length === 9, 'B2.subs intact', JSON.stringify(T.B2.subs));
      ok(T.A1.note && T.A1.note.includes('7e79331a'), 'la note de Mohamed sur A1 est intacte');

      console.log('\n=== 6. Toutes les taches a sous-taches exposent le champ ===');
      const withSubs = b.length;
      const exposed = Object.keys(T).filter(k => Array.isArray(T[k].subs)).length;
      ok(exposed >= withSubs, `${exposed} taches exposent subs (>= ${withSubs} cartes a barre)`);
      ok(lastPost._format.includes('subs'), '_format documente le champ subs');
      ok(!!lastPost._subs_note, '_subs_note avertit sur la fragilite des indices');
    }

    console.log('\nerreurs JS :', errors.filter(e => !/getContext|Not implemented/.test(e)));
    console.log(fail === 0 ? '\nTOUS LES TESTS PASSENT' : `\n${fail} TEST(S) EN ECHEC`);
    process.exit(fail === 0 ? 0 : 1);
  }, 300);
}, 900);
