"""Le contrat de données, en un seul endroit.

Tout script qui lit ou écrit des mesures importe ce module. Changer une
constante ici est un changement de contrat : cela se discute avec l'autre
binôme avant d'être commité (voir docs/DATA_SCHEMA.md).
"""

# ---------------------------------------------------------------------
# Étapes mesurées — liste FERMÉE.
#
# Un nom hors de cette liste est rejeté par le validateur. Ce n'est pas
# de la rigidité : un nom libre fait disparaître silencieusement une
# étape des statistiques, sans que personne s'en aperçoive.
#
# Pour ajouter un regroupement d'étapes (quand la granularité de mesure
# est insuffisante pour les isoler), ajouter le nom ICI et documenter la
# raison dans docs/DATA_SCHEMA.md.
# ---------------------------------------------------------------------
STAGES = (
    "patch_generation",
    "packing",
    "occupancy",
    "geometry_image",
    "attribute_image",
    "video_encoding",
    "reconstruction",
)

PLATFORMS = ("fedora", "windows")

# Domaines RAPL. Vide est permis (= énergie non mesurée).
ENERGY_DOMAINS = ("pkg", "pp0", "pp1", "dram")

# ---------------------------------------------------------------------
# Colonnes des deux fichiers
# ---------------------------------------------------------------------
STAGE_COLUMNS = (
    "run_id",
    "platform",
    "gof_id",
    "stage",
    "wall_ms",
    "user_ms",
    "energy_j",       # peut être vide — JAMAIS 0 pour dire "non mesuré"
    "energy_domain",  # vide si energy_j est vide
)

METADATA_COLUMNS = (
    "run_id",
    "platform",
    "sequence",
    "config_id",
    "frame_count",
    "gof_size",
    "threads",
    "repeat",
    "run_index",      # position dans l'ordre RANDOMISÉ, pas l'ordre de saisie
    "seed",
    "tmc2_commit",
    "compiler",
    "cpu",
    "os",
    "ac_power",
    "notes",
)

# Colonnes dont l'absence rend le fichier inutilisable.
STAGE_REQUIRED = ("run_id", "platform", "gof_id", "stage", "wall_ms", "user_ms")
METADATA_REQUIRED = ("run_id", "platform", "sequence", "config_id", "threads")

# Chemins par défaut, relatifs à la racine du dépôt.
DEFAULT_STAGE_FILE = "data/raw/stage_measurements.csv"
DEFAULT_METADATA_FILE = "data/raw/run_metadata.csv"
