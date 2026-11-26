import json
from pathlib import Path

import requests

from ..config import CONFIG_FILE, DEFAULT_CONFIG, load_config, save_config

STATIC_FEEDS = (
    "system_information",
    "station_information",
    "vehicle_types",
)


def _find_feed_urls(index):
    feeds = {}

    def visit(value):
        if isinstance(value, dict):
            name = value.get("name")
            url = value.get("url")
            if name in STATIC_FEEDS and isinstance(url, str):
                feeds[name] = url
            for child in value.values():
                visit(child)
        elif isinstance(value, list):
            for child in value:
                visit(child)

    visit(index)
    missing = set(STATIC_FEEDS) - feeds.keys()
    if missing:
        raise ValueError("flux GBFS manquants : " + ", ".join(sorted(missing)))
    return feeds


def init(force=False):
    if CONFIG_FILE.exists() and not force:
        print("Configuration déjà existante.")
        config = load_config()
    else:
        save_config(DEFAULT_CONFIG)
        print("Configuration créée :", CONFIG_FILE)
        config = DEFAULT_CONFIG

    data_dir = Path(config["data"]["folder"])
    network_dir = data_dir / config['network']['name']
    network_dir.mkdir(parents=True, exist_ok=True)
    print("Dossier de données créé :", data_dir)

    try:
        response = requests.get(config["network"]["gbfs_url"], timeout=10)
        response.raise_for_status()
        feeds = _find_feed_urls(response.json())

        downloaded = {}
        for feed_name in STATIC_FEEDS:
            response = requests.get(feeds[feed_name], timeout=10)
            response.raise_for_status()
            downloaded[feed_name] = response.json()

        stations = downloaded["station_information"]["data"]["stations"]
        if not isinstance(stations, list):
            raise ValueError("réponse station_information invalide")

        for feed_name, payload in downloaded.items():
            path = network_dir / f"{feed_name}.json"
            path.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
    except (requests.RequestException, ValueError, KeyError, TypeError) as error:
        print(f"Avertissement : connexion à {config['network']['name']} impossible ({error}).")
        return

    print(f"Connexion à {config['network']['name']} : OK ({len(stations)} stations)")
    