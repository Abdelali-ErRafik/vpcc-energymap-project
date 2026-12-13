"""Capture les miniatures du guide : chaque diapositive du diaporama interactif, avec tous ses éléments affichés.

Usage (depuis la racine du dépôt) :
    python sources/guide/miniatures.py

Il faut Chrome ou Edge (variable d'environnement NAVIGATEUR pour en indiquer un autre) et Pillow.
La capture se fait avec « réduire les animations » forcé : le diaporama affiche alors l'état final de chaque
diapositive (compteurs à leur valeur, graphiques dessinés, bloc de HM découpé), sans attendre une animation.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

import guide_content as C

ICI = Path(__file__).resolve().parent
DECK = ICI.parent / "presentation" / "soutenance-interactive.html"
NOTES = DECK.parent / "interactive-src" / "notes.json"
SORTIE = ICI / "miniatures"
LARGEUR = 1200  # pixels de la miniature enregistrée (la diapositive fait 1920 x 1080)


def navigateur() -> str:
    env = os.environ.get("NAVIGATEUR")
    if env:
        return env
    for p in (r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
              "/usr/bin/google-chrome", "/usr/bin/chromium", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"):
        if Path(p).exists():
            return p
    sys.exit("Aucun navigateur trouvé : définir NAVIGATEUR.")


def main() -> None:
    if not DECK.exists():
        sys.exit(f"Diaporama introuvable : {DECK}")
    ids = re.findall(r'SPECS\.push\(\{\s*id:\s*"([^"]+)"', DECK.read_text(encoding="utf-8"))
    positions = {sid: n for n, sid in enumerate(ids, start=1)}
    guide_only = set(json.loads(NOTES.read_text(encoding="utf-8")).get("guideOnly", ()))
    SORTIE.mkdir(exist_ok=True)
    nav = navigateur()
    profil = tempfile.mkdtemp(prefix="guide_miniatures_")
    try:
        for sid, slide in zip(C.IDS, C.SLIDES, strict=True):
            i, k = slide["n"], len(slide["clics"])
            sortie = SORTIE / f"diapo_{i:02d}.jpg"
            if sid in guide_only and sid not in positions:
                if not sortie.is_file():
                    sys.exit(f"Miniature du guide absente : {sortie}")
                continue
            png = Path(profil) / f"s{i:02d}.png"
            url = DECK.resolve().as_uri() + f"#{positions[sid]}.{k}"
            subprocess.run([nav, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-prefers-reduced-motion", "--window-size=1920,1080",
                            "--virtual-time-budget=5000", f"--user-data-dir={profil}", f"--screenshot={png}", url],
                           check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            im = Image.open(png).convert("RGB")
            im = im.resize((LARGEUR, round(LARGEUR * im.height / im.width)), Image.LANCZOS)
            im.save(sortie, quality=88, optimize=True)
            print(f"diapo {i:2d} ({k} clics) -> miniatures/diapo_{i:02d}.jpg")
    finally:
        shutil.rmtree(profil, ignore_errors=True)


if __name__ == "__main__":
    main()
