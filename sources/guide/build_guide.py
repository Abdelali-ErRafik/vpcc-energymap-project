"""Fabrique le guide de présentation en PDF.

Usage (depuis la racine du dépôt) :
    python sources/guide/miniatures.py       # une fois, ou après un changement du diaporama
    python sources/guide/build_guide.py

Entrées : guide_content.py (tout le texte), miniatures/ (images des diapositives), ../presentation/interactive-src
(notes.json pour les durées, fonts/ pour les polices, src/slides.js pour vérifier le nombre de clics).
Sortie : Guide_Presentation_Soutenance.pdf. Il faut Chrome ou Edge (variable NAVIGATEUR pour en indiquer un autre) et pypdf.
"""
import base64
import html
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from pypdf import PdfReader, PdfWriter

import guide_content as C

ICI = Path(__file__).resolve().parent
DECK = ICI.parent / "presentation" / "interactive-src"
SORTIE = ICI / "Guide_Presentation_Soutenance.pdf"
PIED = "Soutenance V-PCC EnergyMap · Guide de présentation"


# ---------------------------------------------------------------------------------------------- petits outils
def T(s: str) -> str:
    """Échappe le HTML et pose les espaces insécables de la typographie française."""
    s = html.escape(s, quote=False)
    for a, b in ((" %", "\u00a0%"), (" ?", "\u00a0?"), (" !", "\u00a0!"), (" :", "\u00a0:"), (" ;", "\u00a0;"), ("« ", "«\u00a0"), (" »", "\u00a0»"), (" −", "\u00a0−")):
        s = s.replace(a, b)
    return s


def duree(sec: int) -> str:
    return f"environ {sec} s" if sec else "à la demande"


def horloge(sec: int) -> str:
    return f"{sec // 60}:{sec % 60:02d}"


def minsec(sec: int) -> str:
    return f"{sec // 60} min {sec % 60:02d} s"


def police_statique(nom: str, poids: int) -> str:
    """Instance statique (TrueType) d'une police variable du diaporama, en base64 : Chrome embarque alors du vrai texte net."""
    f = TTFont(DECK / "fonts" / nom)
    axes = {a.axisTag: (poids if a.axisTag == "wght" else a.defaultValue) for a in f["fvar"].axes}
    inst = instancer.instantiateVariableFont(f, axes, inplace=False)
    inst.flavor = None
    buf = io.BytesIO()
    inst.save(buf)
    return base64.b64encode(buf.getvalue()).decode()


def faces() -> str:
    out = []
    for fam, nom, poids in (("Geist", "geist-latin-wght-normal.woff2", (400, 500, 600, 700)), ("Bricolage Grotesque", "bricolage-grotesque-latin-wght-normal.woff2", (700,))):
        for w in poids:
            out.append(f'@font-face{{font-family:"{fam}";src:url(data:font/ttf;base64,{police_statique(nom, w)}) format("truetype");font-weight:{w}}}')
    return "".join(out)


def img64(n: int) -> str:
    f = ICI / "miniatures" / f"diapo_{n:02d}.jpg"
    if not f.exists():
        sys.exit(f"Miniature absente : {f}. Lancer d'abord python sources/guide/miniatures.py")
    return "data:image/jpeg;base64," + base64.b64encode(f.read_bytes()).decode()


def navigateur() -> str:
    env = os.environ.get("NAVIGATEUR")
    if env:
        return env
    for p in (r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
              "/usr/bin/google-chrome", "/usr/bin/chromium", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"):
        if Path(p).exists():
            return p
    sys.exit("Aucun navigateur trouvé : définir NAVIGATEUR.")


# ---------------------------------------------------------------------------------------------- vérifications croisées
def verifier(notes: dict) -> None:
    """Vérifie les notes du guide et les clics des diapositives communes."""
    src = (DECK / "src" / "slides.js").read_text(encoding="utf-8")
    erreurs = []
    for n, (sid, sl) in enumerate(zip(C.IDS, C.SLIDES), start=1):
        m = re.search(r'id: "%s".*?steps: \[(.*?)\]' % sid, src, re.S)
        if not m and sid not in notes.get("guideOnly", ()):
            erreurs.append(f"diapo {n} ({sid}) : introuvable dans slides.js")
            continue
        if m:
            k = len(re.findall(r'"[^"]*"', m.group(1)))
            if k != len(sl["clics"]):
                erreurs.append(f"diapo {n} ({sid}) : {len(sl['clics'])} clics décrits dans le guide, {k} dans le diaporama")
        if sl["n"] != n:
            erreurs.append(f"diapo {n} : numéro {sl['n']} dans le contenu")
        nt = notes["slides"][sid]
        qui = {"Abdelaali": "A", "Mohamed": "M", "Ensemble": "E", "": "E"}[nt["speaker"]]
        if qui != sl["qui"]:
            erreurs.append(f"diapo {n} : orateur {sl['qui']} dans le guide, {nt['speaker']!r} dans notes.json")
    if erreurs:
        sys.exit("Incohérences entre le guide et le diaporama :\n  " + "\n  ".join(erreurs))


# ---------------------------------------------------------------------------------------------- styles
CSS = r"""
%%FACES%%
@page{size:A4;margin:0}
:root{--ink:#14193B;--soft:#4B5570;--mute:#7A83A0;--line:#E2E5F0;--blue:#2F5BEA;
  --a:#4F46E5;--a-bg:#ECEBFE;--a-dk:#3730A3;--m:#0F766E;--m-bg:#DDF4F0;--m-dk:#0B5E57;--e:#475569;--e-bg:#EDF0F5;--e-dk:#334155}
*{box-sizing:border-box;margin:0;padding:0}
html{-webkit-print-color-adjust:exact;print-color-adjust:exact}
body{font-family:"Geist","Segoe UI",system-ui,sans-serif;color:var(--ink);font-size:10.5pt;line-height:1.4}
.page{width:210mm;height:297mm;padding:16mm 19mm 0;position:relative;break-after:page;page-break-after:always}
.page:last-child{break-after:auto;page-break-after:auto}
.pied{position:absolute;left:19mm;right:19mm;bottom:8mm;border-top:.6pt solid var(--line);padding-top:2.2mm;display:flex;justify-content:space-between;font-size:7.8pt;color:var(--mute)}
.kick{font-size:7.8pt;font-weight:600;letter-spacing:.02em;text-transform:uppercase;color:var(--blue)}
h1{font-family:"Bricolage Grotesque","Geist",sans-serif;font-weight:700;font-size:23pt;line-height:1.1;letter-spacing:-.01em;margin:1.6mm 0 1.6mm}
.lead{font-size:10pt;color:var(--soft);margin-bottom:3mm}
h2{font-size:7.8pt;font-weight:600;letter-spacing:.02em;text-transform:uppercase;color:var(--blue);margin:3.6mm 0 1mm;padding-bottom:1mm;border-bottom:.6pt solid var(--line)}
.page.a{--c:var(--a);--cbg:var(--a-bg);--cdk:var(--a-dk)} .page.m{--c:var(--m);--cbg:var(--m-bg);--cdk:var(--m-dk)} .page.e{--c:var(--e);--cbg:var(--e-bg);--cdk:var(--e-dk)}
.page.a .kick,.page.m .kick,.page.e .kick{color:var(--c)}
.page.a h2,.page.m h2,.page.e h2{color:var(--c)}
.pills{display:flex;gap:2mm;margin-bottom:3mm}
.pill{font-size:8.2pt;font-weight:600;padding:.7mm 3mm;border-radius:99px;background:#F1F3F9;color:var(--soft)}
.pill.who{background:var(--c);color:#fff}
.pill.t{background:var(--cbg);color:var(--cdk)}
/* couverture */
.cover{padding-top:34mm}
.cover h1{font-size:40pt;margin:5mm 0 2mm}
.cover .sub{font-size:14pt;color:var(--soft)}
.cover .titre{font-size:15pt;font-weight:500;margin:9mm 0 7mm;line-height:1.3;max-width:150mm}
.cover .pillbig{display:inline-block;color:#fff;font-weight:600;font-size:11.5pt;padding:2.2mm 5mm;border-radius:99px;margin:0 0 3mm}
.cover .note{font-size:8.6pt;color:var(--mute);margin-top:14mm;max-width:155mm}
/* tableaux */
table{width:100%;border-collapse:collapse}
th{font-size:8.4pt;font-weight:600;color:var(--mute);text-align:left;padding:1.2mm 2mm 1.2mm 0;border-bottom:.8pt solid #AEB5CC}
td{padding:1.15mm 2mm 1.15mm 0;border-bottom:.5pt solid var(--line);vertical-align:top;font-size:9.4pt}
td.b{font-weight:600} td.mute{color:var(--soft)} td.num{color:var(--mute);text-align:right;font-weight:600;white-space:nowrap}
tr.tot td{background:#F4F6FB;font-weight:600}
.lire td{padding:1mm 2mm 1mm 0}
.lire td:first-child{font-size:8pt;font-weight:600;letter-spacing:.01em;text-transform:uppercase;width:37mm;color:var(--ink)}
.note-s{font-size:8.2pt;color:var(--mute);margin-top:1.6mm}
.regles{list-style:none;margin-top:1mm}
.regles li{display:flex;gap:4mm;padding:.55mm 0;font-size:9.7pt;line-height:1.32}
.regles li b{color:var(--blue);font-size:11pt;width:4mm;flex:none}
.dico td:first-child{font-weight:600} .dico td.en{color:#2149C9;font-weight:500} .dico td.mute{color:var(--soft)}
.dico td{padding:1.05mm 2mm 1.05mm 0;font-size:8.9pt;line-height:1.3}
.trois .box{border-left:1mm solid var(--c);background:var(--cbg);padding:3mm 4.5mm;margin-bottom:3.2mm;border-radius:0 1.5mm 1.5mm 0}
.trois .box h3{font-size:11.5pt;font-weight:600;color:var(--cdk);margin-bottom:1.4mm}
.trois .box ul{list-style:none}
.trois .box li{font-size:10.4pt;line-height:1.4;position:relative;padding-left:4.5mm;margin-bottom:.9mm}
.trois .box li::before{content:"";position:absolute;left:.4mm;top:2.1mm;width:1.6mm;height:1.6mm;border-radius:50%;background:var(--c)}
/* page de diapositive */
.rangee{display:flex;gap:4.5mm;align-items:flex-start;margin-bottom:1mm}
.thumb{flex:0 0 98mm;border:.5mm solid var(--c);border-radius:.8mm;overflow:hidden;line-height:0}
.thumb img{width:100%;display:block}
.cote{flex:1;display:flex;flex-direction:column;gap:1.8mm}
.carte{padding:1.7mm 2.6mm;border-left:.9mm solid var(--c);background:var(--cbg);border-radius:0 1.2mm 1.2mm 0}
.carte.g{background:#F1F3F9;border-left-color:#AEB5CC}
.carte .l{font-size:6.8pt;font-weight:700;letter-spacing:.03em;text-transform:uppercase;color:var(--cdk);margin-bottom:.8mm}
.carte.g .l{color:var(--soft)}
.carte .t{font-weight:600;font-size:10pt;line-height:1.26}
.carte.g .t{font-weight:400;font-size:9pt;line-height:1.26}
.carte.i{background:#FFF6DC;border-left-color:#E0A800}
.carte.i .l{color:#6E4300}
.carte.i .t{font-weight:400;font-size:8.8pt;line-height:1.26}
.six{display:grid;grid-template-columns:repeat(3,1fr);gap:2.6mm;margin:1mm 0 1mm}
.six div{background:#E8EEFF;border-left:1mm solid var(--blue);border-radius:0 1.5mm 1.5mm 0;padding:2mm 3mm}
.six b{display:block;font-family:"Bricolage Grotesque",sans-serif;font-size:15pt;color:#1E3FB0;line-height:1.1}
.six span{font-size:8.6pt;color:var(--soft);line-height:1.25;display:block;margin-top:.6mm}
ul.say{list-style:none}
ul.say li{position:relative;padding-left:4.5mm;margin-bottom:1.1mm;font-size:10.8pt;line-height:1.34}
ul.say li::before{content:"";position:absolute;left:.4mm;top:2.2mm;width:1.7mm;height:1.7mm;border-radius:50%;background:var(--c)}
.clk{display:inline-block;background:#FDE8A0;color:#6E4300;font-size:7.4pt;font-weight:700;text-transform:uppercase;letter-spacing:.02em;padding:.2mm 1.5mm;border-radius:.9mm;margin-right:1.2mm;vertical-align:1pt;line-height:1.35}
.clics div{display:flex;gap:3mm;align-items:baseline;padding:.8mm 0;font-size:9pt;color:var(--soft);line-height:1.3}
.clics .clk{flex:none;width:13mm;text-align:center;margin:0}
.ecran{font-size:9.2pt;color:var(--soft);padding:1.8mm 3mm;border-left:.9mm solid #E0A800;background:#FFF8E1;border-radius:0 1.2mm 1.2mm 0;margin-top:2.6mm}
.ecran b{color:#6E4300;font-size:7.4pt;text-transform:uppercase;letter-spacing:.03em;margin-right:1.5mm}
.qa .it{display:flex;gap:3mm;padding:1.3mm 0;border-bottom:.5pt solid var(--line)}
.qa .it:last-child{border-bottom:0}
.qa .n{font-size:7pt;font-weight:700;color:var(--c);width:4.5mm;flex:none;padding-top:.9mm}
.qa .q{font-weight:600;font-size:10pt;line-height:1.3}
.qa .a{font-size:9.2pt;color:var(--soft);line-height:1.32}
/* commandes, chiffres */
.cmd td:first-child{font-weight:600;width:62mm;font-family:"Geist",sans-serif}
.cmd td.k{font-weight:600}
.chif td{padding:.8mm 2mm .8mm 0}
.chif td:first-child{font-weight:700;width:58mm;font-size:8.8pt}
.chif td.mute{font-size:8.4pt;line-height:1.3}
.chif td.num{font-size:8.4pt}
.grp{font-size:7.8pt;font-weight:600;text-transform:uppercase;letter-spacing:.02em;color:var(--blue);padding:2.2mm 0 .8mm;border-bottom:.6pt solid var(--line)}
.annexe .it{padding:1.5mm 0}
.tag{display:inline-block;font-size:7pt;font-weight:700;padding:.2mm 1.6mm;border-radius:99px;margin-left:2mm;vertical-align:1pt;color:#fff}
.tag.t-a{background:var(--a)} .tag.t-m{background:var(--m)}
"""


# ---------------------------------------------------------------------------------------------- pages
def pied(num: int) -> str:
    return f'<div class="pied"><span>{T(PIED)}</span><span>page {num}</span></div>'


def page(classe: str, corps: str, num: int) -> str:
    return f'<section class="page {classe}">{corps}{pied(num)}</section>'


def p_couverture(num):
    pil = "".join(f'<div class="pillbig" style="background:{col}">{T(p["nom"])} · {T(p["role"])}</div><br>'
                  for col, p in (("var(--a)", C.PERSONNES["A"]), ("var(--m)", C.PERSONNES["M"])))
    corps = f"""<div class="cover"><div class="kick" style="color:var(--blue)">SOUTENANCE · MASTER S3 · TRAITEMENT DE DONNÉES MULTIMÉDIA AVANCÉ</div>
      <h1>Guide de présentation</h1><div class="sub">Ce que je dis, diapositive par diapositive, en mots simples</div>
      <div class="titre">{T(C.TITRE)}<br><span style="font-weight:400;color:var(--soft)">{T(C.SOUS_TITRE)}</span></div>
      {pil}
      <div class="note">Master S3 · décembre 2026. Encadrant : Dr Othmane Alaoui-Fdili. Guide de la version longue : 22 diapositives du PowerPoint (56 clics). Le diaporama interactif est un peu différent : ses diapos 1 à 13 ont les mêmes numéros que le guide. Sa diapo 14 montre les courbes d’énergie et de qualité des quatre réglages : elle n’a pas de page dans le guide (ses notes sont dans la vue présentateur), et le curseur de k de la diapo 14 du guide n’y est plus. Ses diapos 15 et 16 sont les 15 et 16 du guide (compromis, modèles), sa 17 réunit les diapos 17 et 18 (limites et conclusion), sa 18 est la 19 (questions) et sa 19 la 20 (références). Version du {T(C.DATE)}.</div></div>"""
    return f'<section class="page e">{corps}</section>'


def parties_horaires(notes):
    """Lignes du tableau « qui parle et quand » : (nom, qui, diapos, durée, horloge)."""
    t, rows = 0, []
    for nom, qui, ds, dem in C.GROUPES:
        sec = sum(notes["slides"][C.IDS[d - 1]]["sec"] for d in ds)
        rows.append((nom, C.PERSONNES[qui]["court"], f"{ds[0]}" if len(ds) == 1 else f"{ds[0]} à {ds[-1]}", dem, minsec(sec), f"{horloge(t)} à {horloge(t + sec)}"))
        t += sec
    return rows, t


def p_utiliser(notes, num):
    lire = [("À retenir", "Une seule phrase. Si tu oublies tout le reste, dis celle-là."),
            ("En image", "Une image simple pour t’en souvenir. Si tu te perds, pense à cette image."),
            ("Ce que je dis", "Des phrases courtes, à dire avec tes mots. Les mots difficiles sont dans le mini-dictionnaire."),
            ("Clic 1, clic 2…", "Clique ici. Chaque diapo arrive avec son titre seul ; « ce qui apparaît à chaque clic » dit ce qui arrive."),
            ("Entre deux diapos", "Un fondu relie les diapos. À chaque nouveau point (diapos 3, 4, 6, 9, 11, 17), un grand écran de couleur affiche le numéro et la question (et la diapo 10 : « Passage de parole ») : attends une seconde, puis parle."),
            ("Pour passer à la suite", "La phrase qui lance la diapo suivante."),
            ("Si on me demande", "Les questions probables, avec une réponse courte (vingt à trente secondes).")]
    rows, total = parties_horaires(notes)
    th = "<tr><th>Point demandé</th><th>Qui</th><th>Diapos</th><th>Demandé</th><th>Visé</th><th>Horloge</th></tr>"
    tr = "".join(f'<tr><td class="b">{T(n)}</td><td>{T(q)}</td><td class="mute">{T(d)}</td><td class="mute">{T(dem)}</td><td>{T(du)}</td><td class="mute">{T(h)}</td></tr>' for n, q, d, dem, du, h in rows)
    tr += f'<tr class="tot"><td>Questions</td><td>Toute l’équipe</td><td>19</td><td>—</td><td>selon le jury</td><td>à partir de {horloge(total)}</td></tr>'
    corps = f"""<div class="kick" style="color:var(--blue)">COMMENT UTILISER CE GUIDE</div><h1>Une page par diapositive</h1>
      <div class="lead">Numéro de page = numéro de diapo + 5. Les miniatures montrent la diapo complète, avec tous ses éléments.</div>
      <h2 style="color:var(--blue)">Comment lire une page</h2><table class="lire">{''.join(f'<tr><td>{T(a)}</td><td class="mute">{T(b)}</td></tr>' for a, b in lire)}</table>
      <h2 style="color:var(--blue)">Qui parle, et quand</h2><table>{th}{tr}</table>
      <div class="note-s">Total : environ {minsec(total)} de parole (150 mots par minute, estimation à remplacer par ton chronométrage), plus environ une seconde par clic et par changement de diapo : environ {minsec(total + 70)}. À 135 mots par minute : environ {minsec(round(total * 150 / 135) + 70)}. Demandé : 10 à 15 minutes. {T(C.GAGNER_TEMPS)}</div>
      <h2 style="color:var(--blue)">Sept règles simples</h2><ol class="regles">{''.join(f'<li><b>{i}</b><span>{T(r)}</span></li>' for i, r in enumerate(C.REGLES, 1))}</ol>"""
    return page("e", corps, num)


def p_commandes(num):
    cmd = "".join(f'<tr><td>{T(a)}</td><td class="mute">{T(b)}</td></tr>' for a, b in C.COMMANDES)
    avant = "".join(f'<li><b>{i}</b><span>{T(r)}</span></li>' for i, r in enumerate(C.AVANT, 1))
    ecr = "".join(f'<tr><td class="b" style="width:24mm">{T(a)}</td><td class="mute">{T(b)}</td></tr>' for a, b in C.ECRAN)
    corps = f"""<div class="kick" style="color:var(--blue)">AVANT DE COMMENCER</div><h1>Les commandes et la préparation</h1>
      <div class="lead">Le diaporama est un seul fichier HTML : il s’ouvre dans un navigateur, sans connexion.</div>
      <h2 style="color:var(--blue)">Dix minutes avant</h2><ol class="regles">{avant}</ol>
      <h2 style="color:var(--blue)">Les touches</h2><table class="cmd">{cmd}</table>
      <h2 style="color:var(--blue)">Ce qu’on fait vivre à l’écran</h2><table>{ecr}</table>"""
    return page("e", corps, num)


def p_trois(num):
    boxes = ""
    for k in ("A", "M"):
        p = C.PERSONNES[k]
        boxes += f'<div class="box" style="--c:var(--{p["classe"]});--cbg:var(--{p["classe"]}-bg);--cdk:var(--{p["classe"]}-dk)"><h3>{T(p["court"])} · {T(p["role"])}</h3><ul>' + "".join(f"<li>{T(x)}</li>" for x in C.TROIS_PHRASES[k]) + "</ul></div>"
    msg = ('<div class="box" style="--c:var(--blue);--cbg:#E8EEFF;--cdk:#1E3FB0"><h3>Le message de l’exposé, en une phrase</h3><ul><li>' + T(C.MESSAGE) + '</li></ul></div>')
    non = ('<div class="box" style="--c:#E0A800;--cbg:#FFF6DC;--cdk:#6E4300"><h3>Ce que nous n’affirmons pas : à dire sans gêne</h3><ul>' + "".join(f"<li>{T(x)}</li>" for x in C.NON_AFFIRME) + "</ul></div>")
    perdu = ('<div class="box" style="--c:var(--e);--cbg:var(--e-bg);--cdk:var(--e-dk)"><h3>Si tu perds le fil</h3><ul>' + "".join(f"<li>{T(x)}</li>" for x in C.PERDU) + "</ul></div>")
    corps = f'<div class="kick" style="color:var(--blue)">POUR RETENIR FACILEMENT</div><h1>Ta partie en 3 phrases</h1><div class="trois" style="margin-top:3mm">{boxes}{msg}{non}{perdu}</div>'
    return page("e", corps, num)


def p_dico(num):
    rows = "".join(f'<tr><td>{T(a)}</td><td class="en">{T(b)}</td><td class="mute">{T(c)}</td></tr>' for a, b, c in C.DICO)
    corps = f"""<div class="kick" style="color:var(--blue)">POUR RETENIR FACILEMENT</div><h1>Mini-dictionnaire</h1>
      <div class="lead">À gauche, le mot simple que tu dis. Au milieu, le mot de l’article (si on te le demande). À droite, ce que c’est, en facile.</div>
      <table class="dico"><tr><th>Mot simple</th><th>Mot de l’article</th><th>Ce que c’est (facile)</th></tr>{rows}</table>"""
    return page("e", corps, num)


def p_diapo(sl, notes, num):
    n, p = sl["n"], C.PERSONNES[sl["qui"]]
    sec = notes["slides"][C.IDS[n - 1]]["sec"]
    nb = len(sl["clics"])
    say = ""
    for texte, k in sl["say"]:
        tag = f'<span class="clk">clic {k}</span>' if k else ""
        say += f"<li>{tag}{T(texte)}</li>"
    clics = ""
    if nb:
        clics = '<h2>Ce qui apparaît à chaque clic</h2><div class="clics">' + "".join(f'<div><span class="clk">clic {i}</span><span>{T(t)}</span></div>' for i, t in enumerate(sl["clics"], 1)) + "</div>"
    ecran = f'<div class="ecran"><b>Sur l’écran</b>{T(sl["ecran"])}</div>' if sl.get("ecran") else ""
    qa = "".join(f'<div class="it"><span class="n">Q{i}</span><div><div class="q">{T(q)}</div><div class="a">{T(a)}</div></div></div>' for i, (q, a) in enumerate(sl["qa"], 1))
    pill_who = f'<span class="pill who">{T(p["court"])}</span>'
    image = f'<div class="carte i"><div class="l">En image</div><div class="t">{T(sl["image"])}</div></div>' if sl.get("image") else ""
    kick = f"DIAPOSITIVE {n} SUR {C.NB_PRINCIPALES} · {C.PARTIES[n]}" if n <= C.NB_PRINCIPALES else f"ANNEXE {n - C.NB_PRINCIPALES} SUR 2 · {C.PARTIES[n]} (TOUCHE A)"
    corps = f"""<div class="kick">{T(kick)}</div><h1>{T(sl["titre"])}</h1>
      <div class="pills">{pill_who}<span class="pill t">{T(duree(sec))}</span><span class="pill">{"aucun clic" if nb == 0 else f"{nb} clic" + ("s" if nb > 1 else "")}</span></div>
      <div class="rangee"><div class="thumb"><img src="{img64(n)}"></div><div class="cote">
        <div class="carte"><div class="l">À retenir</div><div class="t">{T(sl["retenir"])}</div></div>
        <div class="carte g"><div class="l">Pour passer à la suite</div><div class="t">{T(sl["passage"])}</div></div>{image}</div></div>
      <h2>Ce que je dis</h2><ul class="say">{say}</ul>{clics}{ecran}
      <h2>Si on me demande</h2><div class="qa">{qa}</div>"""
    return page(p["classe"], corps, num)


def p_questions(notes, num0):
    """Annexe : la fiche de questions-réponses, sur une page."""
    items = [dict(n=it["n"], q=C.QR_FACILE[it["n"]][0], a=C.QR_FACILE[it["n"]][1]) for it in notes["qrItems"]]
    pages = []
    for j, lot in enumerate((items[:8], items[8:])):
        lignes = ""
        for it in lot:
            q = it["n"]
            qui = C.REPARTITION[q]
            tag = f'<span class="tag t-{C.PERSONNES[qui]["classe"]}">{C.PERSONNES[qui]["court"]}</span>'
            lignes += f'<div class="it"><span class="n">Q{q}</span><div><div class="q">{T(it["q"])}{tag}</div><div class="a">{T(it["a"])}</div></div></div>'
        tete = ('<div class="kick" style="color:var(--blue)">ANNEXE</div><h1>Questions probables</h1>'
                '<div class="lead">À lire seulement si la question est posée. Réponses courtes, à dire en vingt à trente secondes. L’étiquette dit qui répond en premier (à confirmer entre vous). La touche Q ouvre la fiche du diaporama, avec les mêmes seize questions.</div>') if j == 0 else \
               '<div class="kick" style="color:var(--blue)">ANNEXE</div><h1>Questions probables (suite)</h1>'
        pages.append(page("e annexe", f'{tete}<div class="qa" style="--c:var(--blue)">{lignes}</div>', num0 + j))
    return pages


def p_chiffres(num):
    corps = '<div class="kick" style="color:var(--blue)">AIDE-MÉMOIRE</div><h1>Les chiffres à connaître</h1><div class="lead">D’abord les six chiffres à retenir. Ensuite tous les autres : la colonne de droite donne le numéro de la diapo.</div><h2 style="color:var(--blue);margin-top:2mm">Si tu ne retiens que six chiffres</h2><div class="six">' + "".join(f"<div><b>{T(a)}</b><span>{T(b)}</span></div>" for a, b in C.SIX_CHIFFRES) + '</div><table class="chif">'
    for grp, rows in C.CHIFFRES:
        corps += f'<tr><td colspan="3" class="grp">{T(grp)}</td></tr>'
        corps += "".join(f'<tr><td>{T(a)}</td><td class="mute">{T(b)}</td><td class="num">{T(c)}</td></tr>' for a, b, c in rows)
    corps += "</table>"
    return page("e", corps, num)


# ---------------------------------------------------------------------------------------------- assemblage
def construire() -> Path:
    notes = json.loads((DECK / "notes.json").read_text(encoding="utf-8"))
    verifier(notes)
    pages = []
    num = 1
    pages.append(p_couverture(num)); num += 1
    pages.append(p_utiliser(notes, num)); num += 1
    pages.append(p_commandes(num)); num += 1
    pages.append(p_trois(num)); num += 1
    pages.append(p_dico(num)); num += 1
    assert num == 6, "le numéro de page des diapositives suppose 5 pages avant la diapositive 1"
    for sl in C.SLIDES:
        pages.append(p_diapo(sl, notes, num)); num += 1
    qp = p_questions(notes, num); pages += qp; num += len(qp)
    pages.append(p_chiffres(num)); num += 1
    css = CSS.replace("%%FACES%%", faces())
    mesure = ('<script>addEventListener("load",()=>{const r=[...document.querySelectorAll(".page")].map(p=>{const f=p.querySelector(".pied");const foot=f?f.getBoundingClientRect().top:p.getBoundingClientRect().bottom;let last=0;'
              'p.querySelectorAll("*").forEach(e=>{if(e.closest(".pied"))return;const b=e.getBoundingClientRect();if(b.height>0&&b.bottom>last)last=b.bottom;});return Math.round((foot-last)/3.7795)});document.body.dataset.marges=r.join(",")})</script>')
    doc = f'<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>Guide de présentation · Soutenance V-PCC EnergyMap</title><style>{css}</style></head><body>{"".join(pages)}{mesure}</body></html>'
    tmp = Path(tempfile.mkdtemp(prefix="guide_"))
    f = tmp / "guide.html"
    f.write_text(doc, encoding="utf-8")
    return f


MARGE_MIN_MM = 3


def verifier_marges(f: Path) -> list:
    """Mesure, dans le navigateur, la marge libre au-dessus du pied de page de chaque page : une page trop pleine est refusée."""
    out = subprocess.run([navigateur(), "--headless=new", "--disable-gpu", f"--user-data-dir={f.parent / 'profil2'}", "--virtual-time-budget=4000", "--dump-dom", f.as_uri()],
                         check=True, capture_output=True, text=True, encoding="utf-8").stdout
    m = re.search(r'data-marges="([^"]+)"', out)
    if not m:
        sys.exit("Impossible de mesurer les marges des pages.")
    marges = [int(x) for x in m.group(1).split(",")]
    trop = [(i, v) for i, v in enumerate(marges, 1) if v < MARGE_MIN_MM]
    if trop:
        sys.exit("Pages trop pleines (marge libre en mm au-dessus du pied de page) : " + ", ".join(f"page {i} : {v}" for i, v in trop))
    return marges


def main() -> None:
    f = construire()
    marges = verifier_marges(f)
    brut = f.parent / "brut.pdf"
    subprocess.run([navigateur(), "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={f.parent / 'profil'}", f"--print-to-pdf={brut}", f.as_uri()],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    lecteur = PdfReader(str(brut))
    attendu = 5 + 22 + 2 + 1
    if len(lecteur.pages) != attendu:
        shutil.copy(brut, ICI / "_brut_erreur.pdf")
        sys.exit(f"{len(lecteur.pages)} pages au lieu de {attendu} : une page déborde (voir _brut_erreur.pdf)")
    w = PdfWriter()
    for p in lecteur.pages:
        w.add_page(p)
    w.add_metadata({"/Title": "Guide de présentation · Soutenance V-PCC EnergyMap", "/Author": "Abdelaali ER-RAFIK, Mohamed MOUSSAAIF",
                    "/Subject": "Ce que je dis, diapositive par diapositive, en mots simples", "/Keywords": "V-PCC, énergie, soutenance, guide"})
    with open(SORTIE, "wb") as out:
        w.write(out)
    shutil.rmtree(f.parent, ignore_errors=True)
    print(f"{SORTIE.name} : {attendu} pages, {SORTIE.stat().st_size / 1024:.0f} Ko ; marge libre minimale : {min(marges)} mm")


if __name__ == "__main__":
    main()
