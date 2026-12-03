from pathlib import Path
import yaml

CONFIG_DIR = Path.home() / ".config" / "velo"
CONFIG_FILE = CONFIG_DIR / "config.yaml"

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


def load_config():
    if not CONFIG_FILE.exists():
        return DEFAULT_CONFIG

    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def save_config(config):
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)

    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        yaml.safe_dump(config, f, allow_unicode=True, sort_keys=False)


def validate_config(config):
    if config["collect"]["interval_seconds"] < 60:
        raise ValueError("collect.interval_seconds doit être supérieur ou égal à 60")

    if config["dashboard"]["refresh_seconds"] < 60:
        raise ValueError("dashboard.refresh_seconds doit être supérieur ou égal à 60")

    if config["alerts"]["low_bikes"] < 0:
        raise ValueError("alerts.low_bikes ne peut pas être négatif")

    if config["alerts"]["low_docks"] < 0:
        raise ValueError("alerts.low_docks ne peut pas être négatif")

    if config["refresh"]["max_age_days"] < 0:
        raise ValueError("refresh.max_age_days ne peut pas être négatif")

    if not config["network"]["name"]:
        raise ValueError("network.name ne peut pas être vide")

    if not config["network"]["gbfs_url"].startswith("https://"):
        raise ValueError("network.gbfs_url doit être une URL HTTPS")

    return True

