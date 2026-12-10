import json
import logging

import requests

from ..config import CONFIG_DIR, load_config
from ..gbfs import GbfsError, download_station_status, load_stations

FAVORITES_FILE = CONFIG_DIR / "favorites.json"
MAX_FAVORITES = 10

logger = logging.getLogger(__name__)


class FavoritesError(ValueError):
    """Erreur lisible par l'utilisateur lors de la gestion des favoris."""


def _load_favorites():
    if not FAVORITES_FILE.exists():
        return []

    try:
        favorites = json.loads(FAVORITES_FILE.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise FavoritesError(f"Fichier de favoris invalide : {FAVORITES_FILE}") from error

    if not isinstance(favorites, list) or not all(
        isinstance(station_id, str) for station_id in favorites
    ):
        raise FavoritesError(f"Fichier de favoris invalide : {FAVORITES_FILE}")
    return favorites


def _save_favorites(favorites):
    FAVORITES_FILE.parent.mkdir(parents=True, exist_ok=True)
    FAVORITES_FILE.write_text(
        json.dumps(favorites, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def _load_stations(config):
    try:
        return load_stations(config)
    except (GbfsError, KeyError, TypeError) as error:
        raise FavoritesError(str(error)) from error


def add_favorite(station_id):
    config = load_config()
    stations = _load_stations(config)
    if not any(str(station.get("station_id")) == station_id for station in stations):
        raise FavoritesError(f"La station {station_id} n'existe pas.")

    favorites = _load_favorites()
    if station_id in favorites:
        raise FavoritesError(f"La station {station_id} est déjà dans les favoris.")
    if len(favorites) >= MAX_FAVORITES:
        raise FavoritesError(
            "La liste contient déjà 10 favoris. Retirez-en un avant d'en ajouter."
        )

    favorites.append(station_id)
    _save_favorites(favorites)
    logger.info("Station %s ajoutée aux favoris.", station_id)


def remove_favorite(station_id):
    favorites = _load_favorites()
    if station_id not in favorites:
        raise FavoritesError(f"La station {station_id} n'est pas dans les favoris.")

    favorites.remove(station_id)
    _save_favorites(favorites)
    logger.info("Station %s retirée des favoris.", station_id)


def show_favorites():
    favorites = _load_favorites()
    if not favorites:
        print("Aucun favori. Ajoutez-en avec : velo favorites add <id>")
        return

    config = load_config()
    stations = _load_stations(config)
    station_by_id = {
        str(station["station_id"]): station
        for station in stations
        if "station_id" in station
    }

    try:
        status_data = download_station_status(config)
    except (requests.RequestException, ValueError) as error:
        raise FavoritesError(f"Impossible de récupérer l'état des stations : {error}") from error

    if not isinstance(status_data, dict) or not isinstance(
        status_data.get("data", {}).get("stations"), list
    ):
        raise FavoritesError("Impossible de récupérer l'état des stations.")

    status_by_id = {
        str(status["station_id"]): status
        for status in status_data["data"]["stations"]
        if "station_id" in status
    }
    rows = []
    for station_id in favorites:
        station = station_by_id.get(station_id)
        status = status_by_id.get(station_id)
        rows.append(
            (
                station_id,
                station.get("name", "Station inconnue") if station else "Station inconnue",
                status.get("num_bikes_available", "-") if status else "-",
                status.get("num_docks_available", "-") if status else "-",
            )
        )

    headers = ("ID", "Station", "Vélos", "Places")
    widths = [
        max(len(headers[index]), *(len(str(row[index])) for row in rows))
        for index in range(len(headers))
    ]
    print("  ".join(f"{header:<{widths[index]}}" for index, header in enumerate(headers)))
    for row in rows:
        print("  ".join(f"{value:<{widths[index]}}" for index, value in enumerate(row)))


def favorites(action=None, station_id=None):
    if action is None:
        show_favorites()
    elif action == "add":
        add_favorite(station_id)
    elif action == "remove":
        remove_favorite(station_id)