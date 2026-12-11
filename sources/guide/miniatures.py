"""Capture les miniatures du guide : chaque diapositive du diaporama interactif, avec tous ses éléments affichés.

Usage (depuis la racine du dépôt) :
    python sources/guide/miniatures.py

Il faut Chrome ou Edge (variable d'environnement NAVIGATEUR pour en indiquer un autre) et Pillow.
La capture se fait avec « réduire les animations » forcé : le diaporama affiche alors l'état final de chaque
diapositive (compteurs à leur valeur, graphiques dessinés, bloc de HM découpé), sans attendre une animation.
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

ICI = Path(__file__).resolve().parent
DECK = ICI.parent / "presentation" / "soutenance-interactive.html"
SORTIE = ICI / "miniatures"
# (numéro de diapositive, nombre de clics) : l'état final est « diapositive.clics »
CLICS = [1, 2, 4, 3, 3, 4, 3, 4, 3, 3, 2, 2, 3, 3, 3, 3, 2, 3, 0, 0, 2, 3]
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
    SORTIE.mkdir(exist_ok=True)
    nav = navigateur()
    profil = tempfile.mkdtemp(prefix="guide_miniatures_")
    try:
        for i, k in enumerate(CLICS, start=1):
            png = Path(profil) / f"s{i:02d}.png"
            url = DECK.resolve().as_uri() + f"#{i}.{k}"
            subprocess.run([nav, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-prefers-reduced-motion", "--window-size=1920,1080",
                            "--virtual-time-budget=5000", f"--user-data-dir={profil}", f"--screenshot={png}", url],
                           check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            im = Image.open(png).convert("RGB")
            im = im.resize((LARGEUR, round(LARGEUR * im.height / im.width)), Image.LANCZOS)
            im.save(SORTIE / f"diapo_{i:02d}.jpg", quality=88, optimize=True)
            print(f"diapo {i:2d} ({k} clics) -> miniatures/diapo_{i:02d}.jpg")
    finally:
        shutil.rmtree(profil, ignore_errors=True)


if __name__ == "__main__":
    main()
