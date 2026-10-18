#!/usr/bin/env python3
"""Serveur local du board — permet d'enregistrer les statuts dans le fichier.

    python scripts/board_server.py
    -> ouvre http://127.0.0.1:8750/web/taches.html

Pourquoi ce serveur existe
--------------------------
Un navigateur ne peut pas ecrire dans un fichier du disque : c'est une
regle de securite, pas une limitation contournable. Live Server sert les
fichiers en lecture seule.

Ce serveur fait deux choses, et rien de plus :
  - il sert les fichiers du projet comme Live Server
  - il accepte UN appel d'ecriture, POST /api/board-state, qui remplace
    data/board-state.json

Ensuite c'est Git qui prend le relais : tu commites le fichier, Mohamed
fait un pull. Le serveur ne parle a personne d'autre que toi.

Securite
--------
  - ecoute sur 127.0.0.1 uniquement : inaccessible depuis le reseau
  - un seul chemin accepte en ecriture, data/board-state.json
  - le JSON recu est valide avant d'ecrire ; en cas de doute, rien n'est
    ecrit et l'erreur remonte a la page
  - une sauvegarde .bak est conservee avant chaque ecriture
"""

import json
import os
import shutil
import sys
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
STATE_FILE = ROOT / "data" / "board-state.json"
PORT = 8750

VALID_STATUSES = {"todo", "doing", "blocked", "done"}


class BoardHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def log_message(self, fmt, *args):
        # Silence les lignes de log par requete : seules les sauvegardes
        # nous interessent.
        pass

    def end_headers(self):
        # La page relit board-state.json a chaque chargement : sans ca, le
        # navigateur servirait une version en cache apres un git pull.
        self.send_header("Cache-Control", "no-store, must-revalidate")
        super().end_headers()

    def do_GET(self):
        # Route de sante : permet a la page de distinguer CE serveur d'un
        # simple serveur de fichiers (Live Server repond lui aussi aux
        # requetes, mais n'ecrit rien).
        if self.path == "/api/board-state/ping":
            self._json_ok({"boardServer": True, "port": PORT})
            return
        super().do_GET()

    def do_POST(self):
        if self.path != "/api/board-state":
            self.send_error(404, "Seul /api/board-state accepte une ecriture")
            return

        try:
            length = int(self.headers.get("Content-Length", 0))
        except ValueError:
            self.send_error(400, "Content-Length invalide")
            return

        if length <= 0 or length > 1_000_000:
            self.send_error(400, "Corps de requete vide ou trop volumineux")
            return

        raw = self.rfile.read(length)

        # Valider AVANT d'ecrire : mieux vaut refuser que corrompre le
        # fichier que les deux coequipiers partagent.
        try:
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as e:
            self._json_error(400, f"JSON invalide : {e}")
            return

        ok, why = validate_state(data)
        if not ok:
            self._json_error(400, why)
            return

        try:
            write_state(data)
        except OSError as e:
            self._json_error(500, f"Ecriture impossible : {e}")
            return

        n = len(data.get("tasks", {}))
        print(f"  enregistre -> data/board-state.json  ({n} tache(s))")
        self._json_ok({"saved": True, "tasks": n})

    def _json_ok(self, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json_error(self, code, message):
        print(f"  REFUSE ({code}) : {message}")
        body = json.dumps({"saved": False, "error": message}).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def validate_state(data):
    """Verifie la forme du fichier avant de l'ecrire."""
    if not isinstance(data, dict):
        return False, "la racine doit etre un objet"
    tasks = data.get("tasks")
    if not isinstance(tasks, dict):
        return False, "champ 'tasks' manquant ou invalide"

    for task_id, entry in tasks.items():
        if not isinstance(entry, dict):
            return False, f"{task_id} : l'entree doit etre un objet"
        status = entry.get("status")
        if status not in VALID_STATUSES:
            return False, (f"{task_id} : statut '{status}' inconnu "
                           f"(attendus : {sorted(VALID_STATUSES)})")

        # "subs" = indices des sous-taches cochees. On refuse d'ecrire une
        # forme invalide plutot que de corrompre l'etat partage en silence.
        subs = entry.get("subs")
        if subs is not None:
            if not isinstance(subs, list):
                return False, f"{task_id} : 'subs' doit etre une liste d'indices"
            for v in subs:
                if isinstance(v, bool) or not isinstance(v, int):
                    return False, f"{task_id} : indice de sous-tache non entier ({v!r})"
                if v < 0:
                    return False, f"{task_id} : indice de sous-tache negatif ({v})"
            if len(set(subs)) != len(subs):
                return False, f"{task_id} : indices de sous-taches en doublon"
    return True, ""


def write_state(data):
    """Ecrit le fichier, avec une sauvegarde de la version precedente."""
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    if STATE_FILE.exists():
        shutil.copy2(STATE_FILE, STATE_FILE.with_suffix(".json.bak"))

    # Ecriture atomique : on ecrit a cote puis on remplace, pour ne jamais
    # laisser un fichier a moitie ecrit si le processus s'arrete.
    tmp = STATE_FILE.with_suffix(".json.tmp")
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, STATE_FILE)


def main():
    url = f"http://127.0.0.1:{PORT}/web/taches.html"
    print()
    print("  Serveur du board V-PCC EnergyMap")
    print("  " + "-" * 46)
    print(f"  Racine        : {ROOT}")
    print(f"  Fichier ecrit : data/board-state.json")
    print(f"  Adresse       : {url}")
    print()
    print("  Le bouton Enregistrer de la page ecrit directement dans le")
    print("  fichier. Pense a commiter ensuite pour que Mohamed le recoive.")
    print()
    print("  Ctrl+C pour arreter.")
    print()

    try:
        server = ThreadingHTTPServer(("127.0.0.1", PORT), BoardHandler)
    except OSError as e:
        print(f"  Impossible d'ouvrir le port {PORT} : {e}")
        print(f"  Un autre serveur l'utilise peut-etre deja.")
        return 1

    try:
        webbrowser.open(url)
    except Exception:
        pass  # pas grave : l'adresse est affichee ci-dessus

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n  Arrete.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
