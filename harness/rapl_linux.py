#!/usr/bin/env python3
"""Lecture des compteurs d'energie RAPL sous Linux — tache A4 (Mohamed).

    python harness/rapl_linux.py --probe        # quels domaines existent ?
    python harness/rapl_linux.py --watch 5      # 5 s de mesure, pour verifier

Sous Linux, le noyau expose RAPL comme de simples fichiers sous
/sys/class/powercap/ : lisibles SANS droits administrateur sur la
plupart des distributions. C'est la raison pour laquelle la mesure
d'energie de ce projet se fait sur Fedora et non sur Windows, ou il
faudrait un pilote en mode noyau.

CE QUE CE MODULE NE FAIT PAS
----------------------------
Il ne repartit jamais une energie totale entre des etapes au prorata de
leur duree. Si un etage est trop court pour que le compteur bouge de
facon fiable, la bonne reponse est de mesurer l'energie sur l'execution
entiere et de publier les temps par etage separement — pas de fabriquer
un chiffre par etage.
"""

import argparse
import sys
import time
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

POWERCAP = Path("/sys/class/powercap")


class RaplDomain:
    """Un domaine RAPL (pkg, core, uncore, dram...)."""

    def __init__(self, path):
        self.path = Path(path)
        self.name = (self.path / "name").read_text().strip()
        self.energy_file = self.path / "energy_uj"
        # Valeur a laquelle le compteur revient a zero. Indispensable :
        # sans elle, un debordement produit une energie negative.
        try:
            self.max_uj = int((self.path / "max_energy_range_uj").read_text().strip())
        except OSError:
            self.max_uj = None

    def readable(self):
        try:
            self.read_uj()
            return True
        except OSError:
            return False

    def read_uj(self):
        return int(self.energy_file.read_text().strip())

    def __repr__(self):
        return f"<RaplDomain {self.name} at {self.path.name}>"


def discover():
    """Liste les domaines RAPL exposes par le noyau."""
    if not POWERCAP.exists():
        return []
    domains = []
    for entry in sorted(POWERCAP.glob("intel-rapl:*")):
        try:
            domains.append(RaplDomain(entry))
        except OSError:
            continue
    return domains


def delta_uj(before, after, max_uj):
    """Difference de deux lectures, en gerant le retour a zero du compteur.

    Le compteur RAPL est cyclique : il revient a zero une fois
    max_energy_range_uj atteint. Une soustraction naive donnerait alors
    une energie negative.
    """
    if after >= before:
        return after - before
    if max_uj is None:
        raise ValueError(
            "compteur en debordement mais max_energy_range_uj est inconnu : "
            "impossible de corriger la valeur de facon fiable"
        )
    return (max_uj - before) + after


class EnergyCounter:
    """Mesure l'energie consommee pendant un intervalle.

        c = EnergyCounter(domain)
        c.start()
        ... travail ...
        joules = c.stop()
    """

    def __init__(self, domain):
        self.domain = domain
        self._t0 = self._e0 = None

    def start(self):
        self._e0 = self.domain.read_uj()
        self._t0 = time.monotonic()

    def stop(self):
        """Retourne (joules, duree_en_secondes)."""
        e1 = self.domain.read_uj()
        t1 = time.monotonic()
        if self._e0 is None:
            raise RuntimeError("stop() appele sans start()")
        uj = delta_uj(self._e0, e1, self.domain.max_uj)
        duration = t1 - self._t0
        self._t0 = self._e0 = None
        return uj / 1_000_000.0, duration


def cmd_probe():
    print("Recherche des domaines RAPL...\n")
    if not POWERCAP.exists():
        print(f"  {POWERCAP} n'existe pas.")
        print("  RAPL n'est pas disponible : noyau sans powercap, CPU non Intel,")
        print("  ou machine virtuelle. La mesure d'energie est impossible ici.")
        return 1

    domains = discover()
    if not domains:
        print("  Aucun domaine intel-rapl trouve.")
        return 1

    print(f"  {len(domains)} domaine(s) :\n")
    usable = 0
    for d in domains:
        ok = d.readable()
        status = "lisible" if ok else "PERMISSION REFUSEE"
        print(f"    {d.path.name:<18} {d.name:<10} {status}")
        if ok:
            usable += 1
            res = f"{d.max_uj:,} uJ" if d.max_uj else "inconnu"
            print(f"      {'':<18} retour a zero a : {res}")

    print()
    if usable == 0:
        print("  Aucun domaine lisible. Essayer :")
        print("    sudo chmod -R a+r /sys/class/powercap/intel-rapl")
        print("  (a consigner dans les metadonnees : cela modifie l'environnement)")
        return 1

    print(f"  {usable} domaine(s) utilisable(s) sans elevation.")
    print("\n  RAPPEL : le domaine 'package' ne mesure PAS la machine entiere.")
    print("  Il exclut l'ecran, le SSD, le Wi-Fi et l'alimentation. Le perimetre")
    print("  doit etre declare explicitement a cote de chaque chiffre publie.")
    return 0


def cmd_watch(seconds):
    domains = [d for d in discover() if d.readable()]
    if not domains:
        print("Aucun domaine lisible — lancer --probe d'abord.")
        return 1

    print(f"Mesure sur {seconds} s...\n")
    counters = [(d, EnergyCounter(d)) for d in domains]
    for _, c in counters:
        c.start()
    t0 = time.monotonic()
    time.sleep(seconds)
    elapsed = time.monotonic() - t0

    print(f"  {'domaine':<18} {'energie':>12} {'puissance moy.':>16}")
    print(f"  {'-'*18} {'-'*12} {'-'*16}")
    for d, c in counters:
        joules, _ = c.stop()
        print(f"  {d.name:<18} {joules:>10.2f} J {joules/elapsed:>14.2f} W")

    print(f"\n  Duree reelle : {elapsed:.3f} s")
    print("  Des valeurs plausibles et repetables ici valident l'instrument.")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Sonde RAPL pour Linux.")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--probe", action="store_true", help="lister les domaines disponibles")
    g.add_argument("--watch", type=float, metavar="SECONDES",
                   help="mesurer l'energie pendant N secondes")
    args = ap.parse_args()

    if sys.platform != "linux":
        print(f"Ce module ne fonctionne que sous Linux (detecte : {sys.platform}).")
        print("Sous Windows, la lecture RAPL exige un pilote en mode noyau et des")
        print("droits administrateur — voir docs/PLAN_EQUIPE_ENERGYMAPPING.md.")
        return 2

    return cmd_probe() if args.probe else cmd_watch(args.watch)


if __name__ == "__main__":
    sys.exit(main())
