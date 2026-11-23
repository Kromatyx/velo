"""Configuration de l'outil : lecture, validation, chemins et priorités.
"""

import logging
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

logger = logging.getLogger(__name__)

# --------------------------------------------------------------------------
# Constantes
# --------------------------------------------------------------------------

CONFIG_DIR = Path.home() / ".config" / "velo"
CONFIG_PATH = CONFIG_DIR / "config.yaml"
DEFAULT_DATA_DIR = Path.home() / ".local" / "share" / "velo"

LOG_LEVELS = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}

MIN_COLLECT_INTERVAL = 60  # secondes, imposé par le cahier des charges
MIN_DASHBOARD_REFRESH = 60  # secondes, imposé par le cahier des charges
MAX_FAVORITES = 10  # identique pour tous les groupes (cahier des charges)

# Noms des trois fichiers qui changent rarement.
STATIC_FILES = ("system_information", "station_information", "vehicle_types")

# Valeurs par défaut : utilisées quand une ligne manque dans config.yaml.
DEFAULTS: dict[str, Any] = {
    "network": {
        "name": "V'Lille",
        "gbfs_url": "https://media.ilevia.fr/opendata/gbfs.json",
    },
    "data": {"folder": str(DEFAULT_DATA_DIR)},
    "refresh": {"max_age_days": 7},
    "collect": {"interval_seconds": 120},
    "alerts": {"low_bikes": 2, "low_docks": 2},
    "dashboard": {"refresh_seconds": 60},
    "logging": {"level": "INFO"},
}


class ConfigError(Exception):
    """Configuration invalide (le message nomme le réglage concerné)."""


# --------------------------------------------------------------------------
# L'objet Config
# --------------------------------------------------------------------------


def slugify(name: str) -> str:
    """Transforme un nom de réseau en nom de dossier : "V'Lille" -> "vlille"."""
    text = unicodedata.normalize("NFKD", name)
    text = text.encode("ascii", "ignore").decode("ascii").lower()
    return re.sub(r"[^a-z0-9]+", "", text) or "reseau"


@dataclass(frozen=True)
class Config:
    """Configuration validée, utilisable partout dans l'outil."""

    network_name: str
    gbfs_url: str
    data_folder: Path
    max_age_days: int
    collect_interval: int
    low_bikes: int
    low_docks: int
    dashboard_refresh: int
    log_level: str

    # -- Chemins : tous calculés ici, pour que personne ne les reconstruise --

    @property
    def network_slug(self) -> str:
        """Nom du dossier du réseau (ex. "vlille")."""
        return slugify(self.network_name)

    @property
    def network_dir(self) -> Path:
        """<dossier de données>/vlille/"""
        return self.data_folder / self.network_slug

    @property
    def history_dir(self) -> Path:
        """<dossier de données>/vlille/history/ (un CSV par jour)."""
        return self.network_dir / "history"

    @property
    def favorites_path(self) -> Path:
        """Favoris, séparés par réseau (utile pour le bonus multi-réseaux)."""
        return self.network_dir / "favorites.json"

    @property
    def log_path(self) -> Path:
        """Fichier de log."""
        return self.data_folder / "velo.log"

    def static_path(self, name: str) -> Path:
        """Chemin d'un des trois fichiers rares (ex. "station_information")."""
        return self.network_dir / f"{name}.json"

    def csv_path(self, day: str) -> Path:
        """Chemin du CSV d'un jour (day au format AAAA-MM-JJ)."""
        return self.history_dir / f"{day}.csv"


# --------------------------------------------------------------------------
# Validation
# --------------------------------------------------------------------------


def _section(raw: dict, section: str) -> dict:
    """Renvoie une section de réglages, ou une erreur claire."""
    value = raw.get(section)
    if not isinstance(value, dict):
        raise ConfigError(f"Section '{section}' : un bloc de réglages est attendu.")
    return value


def _int(raw: dict, section: str, key: str, minimum: int) -> int:
    """Lit un entier et vérifie le minimum, sinon erreur claire."""
    value = _section(raw, section).get(key)
    name = f"{section}.{key}"
    if isinstance(value, bool) or not isinstance(value, int):
        raise ConfigError(f"Réglage '{name}' : un entier est attendu (reçu {value!r}).")
    if value < minimum:
        raise ConfigError(f"Réglage '{name}' : doit être >= {minimum} (reçu {value}).")
    return value


def _str(raw: dict, section: str, key: str) -> str:
    """Lit une chaîne non vide, sinon erreur claire."""
    value = _section(raw, section).get(key)
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(
            f"Réglage '{section}.{key}' : une chaîne non vide est attendue."
        )
    return value.strip()


def validate(raw: dict) -> Config:
    """Valide un dictionnaire de configuration et renvoie un Config."""
    url = _str(raw, "network", "gbfs_url")
    if not url.startswith(("http://", "https://")):
        raise ConfigError("Réglage 'network.gbfs_url' : doit commencer par http(s)://.")

    level = _str(raw, "logging", "level").upper()
    if level not in LOG_LEVELS:
        raise ConfigError(
            f"Réglage 'logging.level' : valeurs possibles {sorted(LOG_LEVELS)}."
        )

    return Config(
        network_name=_str(raw, "network", "name"),
        gbfs_url=url,
        data_folder=Path(_str(raw, "data", "folder")).expanduser(),
        max_age_days=_int(raw, "refresh", "max_age_days", 1),
        collect_interval=_int(raw, "collect", "interval_seconds", MIN_COLLECT_INTERVAL),
        low_bikes=_int(raw, "alerts", "low_bikes", 0),
        low_docks=_int(raw, "alerts", "low_docks", 0),
        dashboard_refresh=_int(
            raw, "dashboard", "refresh_seconds", MIN_DASHBOARD_REFRESH
        ),
        log_level=level,
    )


# --------------------------------------------------------------------------
# Lecture du fichier
# --------------------------------------------------------------------------


def _merge(defaults: dict, user: dict) -> dict:
    """Fusionne la config de l'utilisateur sur les défauts.

    Exemple : si l'utilisateur n'écrit que interval_seconds: 300,
    on garde 300 et on remplit tout le reste avec les défauts.
    """
    result = dict(defaults)
    for key, value in user.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _merge(result[key], value)
        else:
            result[key] = value
    return result


def _warn_unknown(defaults: dict, user: dict, prefix: str = "") -> None:
    """Journalise un avertissement pour chaque réglage inconnu (faute de frappe)."""
    for key, value in user.items():
        name = f"{prefix}{key}"
        if key not in defaults:
            logger.warning("Réglage inconnu ignoré dans config.yaml : '%s'", name)
        elif isinstance(value, dict) and isinstance(defaults[key], dict):
            _warn_unknown(defaults[key], value, f"{name}.")


def load_config(path: Path = CONFIG_PATH) -> Config:
    """Charge config.yaml, fusionne avec les défauts et valide.

    Si le fichier n'existe pas, les défauts sont utilisés.
    Lève ConfigError (message clair) si le fichier est invalide.
    """
    user: dict = {}
    if path.exists():
        try:
            with path.open(encoding="utf-8") as f:
                user = yaml.safe_load(f) or {}
        except yaml.YAMLError as exc:
            raise ConfigError(f"{path} : YAML invalide ({exc}).") from exc
        except OSError as exc:
            raise ConfigError(f"{path} : lecture impossible ({exc}).") from exc
        if not isinstance(user, dict):
            raise ConfigError(f"{path} : le fichier doit contenir des réglages.")
        _warn_unknown(DEFAULTS, user)
    return validate(_merge(DEFAULTS, user))


# --------------------------------------------------------------------------
# Écriture (velo init)
# --------------------------------------------------------------------------


def _q(text: str) -> str:
    """Met une chaîne entre quotes YAML (sûr pour les apostrophes et les \\ Windows)."""
    return "'" + text.replace("'", "''") + "'"


def default_config_text() -> str:
    """Texte de config.yaml avec commentaires, à partir de DEFAULTS."""
    d = DEFAULTS
    return (
        "network:\n"
        f"  name: {_q(d['network']['name'])}\n"
        f"  gbfs_url: {_q(d['network']['gbfs_url'])}\n"
        "data:\n"
        f"  folder: {_q(d['data']['folder'])}\n"
        "refresh:\n"
        f"  max_age_days: {d['refresh']['max_age_days']}  # au-delà : avertissement\n"
        "collect:\n"
        f"  interval_seconds: {d['collect']['interval_seconds']}  # minimum 60\n"
        "alerts:\n"
        f"  low_bikes: {d['alerts']['low_bikes']}  # ce nombre de vélos ou moins : presque vide\n"
        f"  low_docks: {d['alerts']['low_docks']}  # ce nombre de places ou moins : presque pleine\n"
        "dashboard:\n"
        f"  refresh_seconds: {d['dashboard']['refresh_seconds']}  # minimum 60\n"
        "logging:\n"
        f"  level: {d['logging']['level']}\n"
    )


def write_default_config(path: Path = CONFIG_PATH, force: bool = False) -> bool:
    """Crée config.yaml (utilisé par velo init).

    Renvoie False si le fichier existe déjà et que force est False
    (le fichier n'est alors pas modifié).
    """
    if path.exists() and not force:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        f.write(default_config_text())
    return True


def ensure_data_dirs(config: Config) -> None:
    """Crée le dossier de données, celui du réseau et celui de l'historique."""
    config.history_dir.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------------------------------
# Priorité option de commande > config.yaml
# --------------------------------------------------------------------------


def resolve(option: Any, config_value: Any) -> Any:
    """Priorité : option de la commande > valeur de config.yaml.

    Exemple : velo alerts --low-bikes 5 -> resolve(5, cfg.low_bikes)    = 5
              velo alerts               -> resolve(None, cfg.low_bikes) = 2
    """
    return option if option is not None else config_value


def resolve_int(option: int | None, config_value: int, name: str, minimum: int) -> int:
    """Comme resolve(), mais vérifie aussi le minimum de l'option.

    Exemple : resolve_int(args.interval, cfg.collect_interval, "--interval", 60)
    refuse velo collect --interval 30 avec un message clair.
    """
    value = resolve(option, config_value)
    if value < minimum:
        raise ConfigError(f"Option '{name}' : doit être >= {minimum} (reçu {value}).")
    return value