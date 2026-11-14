#!/usr/bin/env python3

"""
TMC2 experimental runner with stage-level EnergyMapping.

Preserves:
    - Case 1: lossless geometry + attribute
    - Case 3: lossy geometry + attribute
    - Bitstream and component sizes
    - Occupancy, geometry, attribute and total bpp
    - PSNR p2point, p2plane, Y, U and V
    - Whole-process wall time
    - Whole-process CPU user/system time
    - Whole-process RAPL package energy
    - Original logs and bitstreams
    - Warm-up, cooldown, randomization and repetitions

Adds:
    - Stage-level wall time from C++ markers
    - Stage-level CPU time from C++ markers
    - Stage-level RAPL package energy
    - A separate long-format stage CSV

Expected C++ markers:

    ENERGYMAP_STAGE|patch_generation|START
    ENERGYMAP_STAGE|patch_generation|END|wall_ms|cpu_ms

Energy is measured using CPU package RAPL counters.
It is package-level energy, not process-exclusive energy.

Python reads the counter shortly after receiving each marker.
Therefore, stage energy is an approximation and includes a
small marker/measurement delay.
"""

import argparse
import csv
import random
import re
import subprocess
import sys
import time

from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path


# ============================================================
# PROJECT PATHS
# ============================================================

ROOT = Path(__file__).resolve().parent.parent

DEFAULT_RAPL_ROOT = Path("/sys/class/powercap")
DEFAULT_TIME_BINARY = Path("/usr/bin/time")

TIME_MARKER = "__TMC2_RESOURCE_USAGE__"

TIME_PATTERN = re.compile(
    re.escape(TIME_MARKER) + r"([0-9.]+);([0-9.]+)"
)

STAGE_PREFIX = "ENERGYMAP_STAGE|"

# ------------------------------------------------------------
# SEUIL DE FIABILITE DE RAPL
#
# RAPL met a jour son compteur toutes les ~1 ms et la lecture
# depuis Python ajoute sa propre latence. En dessous d'un certain
# intervalle, le delta mesure n'est plus l'energie de l'etape :
# c'est le bruit de la mesure elle-meme.
#
# Sur le lot du 08/11, les etapes les plus courtes donnaient des
# puissances impossibles :
#
#     occupancy_video_generation   1,0 ms -> 0,98 J -> 968 W
#     occupancy_map_generation     3,3 ms -> 0,95 J -> 287 W
#     patch_packing               14,0 ms -> 0,93 J ->  69 W
#
# Un CPU de portable dissipe 15-45 W. Au-dela, la valeur ne veut
# rien dire. Les etapes longues, elles, tombent a 9-13 W, ce qui
# est coherent.
#
# Reference : Hahnel et al. 2012, "Measuring Energy Consumption
# for Short Code Paths Using RAPL" (archive dans docs/articles/).
#
# En dessous du seuil, stage_energy_j est laisse VIDE et le statut
# passe a short_interval_unreliable. Jamais zero, jamais une valeur
# inventee : c'est la regle n1 du contrat gele en B1.
# ------------------------------------------------------------
MIN_RELIABLE_STAGE_MS = 250.0

# Garde-fou de plausibilite physique, applique meme au-dessus du
# seuil : une puissance moyenne au-dela de ce plafond signale une
# mesure aberrante, pas une etape gourmande.
MAX_PLAUSIBLE_WATTS = 120.0

# Cout fixe des deux lectures RAPL (deux `sudo -n cat`), mesure sur les
# 400 lignes du lot du 08/11 : mediane 0,904 J, et le MEME plancher
# (~0,91 J) apparait dans les intervalles ou AUCUNE etape ne tourne.
PLANCHER_MESURE_J = 0.904

# Au-dela de cette part, la valeur decrit surtout la mesure, pas l'etape.
# A 0,5 : on refuse de publier une energie dont plus de la moitie est du
# cout d'instrumentation.
MAX_PART_PLANCHER = 0.5


# ============================================================
# EXPERIMENTAL SEQUENCES
# ============================================================

SEQUENCES = {
    "longdress": {
        "frame": 1300,
        "cfg": "longdress_vox10",
        "paper_time_s": 177.87,
        "frame_format": "{}",
    },
    "loot": {
        "frame": 1200,
        "cfg": "loot_vox10",
        "paper_time_s": 159.74,
        "frame_format": "{}",
    },
    "redandblack": {
        "frame": 1550,
        "cfg": "redandblack_vox10",
        "paper_time_s": 161.09,
        "frame_format": "{}",
    },
    "soldier": {
        "frame": 690,
        "cfg": "soldier_vox10",
        "paper_time_s": 219.87,
        "frame_format": "{:04d}",
    },
}


# ============================================================
# TMC2 CONFIGURATIONS
# ============================================================

COMMON_CFG = "ctc-common.cfg"

CASE1_CONDITION_CFG = (
    "ctc-all-intra-lossless-geometry-attribute.cfg"
)

CASE1_RATE_CFG = "ctc-r5-lossless.cfg"

CASE3_CONDITION_CFG = "ctc-all-intra.cfg"

CASE3_RATES = [
    "ctc-r1",
    "ctc-r2",
    "ctc-r3",
    "ctc-r4",
    "ctc-r5",
]

CASE3_QP = {
    "ctc-r1": {
        "geometry_qp": 32,
        "attribute_qp": 42,
        "occupancy_precision": 4,
    },
    "ctc-r2": {
        "geometry_qp": 28,
        "attribute_qp": 37,
        "occupancy_precision": 4,
    },
    "ctc-r3": {
        "geometry_qp": 24,
        "attribute_qp": 32,
        "occupancy_precision": 4,
    },
    "ctc-r4": {
        "geometry_qp": 20,
        "attribute_qp": 27,
        "occupancy_precision": 4,
    },
    "ctc-r5": {
        "geometry_qp": 16,
        "attribute_qp": 22,
        "occupancy_precision": 2,
    },
}


# ============================================================
# REGULAR EXPRESSIONS
# ============================================================

PLY_POINTS_RE = re.compile(
    rb"element\s+vertex\s+(\d+)",
    re.IGNORECASE
)

PSNR_PATTERNS = {
    "psnr_p2point": re.compile(
        r"PSNR\s*\(p2point\)\s*:\s*([-+0-9.eE]+|inf)",
        re.IGNORECASE
    ),
    "psnr_p2plane": re.compile(
        r"PSNR\s*\(p2plane\)\s*:\s*([-+0-9.eE]+|inf)",
        re.IGNORECASE
    ),
    "psnr_y": re.compile(
        r"c\s*\[\s*0\s*\]\s*,\s*PSNR\S*\s*:\s*([-+0-9.eE]+|inf)",
        re.IGNORECASE
    ),
    "psnr_u": re.compile(
        r"c\s*\[\s*1\s*\]\s*,\s*PSNR\S*\s*:\s*([-+0-9.eE]+|inf)",
        re.IGNORECASE
    ),
    "psnr_v": re.compile(
        r"c\s*\[\s*2\s*\]\s*,\s*PSNR\S*\s*:\s*([-+0-9.eE]+|inf)",
        re.IGNORECASE
    ),
}

COMPONENT_PATTERNS = {
    "occupancy_bytes": re.compile(
        r"V3CUnitSize\s*\[\s*V3C_OVD\s*\]\s*[:=]\s*(\d+)",
        re.IGNORECASE
    ),
    "geometry_bytes": re.compile(
        r"V3CUnitSize\s*\[\s*V3C_GVD\s*\]\s*[:=]\s*(\d+)",
        re.IGNORECASE
    ),
    "attribute_bytes": re.compile(
        r"V3CUnitSize\s*\[\s*V3C_AVD\s*\]\s*[:=]\s*(\d+)",
        re.IGNORECASE
    ),
}


# ============================================================
# CSV DEFINITIONS
# ============================================================

RESULT_FIELDS = [
    "run_id",
    "timestamp_utc",
    "case",
    "sequence",
    "frame",
    "rate_point",
    "geometry_qp",
    "attribute_qp",
    "occupancy_precision",
    "return_code",
    "status",
    "process_wall_s_including_metrics",
    "cpu_user_s",
    "cpu_system_s",
    "cpu_total_s",
    "rapl_package_energy_j",
    "input_points",
    "bitstream_bytes",
    "occupancy_bytes_from_log",
    "geometry_bytes_from_log",
    "attribute_bytes_from_log",
    "occupancy_bpp",
    "geometry_bpp",
    "attribute_bpp",
    "total_bpp",
    "psnr_p2point",
    "psnr_p2plane",
    "psnr_y",
    "psnr_u",
    "psnr_v",
    "log_file",
    "bitstream_file",
]

STAGE_FIELDS = [
    "run_id",
    "timestamp_utc",
    "case",
    "sequence",
    "frame",
    "rate_point",
    "stage_name",
    "stage_wall_ms",
    "stage_cpu_ms",
    "energy_before_uj",
    "energy_after_uj",
    # Fenetre REELLE entre les deux lectures RAPL. Plus large que
    # stage_wall_ms : elle inclut les deux `sudo cat`. Consignee
    # pour que l'ecart soit verifiable au lieu d'etre invisible.
    "sample_interval_s",
    # Part estimee du plancher de mesure (~0,9 J) dans l'energie
    # publiee. Proche de 1 = la ligne decrit surtout la mesure.
    "overhead_share",
    "stage_energy_j",
    "measurement_status",
]


# ============================================================
# GENERAL HELPERS
# ============================================================

def format_value(value, digits=6):

    if value is None:
        return ""

    if value == float("inf"):
        return "inf"

    if value == float("-inf"):
        return "-inf"

    if isinstance(value, float):
        return round(value, digits)

    return value


def append_csv(csv_path, row, fields):

    csv_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    exists = csv_path.exists()

    with open(
        csv_path,
        "a",
        newline="",
        encoding="utf-8"
    ) as f:

        writer = csv.DictWriter(
            f,
            fieldnames=fields,
            extrasaction="ignore"
        )

        if not exists:
            writer.writeheader()

        writer.writerow(row)


# ============================================================
# PLY HELPERS
# ============================================================

def get_frame_filename(sequence, frame):

    info = SEQUENCES[sequence]

    formatted_frame = info["frame_format"].format(frame)

    return f"{info['cfg']}_{formatted_frame}.ply"


def get_input_ply(dataset_root, sequence, frame):

    filename = get_frame_filename(sequence, frame)

    return (
        Path(dataset_root)
        / sequence
        / sequence
        / "Ply"
        / filename
    )


def get_point_count(ply_path):

    try:
        with open(ply_path, "rb") as f:
            header = f.read(65536)

        match = PLY_POINTS_RE.search(header)

        if match:
            return int(match.group(1))

    except OSError:
        pass

    return None


# ============================================================
# METRIC HELPERS
# ============================================================

def parse_metric(pattern, log_text):

    matches = pattern.findall(log_text)

    if not matches:
        return None

    value = matches[-1]

    if value.lower() == "inf":
        return float("inf")

    try:
        return float(value)
    except ValueError:
        return None


def extract_metrics(log_text):

    return {
        name: parse_metric(pattern, log_text)
        for name, pattern in PSNR_PATTERNS.items()
    }


def extract_component_sizes(log_text):

    results = {}

    for name, pattern in COMPONENT_PATTERNS.items():

        matches = pattern.findall(log_text)

        results[name] = (
            int(matches[-1])
            if matches
            else None
        )

    return results


def calculate_bpp(byte_size, point_count):

    if byte_size is None:
        return None

    if point_count is None or point_count <= 0:
        return None

    return (byte_size * 8) / point_count


# ============================================================
# RAPL ENERGY MEASUREMENT
# ============================================================

def discover_rapl_packages(rapl_root):

    rapl_root = Path(rapl_root)

    packages = {}

    if not rapl_root.exists():
        return packages

    for domain_path in rapl_root.glob("intel-rapl:*"):

        # Keep only top-level package domains.
        # Exclude nested domains such as intel-rapl:0:0.

        if domain_path.name.count(":") != 1:
            continue

        energy_path = domain_path / "energy_uj"
        max_energy_path = domain_path / "max_energy_range_uj"
        name_path = domain_path / "name"

        if not energy_path.is_file():
            continue

        if not max_energy_path.is_file():
            continue

        try:

            domain_name = (
                name_path.read_text().strip()
                if name_path.exists()
                else domain_path.name
            )

            packages[domain_name] = {
                "energy_path": energy_path,
                "max_energy_path": max_energy_path,
            }

        except OSError:
            continue

    return packages


# Mode de lecture des compteurs, decide a la premiere lecture :
#   None  -> pas encore essaye
#   True  -> lecture DIRECTE du fichier (quelques microsecondes)
#   False -> sous-processus `sudo cat` (~35 ms et ~0,45 J PAR lecture)
#
# POURQUOI C'EST LE COEUR DU PROBLEME DES ETAPES COURTES
# -------------------------------------------------------
# Le plancher de ~0,9 J mesure sur le lot du 9/11 n'est PAS une limite
# de RAPL : c'est le cout de NOS DEUX `sudo cat` (lancement d'un
# processus, sudo, ouverture du fichier). energy_uj est reserve a root
# depuis le correctif PLATYPUS (CVE-2020-8694, noyau 5.9.8). Mais si on
# rend le fichier lisible une fois pour toutes :
#
#     sudo chmod a+r /sys/class/powercap/intel-rapl*/energy_uj
#     (a refaire apres chaque redemarrage)
#
# alors la lecture directe prend quelques microsecondes et le plancher
# s'effondre. Le seuil de fiabilite est RECALIBRE au demarrage d'apres
# le plancher reellement mesure (voir calibrer_mesure), au lieu du
# 250 ms code en dur qui laissait 4 etapes sur 7 sans energie.
_LECTURE_DIRECTE = None
_CACHE_PAQUETS = None


def read_rapl_energy(rapl_root):

    """
    Read package energy counters.

    Essaie d'abord la lecture directe (rapide). Si le fichier est
    reserve a root, retombe sur `sudo cat` — le comportement
    historique — et le note une fois pour toutes.
    """
    global _LECTURE_DIRECTE, _CACHE_PAQUETS

    # La decouverte des domaines ne change pas en cours de lot : la
    # refaire a chaque lecture ajoutait son propre cout a la fenetre.
    if _CACHE_PAQUETS is None:
        _CACHE_PAQUETS = discover_rapl_packages(rapl_root)
    packages = _CACHE_PAQUETS

    readings = {}

    for domain, paths in packages.items():

        try:

            energy_uj = None

            if _LECTURE_DIRECTE is not False:
                try:
                    energy_uj = int(
                        paths["energy_path"].read_text().strip())
                    _LECTURE_DIRECTE = True
                except (PermissionError, OSError):
                    if _LECTURE_DIRECTE is None:
                        print("  [RAPL] energy_uj non lisible sans root "
                              "-> lecture via `sudo cat` (lente).")
                        print("         Pour des mesures fines : sudo chmod "
                              "a+r /sys/class/powercap/intel-rapl*/energy_uj")
                    _LECTURE_DIRECTE = False

            if energy_uj is None:
                result = subprocess.run(
                    [
                        "sudo",
                        "-n",
                        "cat",
                        str(paths["energy_path"])
                    ],
                    capture_output=True,
                    text=True,
                    check=True
                )

                energy_uj = int(result.stdout.strip())

            max_energy_uj = int(
                paths["max_energy_path"].read_text().strip()
            )

            if max_energy_uj <= 0:
                continue

            readings[domain] = {
                "energy_uj": energy_uj,
                "max_energy_uj": max_energy_uj,
            }

        except (
            OSError,
            ValueError,
            subprocess.CalledProcessError
        ):
            continue

    return readings


def calculate_rapl_energy(before, after):

    """
    Return package energy in joules.

    Supports one counter wraparound between readings.
    """

    if not before or not after:
        return None

    if set(before) != set(after):
        return None

    total_energy_uj = 0

    for domain in before:

        start = before[domain]["energy_uj"]
        end = after[domain]["energy_uj"]

        maximum = before[domain]["max_energy_uj"]
        maximum_after = after[domain]["max_energy_uj"]

        if maximum != maximum_after:
            return None

        if end >= start:
            difference = end - start
        else:
            difference = maximum - start + end

        total_energy_uj += difference

    return total_energy_uj / 1_000_000.0


def get_package_energy_value(readings):

    """
    Return the sum of the raw package counter readings.

    Used only for logging the before/after counter values
    in the stage CSV. The actual energy delta is calculated
    using calculate_rapl_energy().
    """

    if not readings:
        return None

    return sum(
        item["energy_uj"]
        for item in readings.values()
    )


# ============================================================
# GNU TIME: WHOLE-PROCESS CPU MEASUREMENT
# ============================================================

def build_timed_command(command, time_binary):

    time_format = TIME_MARKER + "%U;%S"

    return [
        str(time_binary),
        "-f",
        time_format,
        "--",
        *command,
    ]


def extract_cpu_times(log_text):

    matches = TIME_PATTERN.findall(log_text)

    if not matches:

        return {
            "cpu_user_s": None,
            "cpu_system_s": None,
            "cpu_total_s": None,
        }

    user, system = matches[-1]

    user = float(user)
    system = float(system)

    return {
        "cpu_user_s": user,
        "cpu_system_s": system,
        "cpu_total_s": user + system,
    }


def clean_timing_marker(log_text):

    return TIME_PATTERN.sub("", log_text).strip()


# ============================================================
# STAGE MARKER PARSING
# ============================================================

def parse_stage_marker(line):

    """
    Parse the exact marker format emitted by PCCEncoder.cpp.

    START:
        ENERGYMAP_STAGE|stage_name|START

    END:
        ENERGYMAP_STAGE|stage_name|END|wall_ms|cpu_ms

    Returns:
        ("START", stage_name, None, None)
        ("END", stage_name, wall_ms, cpu_ms)

    Returns None if the line is not a valid stage marker.
    """

    line = line.strip()

    if not line.startswith(STAGE_PREFIX):
        return None

    parts = line.split("|")

    if len(parts) < 3:
        return None

    stage_name = parts[1]
    event = parts[2]

    if event == "START" and len(parts) == 3:
        return ("START", stage_name, None, None)

    if event == "END" and len(parts) >= 5:

        try:
            wall_ms = float(parts[3])
            cpu_ms = float(parts[4])

            return (
                "END",
                stage_name,
                wall_ms,
                cpu_ms
            )

        except ValueError:
            return None

    return None


def qualify_stage_energy(wall_ms, energy_j, status, sample_interval_s=None):
    """Garde-fou de fiabilite sur l'energie d'une etape.

    QUELLE DUREE UTILISER — le point subtil
    ----------------------------------------
    Deux durees coexistent, et elles ne sont pas egales :

        wall_ms            chronometre C++ pose DANS function()
        sample_interval_s  fenetre reelle entre les deux lectures RAPL

    La seconde est toujours PLUS LARGE : chaque lecture lance un
    `sudo -n cat`, et ces deux sous-processus sont A L'INTERIEUR de la
    fenetre d'integration du compteur. Mesure sur le lot du 08/11 :
    ~70 ms d'ecart par etape.

    Consequence, verifiee sur les 400 lignes de ce lot : les etapes
    courtes portent un PLANCHER d'energie d'environ 0,9 J, identique
    que l'etape dure 1 ms ou 14 ms. Un cout qui ne depend pas de la
    duree n'est pas le cout de l'etape : c'est celui de la mesure.
    Les intervalles NON couverts par une etape montrent le meme
    plancher (~0,91 J), ce qui le confirme.

    Juger avec `wall_ms` divisait donc une energie integree sur la
    large fenetre par la duree de la petite. Le seuil a 250 ms
    ecartait les cas ou le biais est criant (968 W) mais le laissait
    passer la ou il est seulement important : sur le lot du 08/11,
    le plancher represente 89 % de `occupancy_video_encoding` et
    81 % de `geometry_video_generation`, tous deux etiquetes « ok ».

    On juge donc sur `sample_interval_s` quand il est disponible, et
    on signale a part les lignes ou le plancher domine.
    """
    if energy_j is None or status != "ok":
        return energy_j, status

    if wall_ms is None:
        return None, "missing_wall_time"

    # Une energie negative est physiquement impossible : elle signale un
    # debordement de compteur RAPL mal rattrape, ou deux lectures dans le
    # desordre. Jamais une mesure.
    if energy_j < 0:
        return None, "negative_energy"

    # Un delta exactement nul sur une etape de plusieurs secondes veut dire
    # que le compteur n'a pas bouge : lecture ratee ou domaine RAPL fige.
    # Le laisser passer ecrirait 0 J dans le contrat, ce qu'interdit la
    # regle n1 — un zero affirme "mesure, et l'etape n'a rien consomme".
    if energy_j == 0:
        return None, "zero_delta_unreliable"

    # La duree de reference : la VRAIE fenetre si on l'a, sinon wall_ms
    # (lots anciens, ou le champ n'existait pas).
    if sample_interval_s is not None and sample_interval_s > 0:
        duree_ms = sample_interval_s * 1000.0
    else:
        duree_ms = wall_ms

    if duree_ms < MIN_RELIABLE_STAGE_MS:
        return None, "short_interval_unreliable"

    # Le plancher de mesure domine-t-il ?
    #
    # PORTEE : ce controle ne vaut que si l'on CONNAIT la fenetre reelle,
    # c'est-a-dire si la ligne a ete produite par ce harness-ci. Le
    # plancher de ~0,9 J est un artefact de SES deux `sudo -n cat` ; il
    # n'a aucune raison de valoir pour un lot instrumente autrement.
    # L'appliquer sans intervalle rejetterait toute energie inferieure a
    # ~1,8 J, y compris de vraies petites mesures.
    if (sample_interval_s is not None
            and energy_j > 0
            and (PLANCHER_MESURE_J / energy_j) > MAX_PART_PLANCHER):
        return None, "overhead_dominated"

    seconds = duree_ms / 1000.0
    if seconds > 0:
        watts = energy_j / seconds
        if watts > MAX_PLAUSIBLE_WATTS:
            return None, "implausible_power"

    return energy_j, status

    if wall_ms is None:
        return None, "missing_wall_time"

    if wall_ms < MIN_RELIABLE_STAGE_MS:
        return None, "short_interval_unreliable"

    # Une energie negative est physiquement impossible : elle signale un
    # debordement de compteur RAPL mal rattrape, ou deux lectures dans le
    # desordre. Jamais une mesure.
    if energy_j < 0:
        return None, "negative_energy"

    # Un delta exactement nul sur une etape de plusieurs secondes veut dire
    # que le compteur n'a pas bouge : lecture ratee ou domaine RAPL fige.
    # Le laisser passer ecrirait 0 J dans le contrat, ce qu'interdit la
    # regle n1 — un zero affirme "mesure, et l'etape n'a rien consomme".
    if energy_j == 0:
        return None, "zero_delta_unreliable"

    seconds = wall_ms / 1000.0
    if seconds > 0:
        watts = energy_j / seconds
        if watts > MAX_PLAUSIBLE_WATTS:
            return None, "implausible_power"

    return energy_j, status


def make_stage_row(
    job,
    stage_name,
    wall_ms,
    cpu_ms,
    energy_before,
    energy_after,
    energy_j,
    status,
    sample_interval_s=None,
):

    # Filtre applique a UN SEUL endroit : tous les appels y passent.
    energy_j, status = qualify_stage_energy(
        wall_ms, energy_j, status, sample_interval_s)

    return {
        "run_id": job["run_id"],
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "case": job["case"],
        "sequence": job["sequence"],
        "frame": job["frame"],
        "rate_point": job["rate_point"],
        "stage_name": stage_name,
        "stage_wall_ms": format_value(wall_ms, 3),
        "stage_cpu_ms": format_value(cpu_ms, 3),
        "energy_before_uj": (
            energy_before
            if energy_before is not None
            else ""
        ),
        "sample_interval_s": format_value(sample_interval_s, 4),
        "overhead_share": (
            format_value(min(1.0, PLANCHER_MESURE_J / energy_j), 3)
            if energy_j not in (None, 0) and energy_j > 0 else ""
        ),
        "energy_after_uj": (
            energy_after
            if energy_after is not None
            else ""
        ),
        "stage_energy_j": format_value(energy_j, 6),
        "measurement_status": status,
    }


# ============================================================
# TMC2 COMMAND
# ============================================================

def build_tmc2_command(
    dataset_root,
    sequence,
    frame,
    condition_cfg,
    rate_cfg,
    bitstream_path,
    reconstruction_pattern,
    compute_metrics,
    extra_params=None,
):

    info = SEQUENCES[sequence]

    dataset_root = str(
        Path(dataset_root).resolve()
    ).replace("\\", "/")

    frame_format = info["frame_format"]

    frame_pattern = (
        frame_format
        .replace("{}", "%i")
        .replace("{:04d}", "%04i")
    )

    input_pattern = (
        f"{dataset_root}/{sequence}/{sequence}/Ply/"
        f"{info['cfg']}_{frame_pattern}.ply"
    )

    command = [
        "../bin/PccAppEncoder",
        "--configurationFolder=../cfg/",
        f"--config=../cfg/common/{COMMON_CFG}",
        f"--config=../cfg/condition/{condition_cfg}",
        f"--config=../cfg/sequence/{info['cfg']}.cfg",
        f"--config=../cfg/rate/{rate_cfg}",
        f"--uncompressedDataPath={input_pattern}",
        f"--startFrameNumber={frame}",
        "--frameCount=1",
        (
            "--compressedStreamPath="
            + str(bitstream_path.resolve()).replace("\\", "/")
        ),
    ]

    if compute_metrics:

        command.extend([
            (
                "--reconstructedDataPath="
                + str(reconstruction_pattern.resolve()).replace("\\", "/")
            ),
            "--computeMetrics=1",
        ])

    # Surcharges de parametres TMC2 (balayage de parametres de controle).
    #
    # Elles viennent EN DERNIER : le parseur de PccAppEncoder applique
    # les options dans l'ordre, la derniere valeur gagne. Placees avant
    # les --config, elles seraient ecrasees par les fichiers CTC.
    if extra_params:
        command.extend(extra_params)

    return command


# ============================================================
# SINGLE EXECUTION WITH LIVE STAGE MEASUREMENT
# ============================================================

def run_one(
    build_dir,
    dataset_root,
    sequence,
    case_name,
    rate_point,
    frame,
    run_id,
    output_dir,
    log_dir,
    compute_metrics,
    rapl_root,
    time_binary,
    stage_csv_path,
    extra_params=None,
):

    output_dir.mkdir(parents=True, exist_ok=True)
    log_dir.mkdir(parents=True, exist_ok=True)

    if case_name == "case1_lossless":

        condition_cfg = CASE1_CONDITION_CFG
        rate_cfg = CASE1_RATE_CFG

    else:

        condition_cfg = CASE3_CONDITION_CFG
        rate_cfg = f"{rate_point}.cfg"

    bitstream_path = (
        output_dir
        / f"{run_id}_{sequence}_{case_name}_{rate_point}.bin"
    )

    reconstruction_pattern = (
        output_dir
        / f"{run_id}_{sequence}_{case_name}_{rate_point}_%i.ply"
    )

    log_path = (
        log_dir
        / f"{run_id}_{sequence}_{case_name}_{rate_point}.log"
    )

    command = build_tmc2_command(
        dataset_root=dataset_root,
        sequence=sequence,
        frame=frame,
        condition_cfg=condition_cfg,
        rate_cfg=rate_cfg,
        bitstream_path=bitstream_path,
        reconstruction_pattern=reconstruction_pattern,
        compute_metrics=compute_metrics,
        extra_params=extra_params,
    )

    timed_command = build_timed_command(
        command,
        time_binary
    )

    print("  Launching PccAppEncoder...")

    # Whole-process energy snapshot.
    whole_energy_before = read_rapl_energy(rapl_root)

    start_time = time.perf_counter()

    raw_log_lines = []

    # A stage may appear more than once, so retain a stack
    # of START readings for each stage name.
    active_stages = defaultdict(list)

    stage_count = 0

    return_code = -1

    try:

        process = subprocess.Popen(
            timed_command,
            cwd=build_dir,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
        )

        # Read output while TMC2 is executing.
        # This is necessary to observe START and END markers
        # before the complete encoder process terminates.

        for line in process.stdout:

            raw_log_lines.append(line)

            marker = parse_stage_marker(line)

            if marker is None:
                continue

            event, stage_name, wall_ms, cpu_ms = marker

            if event == "START":

                print(f"    [START] {stage_name}")

                # Snapshot RAPL after receiving the START marker.
                #
                # On horodate la lecture elle-meme. `wall_ms` vient du
                # chronometre C++ pose A L'INTERIEUR de function() : il est
                # strictement PLUS COURT que la fenetre sur laquelle RAPL
                # integre reellement. Juger la plausibilite avec wall_ms
                # revient a diviser une energie par une duree qui n'est pas
                # la sienne.
                sample_before = time.monotonic()
                energy_before = read_rapl_energy(rapl_root)

                active_stages[stage_name].append({
                    "energy_readings": energy_before,
                    "sample_before": sample_before,
                    "energy_before_uj": get_package_energy_value(
                        energy_before
                    ),
                })

            elif event == "END":

                print(f"    [END]   {stage_name}")

                if not active_stages[stage_name]:

                    # END without a matching START.
                    stage_row = make_stage_row(
                        job={
                            "run_id": run_id,
                            "case": case_name,
                            "sequence": sequence,
                            "frame": frame,
                            "rate_point": rate_point,
                        },
                        stage_name=stage_name,
                        wall_ms=wall_ms,
                        cpu_ms=cpu_ms,
                        energy_before=None,
                        energy_after=None,
                        energy_j=None,
                        status="missing_start_marker",
                    )

                else:

                    start_record = active_stages[stage_name].pop()

                    # Snapshot RAPL after receiving the END marker.
                    energy_after = read_rapl_energy(rapl_root)
                    # Fenetre REELLE : du debut de la lecture START a la fin
                    # de la lecture END. C'est l'intervalle sur lequel le
                    # compteur a effectivement integre.
                    sample_interval_s = (
                        time.monotonic() - start_record["sample_before"])

                    energy_before = start_record["energy_readings"]

                    energy_j = calculate_rapl_energy(
                        energy_before,
                        energy_after
                    )

                    energy_after_uj = get_package_energy_value(
                        energy_after
                    )

                    if not energy_before or not energy_after:

                        measurement_status = "rapl_read_failed"

                    elif energy_j is None:

                        measurement_status = "rapl_delta_unavailable"

                    else:

                        measurement_status = "ok"

                    stage_row = make_stage_row(
                        job={
                            "run_id": run_id,
                            "case": case_name,
                            "sequence": sequence,
                            "frame": frame,
                            "rate_point": rate_point,
                        },
                        stage_name=stage_name,
                        wall_ms=wall_ms,
                        cpu_ms=cpu_ms,
                        energy_before=start_record["energy_before_uj"],
                        energy_after=energy_after_uj,
                        energy_j=energy_j,
                        status=measurement_status,
                        # La vraie fenetre d'integration, pas le
                        # chronometre C++ : c'est elle qui doit juger.
                        sample_interval_s=sample_interval_s,
                    )

                append_csv(
                    stage_csv_path,
                    stage_row,
                    STAGE_FIELDS
                )

                stage_count += 1

                print(
                    "      Wall:",
                    format_value(wall_ms, 3),
                    "ms | CPU:",
                    format_value(cpu_ms, 3),
                    "ms | Energy:",
                    stage_row["stage_energy_j"],
                    "J |",
                    stage_row["measurement_status"]
                )

        return_code = process.wait()

    except OSError as exc:

        raw_log_lines.append(str(exc) + "\n")

        return_code = -1

    elapsed = time.perf_counter() - start_time

    # Whole-process energy snapshot.
    whole_energy_after = read_rapl_energy(rapl_root)

    whole_energy_j = calculate_rapl_energy(
        whole_energy_before,
        whole_energy_after
    )

    raw_log_text = "".join(raw_log_lines)

    # Any START markers without END markers are incomplete.
    for stage_name, records in active_stages.items():

        for record in records:

            stage_row = make_stage_row(
                job={
                    "run_id": run_id,
                    "case": case_name,
                    "sequence": sequence,
                    "frame": frame,
                    "rate_point": rate_point,
                },
                stage_name=stage_name,
                wall_ms=None,
                cpu_ms=None,
                energy_before=record["energy_before_uj"],
                energy_after=None,
                energy_j=None,
                status="missing_end_marker",
            )

            append_csv(
                stage_csv_path,
                stage_row,
                STAGE_FIELDS
            )

            stage_count += 1

    # Whole-process CPU time.
    cpu_times = extract_cpu_times(raw_log_text)

    log_text = clean_timing_marker(raw_log_text)

    # Preserve the original TMC2 log.
    log_path.write_text(
        log_text,
        encoding="utf-8",
        errors="replace"
    )

    # --------------------------------------------------------
    # ORIGINAL MEASUREMENTS
    # --------------------------------------------------------

    ply_path = get_input_ply(
        dataset_root,
        sequence,
        frame
    )

    point_count = get_point_count(ply_path)

    bitstream_bytes = (
        bitstream_path.stat().st_size
        if bitstream_path.exists()
        else None
    )

    component_sizes = extract_component_sizes(log_text)

    metrics = extract_metrics(log_text)

    occupancy_bpp = calculate_bpp(
        component_sizes["occupancy_bytes"],
        point_count
    )

    geometry_bpp = calculate_bpp(
        component_sizes["geometry_bytes"],
        point_count
    )

    attribute_bpp = calculate_bpp(
        component_sizes["attribute_bytes"],
        point_count
    )

    total_bpp = calculate_bpp(
        bitstream_bytes,
        point_count
    )

    # --------------------------------------------------------
    # RESULTS ROW
    # --------------------------------------------------------

    row = {
        "run_id": run_id,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "case": case_name,
        "sequence": sequence,
        "frame": frame,
        "rate_point": rate_point,
        "geometry_qp": "",
        "attribute_qp": "",
        "occupancy_precision": "",
        "return_code": return_code,
        "status": "success" if return_code == 0 else "failed",

        "process_wall_s_including_metrics": format_value(
            elapsed, 3
        ),

        "cpu_user_s": format_value(
            cpu_times["cpu_user_s"], 3
        ),

        "cpu_system_s": format_value(
            cpu_times["cpu_system_s"], 3
        ),

        "cpu_total_s": format_value(
            cpu_times["cpu_total_s"], 3
        ),

        "rapl_package_energy_j": format_value(
            whole_energy_j, 6
        ),

        "input_points": (
            point_count if point_count is not None else ""
        ),

        "bitstream_bytes": (
            bitstream_bytes if bitstream_bytes is not None else ""
        ),

        "occupancy_bytes_from_log": (
            component_sizes["occupancy_bytes"]
            if component_sizes["occupancy_bytes"] is not None
            else ""
        ),

        "geometry_bytes_from_log": (
            component_sizes["geometry_bytes"]
            if component_sizes["geometry_bytes"] is not None
            else ""
        ),

        "attribute_bytes_from_log": (
            component_sizes["attribute_bytes"]
            if component_sizes["attribute_bytes"] is not None
            else ""
        ),

        "occupancy_bpp": format_value(occupancy_bpp),
        "geometry_bpp": format_value(geometry_bpp),
        "attribute_bpp": format_value(attribute_bpp),
        "total_bpp": format_value(total_bpp),

        "psnr_p2point": format_value(
            metrics["psnr_p2point"], 4
        ),

        "psnr_p2plane": format_value(
            metrics["psnr_p2plane"], 4
        ),

        "psnr_y": format_value(metrics["psnr_y"], 4),
        "psnr_u": format_value(metrics["psnr_u"], 4),
        "psnr_v": format_value(metrics["psnr_v"], 4),

        "log_file": str(log_path),
        "bitstream_file": str(bitstream_path),
    }

    if case_name == "case3_lossy":

        qp = CASE3_QP[rate_point]

        row["geometry_qp"] = qp["geometry_qp"]
        row["attribute_qp"] = qp["attribute_qp"]

        row["occupancy_precision"] = (
            qp["occupancy_precision"]
        )

    if stage_count == 0:

        print(
            "  WARNING: no ENERGYMAP_STAGE markers were detected. "
            "Check that the instrumented encoder binary is being used."
        )

    return row


# ============================================================
# EXPERIMENT PLAN
# ============================================================

def build_jobs(args):

    jobs = []

    for sequence in args.sequences:

        frame = SEQUENCES[sequence]["frame"]

        if not args.case3_only:

            for repetition in range(
                1,
                args.case1_repetitions + 1
            ):

                jobs.append({
                    "case": "case1_lossless",
                    "sequence": sequence,
                    "frame": frame,
                    "rate_point": "ctc-r5-lossless",
                    "repeat": repetition,
                })

        if not args.case1_only:

            for rate in args.rates:

                for repetition in range(
                    1,
                    args.case3_repetitions + 1
                ):

                    jobs.append({
                        "case": "case3_lossy",
                        "sequence": sequence,
                        "frame": frame,
                        "rate_point": rate,
                        "repeat": repetition,
                    })

    random.Random(args.seed).shuffle(jobs)

    for index, job in enumerate(jobs, start=1):
        job["run_id"] = f"V{index:03d}"

    return jobs


def print_plan(jobs, args):

    print("\n" + "=" * 75)
    print("TMC2 EXPERIMENTS + STAGE-LEVEL ENERGYMAPPING")
    print("=" * 75)

    print("Sequences:", ", ".join(args.sequences))

    if not args.case3_only:

        print(
            "Case 1: Lossless | "
            f"{args.case1_repetitions} repetitions"
        )

    if not args.case1_only:

        print(
            "Case 3: Lossy | "
            f"Rates: {', '.join(args.rates)} | "
            f"{args.case3_repetitions} repetitions per rate"
        )

    print("Total executions:", len(jobs))
    print("Random seed:", args.seed)
    print("Metrics enabled:", not args.no_metrics)
    print("RAPL root:", args.rapl_root)

    print("\nExecution plan:")

    for job in jobs[:20]:

        print(
            f"{job['run_id']} | "
            f"{job['case']} | "
            f"{job['sequence']} | "
            f"frame={job['frame']} | "
            f"{job['rate_point']} | "
            f"rep={job['repeat']}"
        )

    if len(jobs) > 20:
        print(f"... {len(jobs) - 20} additional executions")

    print("=" * 75)


def write_plan(path, jobs):

    path.parent.mkdir(parents=True, exist_ok=True)

    fields = [
        "run_id",
        "case",
        "sequence",
        "frame",
        "rate_point",
        "repeat",
    ]

    with open(
        path,
        "w",
        newline="",
        encoding="utf-8"
    ) as f:

        writer = csv.DictWriter(
            f,
            fieldnames=fields
        )

        writer.writeheader()
        writer.writerows(jobs)


# ============================================================
# MAIN
# ============================================================

def calibrer_mesure(rapl_root, lectures=11):
    """Mesure le cout de NOTRE instrument, et regle les seuils dessus.

    PRINCIPE
    --------
    On enchaine N lectures du compteur SANS aucun travail entre elles.
    Le delta median entre deux lectures consecutives, c'est le plancher :
    l'energie qu'une mesure coute a elle seule. Sur le lot du 9/11 ce
    plancher valait ~0,90 J (deux `sudo cat`). En lecture directe il
    s'effondre a quelques millijoules.

    Les seuils sont ensuite REGLES sur ce plancher mesure, au lieu
    d'etre codes en dur :

      MIN_RELIABLE_STAGE_MS = 280 ms/J x plancher, borne a [20, 250] ms
        (280 ms/J reproduit exactement le reglage historique :
         0,904 J -> 250 ms ; la borne basse de 20 ms protege contre la
         granularite de mise a jour du compteur RAPL, que nous n'avons
         pas pu verifier et ne voulons pas sous-estimer)

      PLANCHER_MESURE_J = le plancher mesure
        (le garde `overhead_dominated` devient donc exact sur CETTE
         machine, au lieu d'utiliser la valeur du portable de Mohamed)

    Chaque chiffre publie reste accompagne de sample_interval_s et
    overhead_share : la calibration est verifiable apres coup.
    """
    global MIN_RELIABLE_STAGE_MS, PLANCHER_MESURE_J

    serie = []
    t0 = time.monotonic()
    avant = read_rapl_energy(rapl_root)
    for _ in range(max(3, lectures)):
        t1 = time.monotonic()
        apres = read_rapl_energy(rapl_root)
        delta = calculate_rapl_energy(avant, apres)
        serie.append((time.monotonic() - t1, delta))
        avant = apres
    duree_totale = time.monotonic() - t0

    durees = sorted(x[0] for x in serie)
    deltas = sorted(x[1] for x in serie if x[1] is not None)
    if not deltas:
        print("  [CALIBRATION] impossible de lire le compteur : "
              "seuils par defaut conserves "
              f"({MIN_RELIABLE_STAGE_MS:.0f} ms / {PLANCHER_MESURE_J} J)")
        return None

    duree_lecture = durees[len(durees) // 2]
    plancher = max(deltas[len(deltas) // 2], 1e-4)

    MIN_RELIABLE_STAGE_MS = min(250.0, max(20.0, 280.0 * plancher))
    PLANCHER_MESURE_J = plancher

    mode = "directe" if _LECTURE_DIRECTE else "sudo cat"
    print(f"  [CALIBRATION] lecture {mode} : {duree_lecture * 1000:.2f} ms "
          f"par lecture, plancher {plancher:.4f} J")
    print(f"                seuil de fiabilite regle a "
          f"{MIN_RELIABLE_STAGE_MS:.0f} ms "
          f"(etait 250 ms sur le lot du 9/11)")
    return {
        "mode": mode,
        "duree_lecture_s": duree_lecture,
        "plancher_j": plancher,
        "seuil_ms": MIN_RELIABLE_STAGE_MS,
        "duree_calibration_s": duree_totale,
    }


def verifier_instrumentation(tmc2_root):
    """Refuse un TMC2 sans sondes, AVANT de perdre 4 heures.

    POURQUOI UN CONTROLE AUTOMATIQUE
    ---------------------------------
    Mohamed a deux copies de TMC2 : `mpeg-pcc-tmc2` (instrumentee,
    15 sondes) et `mpeg-pcc-tmc2-clean` (aucune, pour la validation
    de qualite). Viser la mauvaise ferait tourner le lot 4 h pour
    produire un tmc2_stage_energy.csv ne contenant qu'un en-tete —
    sans la moindre erreur, avec status=success sur les 80 lignes.

    Le guide demandait un `grep -c energyMapProfileStage` a la main.
    Un garde-fou qui depend de l'operateur n'en est pas un : sur un
    lot lance le soir et laisse sans surveillance, l'avertissement
    defile parmi des centaines de lignes et personne ne le voit.

    `run_liu_protocol.py` et `run_rate_sweep.py` ont deja ce controle.
    Ce script-ci, dont c'est TOUTE la raison d'etre, ne l'avait pas.
    """
    source = (Path(tmc2_root) / "source" / "lib" / "PccLibEncoder"
              / "source" / "PCCEncoder.cpp")
    if not source.exists():
        sys.exit(
            f"\nPCCEncoder.cpp introuvable sous {tmc2_root}.\n"
            f"Attendu : {source}\n"
            f"Le sous-module TMC2 est-il bien initialise ?\n")

    n = source.read_text(encoding="utf-8",
                         errors="replace").count("energyMapProfileStage")
    if n == 0:
        sys.exit(
            "\nARRET — ce TMC2 n'est PAS instrumente.\n\n"
            f"Aucune sonde energyMapProfileStage dans :\n  {source}\n\n"
            "Ce lot mesure l'energie PAR ETAPE. Sans sondes, il "
            "tournerait ~4 h pour\nproduire un fichier vide.\n\n"
            "Pointer --tmc2-root vers la copie dont PCCEncoder.cpp "
            "contient les sondes.\nVerifier avec : grep -c "
            "energyMapProfileStage <TMC2>/source/lib/PccLibEncoder/"
            "source/PCCEncoder.cpp\n(doit afficher 15 — le NOM du "
            "dossier ne prouve rien, depuis le 14/11 la copie "
            "'clean' est elle aussi instrumentee).\n")

    print(f"  TMC2 instrumente : {n} sonde(s) detectee(s).")
    return n


def main():

    parser = argparse.ArgumentParser(
        description=(
            "TMC2 Case 1 and Case 3 experiments "
            "with whole-process and stage-level energy measurements."
        )
    )

    parser.add_argument(
        "--tmc2-root",
        type=Path,
        help="TMC2 repository root."
    )

    parser.add_argument(
        "--dataset-root",
        type=Path,
        help="Dataset directory containing longdress/, loot/, etc."
    )

    parser.add_argument(
        "--sequences",
        nargs="+",
        default=sorted(SEQUENCES),
        choices=sorted(SEQUENCES)
    )

    parser.add_argument(
        "--rates",
        nargs="+",
        default=CASE3_RATES,
        choices=CASE3_RATES
    )

    parser.add_argument(
        "--case1-repetitions",
        type=int,
        default=5
    )

    parser.add_argument(
        "--case3-repetitions",
        type=int,
        default=3
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=20261101
    )

    parser.add_argument(
        "--cooldown",
        type=int,
        default=120
    )

    parser.add_argument(
        "--no-warmup",
        action="store_true"
    )

    parser.add_argument(
        "--no-metrics",
        action="store_true",
        help="Disable reconstruction and PSNR calculation."
    )

    parser.add_argument(
        "--case1-only",
        action="store_true"
    )

    parser.add_argument(
        "--case3-only",
        action="store_true"
    )

    parser.add_argument(
        "--dry-run",
        action="store_true"
    )

    parser.add_argument(
        "--rapl-root",
        type=Path,
        default=DEFAULT_RAPL_ROOT
    )

    parser.add_argument(
        "--time-binary",
        type=Path,
        default=DEFAULT_TIME_BINARY
    )

    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ROOT / "data" / "final_energy_mapping_v2"
    )

    args = parser.parse_args()

    if args.case1_only and args.case3_only:
        parser.error(
            "Cannot use --case1-only and --case3-only together."
        )

    if args.case1_repetitions < 1:
        parser.error("--case1-repetitions must be >= 1")

    if args.case3_repetitions < 1:
        parser.error("--case3-repetitions must be >= 1")

    if args.cooldown < 0:
        parser.error("--cooldown must be >= 0")

    jobs = build_jobs(args)

    output_dir = args.output_dir.resolve()

    # Main results CSV.
    csv_path = output_dir / "tmc2_paper_results.csv"

    # New stage-level energy CSV.
    stage_csv_path = output_dir / "tmc2_stage_energy.csv"

    plan_path = output_dir / "tmc2_paper_run_plan.csv"

    logs_dir = output_dir / "logs"
    bitstreams_dir = output_dir / "bitstreams"

    print_plan(jobs, args)

    write_plan(plan_path, jobs)

    print("\nPlan written to:", plan_path)

    if args.dry_run:
        print("\nDry run: no encoding was performed.")
        return 0

    if args.tmc2_root is None:
        parser.error("--tmc2-root is required.")

    if args.dataset_root is None:
        parser.error("--dataset-root is required.")

    tmc2_root = args.tmc2_root.resolve()
    dataset_root = args.dataset_root.resolve()

    build_dir = tmc2_root / "build"
    encoder = tmc2_root / "bin" / "PccAppEncoder"

    if not build_dir.is_dir():
        parser.error(f"TMC2 build directory not found: {build_dir}")

    if not encoder.is_file():
        parser.error(f"PccAppEncoder not found: {encoder}")

    # Controle bloquant : un TMC2 sans sondes = 4 h perdues.
    verifier_instrumentation(tmc2_root)

    time_binary = args.time_binary.resolve()

    if not time_binary.is_file():
        parser.error(f"GNU time not found: {time_binary}")

    # Validate input PLY files.
    for sequence in args.sequences:

        frame = SEQUENCES[sequence]["frame"]

        ply = get_input_ply(
            dataset_root,
            sequence,
            frame
        )

        if not ply.is_file():
            parser.error(f"Input PLY not found: {ply}")

    # --------------------------------------------------------
    # RAPL VALIDATION
    # --------------------------------------------------------

    initial_rapl = read_rapl_energy(args.rapl_root)

    if not initial_rapl:

        print(
            "\nWARNING: RAPL package counters could not be read."
        )

        print(
            "Whole-process and stage energy values may be empty."
        )

        print(
            "Check sudo authorization and powercap permissions."
        )

    else:

        print("\nDetected RAPL package domains:")

        for domain in initial_rapl:
            print("  ", domain)

        # Calibration : mesurer le cout de l'instrument sur CETTE
        # machine et regler les seuils de fiabilite dessus.
        calibrer_mesure(args.rapl_root)

    # --------------------------------------------------------
    # AVOID MIXING OLD AND NEW MEASUREMENTS
    # --------------------------------------------------------

    if csv_path.exists():
        parser.error(
            f"CSV already exists: {csv_path}\n"
            "Move or rename it before starting a new experiment."
        )

    if stage_csv_path.exists():
        parser.error(
            f"Stage CSV already exists: {stage_csv_path}\n"
            "Move or rename it before starting a new experiment."
        )

    logs_dir.mkdir(parents=True, exist_ok=True)
    bitstreams_dir.mkdir(parents=True, exist_ok=True)

    # --------------------------------------------------------
    # WARM-UP
    # --------------------------------------------------------

    if not args.no_warmup and jobs:

        first = jobs[0]

        print("\nWarm-up execution (discarded)...")

        if first["case"] == "case1_lossless":

            condition_cfg = CASE1_CONDITION_CFG
            rate_cfg = CASE1_RATE_CFG

        else:

            condition_cfg = CASE3_CONDITION_CFG
            rate_cfg = f"{first['rate_point']}.cfg"

        warmup_bin = bitstreams_dir / "warmup.bin"
        warmup_rec = bitstreams_dir / "warmup_%i.ply"

        warmup_cmd = build_tmc2_command(
            dataset_root,
            first["sequence"],
            first["frame"],
            condition_cfg,
            rate_cfg,
            warmup_bin,
            warmup_rec,
            not args.no_metrics,
        )

        warmup = subprocess.run(
            warmup_cmd,
            cwd=build_dir,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            errors="replace",
        )

        print("Warm-up return code:", warmup.returncode)

        if args.cooldown:
            time.sleep(args.cooldown)

    # --------------------------------------------------------
    # EXPERIMENT EXECUTION
    # --------------------------------------------------------

    failed = 0

    for index, job in enumerate(jobs, start=1):

        print(
            f"\n[{index}/{len(jobs)}] "
            f"{job['run_id']} | "
            f"{job['case']} | "
            f"{job['sequence']} | "
            f"{job['rate_point']} | "
            f"repeat={job['repeat']}"
        )

        row = run_one(
            build_dir=build_dir,
            dataset_root=dataset_root,
            sequence=job["sequence"],
            case_name=job["case"],
            rate_point=job["rate_point"],
            frame=job["frame"],
            run_id=job["run_id"],
            output_dir=bitstreams_dir,
            log_dir=logs_dir,
            compute_metrics=not args.no_metrics,
            rapl_root=args.rapl_root,
            time_binary=time_binary,
            stage_csv_path=stage_csv_path,
        )

        append_csv(
            csv_path,
            row,
            RESULT_FIELDS
        )

        print("  Status:", row["status"])

        print(
            "  Process wall time:",
            row["process_wall_s_including_metrics"],
            "seconds"
        )

        print(
            "  CPU user time:",
            row["cpu_user_s"],
            "seconds"
        )

        print(
            "  CPU system time:",
            row["cpu_system_s"],
            "seconds"
        )

        print(
            "  Total CPU time:",
            row["cpu_total_s"],
            "seconds"
        )

        print(
            "  Whole-process RAPL energy:",
            row["rapl_package_energy_j"],
            "J"
        )

        print(
            "  Bitstream:",
            row["bitstream_bytes"],
            "bytes"
        )

        print(
            "  Total bitrate:",
            row["total_bpp"],
            "bpp"
        )

        print(
            "  Y-PSNR:",
            row["psnr_y"],
            "dB"
        )

        if not row["occupancy_bytes_from_log"]:
            print("  WARNING: occupancy size not parsed.")

        if not row["geometry_bytes_from_log"]:
            print("  WARNING: geometry size not parsed.")

        if not row["attribute_bytes_from_log"]:
            print("  WARNING: attribute size not parsed.")

        if row["status"] != "success":
            failed += 1

        if index < len(jobs) and args.cooldown:

            print(f"  Cooldown: {args.cooldown} seconds")

            time.sleep(args.cooldown)

    # --------------------------------------------------------
    # SUMMARY
    # --------------------------------------------------------

    print("\n" + "=" * 75)
    print("EXPERIMENTS FINISHED")
    print("=" * 75)

    print(
        f"Successful executions: {len(jobs) - failed}/{len(jobs)}"
    )

    print("Failed executions:", failed)

    print("Main results CSV:", csv_path)
    print("Stage energy CSV:", stage_csv_path)
    print("Logs:", logs_dir)
    print("Bitstreams and reconstructions:", bitstreams_dir)

    print()
    print(
        "NOTE: process_wall_s_including_metrics includes "
        "reconstruction and metric calculation when enabled."
    )

    print(
        "Whole-process and stage RAPL values are CPU package-level "
        "measurements, not process-exclusive energy."
    )

    print(
        "Stage energy readings are approximate because Python "
        "samples RAPL after receiving the C++ marker."
    )

    print(
        "The sum of stage energy values is not expected to equal "
        "whole-process energy exactly."
    )

    print("=" * 75)

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())