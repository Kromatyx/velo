import json
from datetime import datetime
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


def download_static_feeds(gbfs_url):
    response = requests.get(gbfs_url, timeout=10)
    response.raise_for_status()
    feed_urls = _find_feed_urls(response.json())

    feeds = {}
    for feed_name in STATIC_FEEDS:
        response = requests.get(feed_urls[feed_name], timeout=10)
        response.raise_for_status()
        feeds[feed_name] = response.json()

    station_information = feeds["station_information"]
    stations = station_information["data"]["stations"]
    if not isinstance(stations, list):
        raise ValueError("réponse station_information invalide")

    last_updated = station_information["last_updated"]
    if isinstance(last_updated, bool) or not isinstance(last_updated, (int, float)):
        raise ValueError("date last_updated invalide dans station_information")

    updated_at = datetime.fromtimestamp(last_updated).astimezone()
    return feeds, len(stations), updated_at


def save_static_feeds(data_folder, feeds):
    network_dir = Path(data_folder) / "vlille"
    network_dir.mkdir(parents=True, exist_ok=True)
    for feed_name, payload in feeds.items():
        path = network_dir / f"{feed_name}.json"
        path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    return network_dir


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
        feeds, station_count, _ = download_static_feeds(config["network"]["gbfs_url"])
        save_static_feeds(data_dir, feeds)
    except (
        OSError,
        OverflowError,
        requests.RequestException,
        ValueError,
        KeyError,
        TypeError,
    ) as error:
        print(f"Avertissement : connexion à {config['network']['name']} impossible ({error}).")
        return

    print(f"Connexion à {config['network']['name']} : OK ({station_count} stations)")