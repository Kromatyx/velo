import copy
from pathlib import Path

import yaml

CONFIG_DIR = Path.home() / ".config" / "velo"
CONFIG_FILE = CONFIG_DIR / "config.yaml"

LOG_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")

DEFAULT_CONFIG = {
    "network": {
        "name": "V'Lille",
        "gbfs_url": "https://media.ilevia.fr/opendata/gbfs.json",
    },
    "data": {
        "folder": str(Path.home() / ".local" / "share" / "velo"),
    },
    "refresh": {
        "max_age_days": 7,
    },
    "collect": {
        "interval_seconds": 120,
    },
    "alerts": {
        "low_bikes": 2,
        "low_docks": 2,
    },
    "dashboard": {
        "refresh_seconds": 60,
    },
    "logging": {
        "level": "INFO",
    },
}


class ConfigError(ValueError):
    """Configuration invalide : le message nomme le réglage concerné."""


def _merge(defaults, values):
    """Complète values avec les valeurs par défaut (récursivement)."""
    merged = copy.deepcopy(defaults)
    for key, value in values.items():
        if isinstance(merged.get(key), dict) and isinstance(value, dict):
            merged[key] = _merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def load_config():
    """Lit config.yaml ; un réglage absent prend la valeur par défaut du code."""
    if not CONFIG_FILE.exists():
        return copy.deepcopy(DEFAULT_CONFIG)

    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            values = yaml.safe_load(f)
    except yaml.YAMLError as error:
        mark = getattr(error, "problem_mark", None)
        where = f" (erreur ligne {mark.line + 1})" if mark else ""
        raise ConfigError(f"{CONFIG_FILE} n'est pas un fichier YAML valide{where}") from error

    if values is None:
        values = {}
    if not isinstance(values, dict):
        raise ConfigError(f"{CONFIG_FILE} doit contenir des sections (network, data, ...)")
    return _merge(DEFAULT_CONFIG, values)


def save_config(config):
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)

    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        yaml.safe_dump(config, f, allow_unicode=True, sort_keys=False)


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def validate_config(config):
    """Vérifie chaque réglage ; lève ConfigError en nommant le premier invalide."""
    for section in DEFAULT_CONFIG:
        if not isinstance(config.get(section), dict):
            raise ConfigError(f"{section} doit être une section (réglages en dessous)")

    name = config["network"]["name"]
    if not isinstance(name, str) or not name.strip():
        raise ConfigError("network.name ne peut pas être vide")

    url = config["network"]["gbfs_url"]
    if not isinstance(url, str) or not url.startswith("https://"):
        raise ConfigError("network.gbfs_url doit être une URL HTTPS")

    folder = config["data"]["folder"]
    if not isinstance(folder, str) or not folder.strip():
        raise ConfigError("data.folder doit être un chemin de dossier")

    minimums = {
        ("refresh", "max_age_days"): 0,
        ("collect", "interval_seconds"): 60,
        ("alerts", "low_bikes"): 0,
        ("alerts", "low_docks"): 0,
        ("dashboard", "refresh_seconds"): 60,
    }
    for (section, key), minimum in minimums.items():
        value = config[section][key]
        if not _is_int(value) or value < minimum:
            raise ConfigError(
                f"{section}.{key} doit être un entier supérieur ou égal à {minimum} "
                f"(valeur actuelle : {value!r})"
            )

    level = config["logging"]["level"]
    if not isinstance(level, str) or level.upper() not in LOG_LEVELS:
        raise ConfigError(
            f"logging.level doit valoir {', '.join(LOG_LEVELS)} (valeur actuelle : {level!r})"
        )

    return True
