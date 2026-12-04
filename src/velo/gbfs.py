import json
from datetime import datetime
from pathlib import Path

import requests

from velo.config import load_config

# Fichiers qui changent rarement (téléchargés par velo init / velo refresh)
STATIC_FEEDS = ("system_information", "station_information", "vehicle_types")


class GbfsError(ValueError):
    """Données GBFS absentes ou invalides."""


# Lit la config locale (config par défaut si velo init n'a pas encore été lancé)
def get_config_file():
    return load_config()


# ---------- Téléchargement (download) ----------

# Télécharge un fichier JSON à partir de son URL
def download_json(url):
    response = requests.get(url, timeout=10)
    response.raise_for_status()
    return response.json()


# Télécharge gbfs.json, le fichier racine qui liste les URLs de tous les flux
def download_gbfs_root(config=None):
    if config is None:
        config = get_config_file()
    return download_json(config["network"]["gbfs_url"])


# Renvoie l'URL d'un flux (ex. "station_status") trouvée dans gbfs.json
def get_feed_url(gbfs_root, feed_name):
    for feed in gbfs_root["data"]["en"]["feeds"]:
        if feed["name"] == feed_name:
            return feed["url"]
    raise GbfsError(f"flux GBFS {feed_name} introuvable")


# Télécharge un flux à partir de son nom (ex. "station_status")
def download_feed(feed_name, config=None):
    gbfs_root = download_gbfs_root(config)
    return download_json(get_feed_url(gbfs_root, feed_name))


# Télécharge l'état temps réel des stations (vélos et places disponibles)
def download_station_status(config=None):
    return download_feed("station_status", config)


# Télécharge la liste des stations (nom, position, capacité)
def download_station_information(config=None):
    return download_feed("station_information", config)


# Télécharge les infos générales du réseau (nom, opérateur...)
def download_system_information(config=None):
    return download_feed("system_information", config)


# Télécharge les types de vélos du réseau
def download_vehicle_types(config=None):
    return download_feed("vehicle_types", config)


# Télécharge les 3 fichiers statiques et les enregistre dans le dossier du réseau
# Renvoie (nombre de stations, date de mise à jour)
def download_static_feeds(config=None):
    if config is None:
        config = get_config_file()

    gbfs_root = download_gbfs_root(config)
    feeds = {}
    for feed_name in STATIC_FEEDS:
        feeds[feed_name] = download_json(get_feed_url(gbfs_root, feed_name))

    stations = feeds["station_information"]["data"]["stations"]
    last_updated = feeds["station_information"]["last_updated"]

    network_dir = get_network_dir(config)
    network_dir.mkdir(parents=True, exist_ok=True)
    for feed_name, payload in feeds.items():
        path = network_dir / f"{feed_name}.json"
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    return len(stations), datetime.fromtimestamp(last_updated).astimezone()


# ---------- Lecture des fichiers enregistrés (load) ----------

# Renvoie le dossier où sont enregistrés les fichiers du réseau
def get_network_dir(config=None):
    if config is None:
        config = get_config_file()
    return Path(config["data"]["folder"]) / config["network"]["name"]


# Lit un fichier enregistré par velo init / velo refresh (ex. "station_information")
def load_feed(feed_name, config=None):
    path = get_network_dir(config) / f"{feed_name}.json"
    try:
        with open(path, "r", encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError as error:
        raise GbfsError(f"{path} introuvable, lancez « velo refresh »") from error
    except json.JSONDecodeError as error:
        raise GbfsError(f"fichier invalide : {path}") from error


# Lit la liste des stations enregistrée (station_information.json)
def load_station_information(config=None):
    return load_feed("station_information", config)


# Lit les infos générales du réseau enregistrées (system_information.json)
def load_system_information(config=None):
    return load_feed("system_information", config)


# Lit les types de vélos enregistrés (vehicle_types.json)
def load_vehicle_types(config=None):
    return load_feed("vehicle_types", config)


# Renvoie directement la liste des stations enregistrées
def load_stations(config=None):
    return load_station_information(config)["data"]["stations"]


# Renvoie l'âge en jours du plus ancien des fichiers statiques (None s'il en manque un)
def get_static_feeds_age_days(config=None):
    network_dir = get_network_dir(config)
    try:
        oldest = min((network_dir / f"{feed}.json").stat().st_mtime for feed in STATIC_FEEDS)
    except FileNotFoundError:
        return None
    return (datetime.now().timestamp() - oldest) / 86400
