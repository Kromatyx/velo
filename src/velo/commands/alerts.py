import datetime as dt
import re
from pathlib import Path

import requests

from ..config import DEFAULT_CONFIG, load_config
from ..models import Alerts, Station, StationStatus


def _find_feed_url(index, feed_name):
    def visit(value):
        if isinstance(value, dict):
            if value.get("name") == feed_name and isinstance(value.get("url"), str):
                return value["url"]
            for child in value.values():
                url = visit(child)
                if url:
                    return url
        elif isinstance(value, list):
            for child in value:
                url = visit(child)
                if url:
                    return url
        return None

    return visit(index)


def get_station_status(config):
    """Télécharge et valide le statut actuel des stations."""
    response = requests.get(config["network"]["gbfs_url"], timeout=10)
    response.raise_for_status()
    index = response.json()

    station_status_url = _find_feed_url(index, "station_status")
    if not station_status_url:
        raise ValueError("flux GBFS station_status manquant")

    response = requests.get(station_status_url, timeout=10)
    response.raise_for_status()
    payload = response.json()

    stations = payload.get("data", {}).get("stations")
    last_updated = payload.get("last_updated")
    if not isinstance(stations, list):
        raise ValueError("réponse station_status invalide")
    if isinstance(last_updated, bool) or not isinstance(last_updated, (int, float)):
        raise ValueError("date last_updated invalide dans station_status")

    return payload


def _network_directory(config):
    data_folder = Path(config["data"]["folder"])
    network_name = str(config["network"]["name"])
    candidates = [
        data_folder / "vlille",
        data_folder / network_name,
        data_folder / re.sub(r"[^A-Za-z0-9_-]+", "-", network_name).strip("-").lower(),
    ]
    for candidate in candidates:
        if candidate.is_dir():
            return candidate
    return candidates[0]


def _load_station_information(config):
    path = _network_directory(config) / "station_information.json"
    try:
        import json

        with path.open("r", encoding="utf-8") as file:
            payload = json.load(file)
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"impossible de lire {path}: {error}") from error

    stations = payload.get("data", {}).get("stations")
    if not isinstance(stations, list):
        raise ValueError("réponse station_information invalide")
    return payload


def _build_station(station_data):
    station_id = str(station_data.get("station_id", ""))
    name = station_data.get("name", station_id)
    if not station_id:
        raise ValueError("station_information contient une station sans identifiant")

    lat = station_data.get("lat")
    lon = station_data.get("lon")
    if isinstance(lat, bool) or not isinstance(lat, (int, float)):
        lat = 0.0
    if isinstance(lon, bool) or not isinstance(lon, (int, float)):
        lon = 0.0

    capacity = station_data.get("capacity")
    if isinstance(capacity, bool) or not isinstance(capacity, int):
        capacity = None

    return Station(
        station_id=station_id,
        name=str(name),
        lat=float(lat),
        lon=float(lon),
        capacity=capacity,
    )


def _build_status(raw_status):
    required = (
        "station_id",
        "num_bikes_available",
        "num_docks_available",
        "is_installed",
        "is_renting",
        "is_returning",
    )
    if any(field not in raw_status for field in required):
        raise ValueError("ligne station_status invalide")

    station_id = str(raw_status["station_id"])
    bikes = raw_status["num_bikes_available"]
    docks = raw_status["num_docks_available"]
    if (
        isinstance(bikes, bool)
        or not isinstance(bikes, int)
        or bikes < 0
        or isinstance(docks, bool)
        or not isinstance(docks, int)
        or docks < 0
    ):
        raise ValueError("nombre de vélos ou de places invalide")

    flags = (
        raw_status["is_installed"],
        raw_status["is_renting"],
        raw_status["is_returning"],
    )
    if any(not isinstance(flag, bool) for flag in flags):
        raise ValueError("état de station invalide")

    last_reported = raw_status.get("last_reported")
    if last_reported is None:
        last_reported = dt.datetime.now().timestamp()
    if isinstance(last_reported, bool) or not isinstance(last_reported, (int, float)):
        raise ValueError("date last_reported invalide")

    return StationStatus(
        station_id=station_id,
        bikes=bikes,
        docks=docks,
        is_installed=flags[0],
        is_renting=flags[1],
        is_returning=flags[2],
        last_reported=dt.datetime.fromtimestamp(last_reported).astimezone(),
    )


def calculate_alerts(config, station_status_payload, low_bikes, low_docks):
    """Calcule les alertes sans les afficher."""
    last_updated = station_status_payload.get("last_updated")
    if isinstance(last_updated, bool) or not isinstance(last_updated, (int, float)):
        raise ValueError("date last_updated invalide dans station_status")

    station_information = _load_station_information(config)
    station_by_id = {
        str(raw["station_id"]): _build_station(raw)
        for raw in station_information["data"]["stations"]
    }

    timestamp = dt.datetime.fromtimestamp(
        station_status_payload["last_updated"]
    ).astimezone()

    out_of_service = []
    empty = []
    full = []

    for raw_status in station_status_payload["data"]["stations"]:
        status = _build_status(raw_status)
        station = station_by_id.get(status.station_id)
        if station is None:
            continue

        operational = status.is_installed and status.is_renting and status.is_returning
        if not operational:
            out_of_service.append(station)
            continue

        if status.bikes <= low_bikes:
            empty.append((station, status))
        if status.docks <= low_docks:
            full.append((station, status))

    return Alerts(
        timestamp=timestamp,
        out_of_service=out_of_service,
        empty=empty,
        full=full,
    )


def get_alerts(config, low_bikes=None, low_docks=None):
    """API pratique utilisée par les commandes et les tests."""
    if low_bikes is None:
        low_bikes = config.get("alerts", {}).get(
            "low_bikes",
            DEFAULT_CONFIG["alerts"]["low_bikes"],
        )
    if low_docks is None:
        low_docks = config.get("alerts", {}).get(
            "low_docks",
            DEFAULT_CONFIG["alerts"]["low_docks"],
        )
    if not isinstance(low_bikes, int) or isinstance(low_bikes, bool) or low_bikes < 0:
        raise ValueError("alerts.low_bikes ne peut pas être négatif")
    if not isinstance(low_docks, int) or isinstance(low_docks, bool) or low_docks < 0:
        raise ValueError("alerts.low_docks ne peut pas être négatif")

    payload = get_station_status(config)
    return calculate_alerts(config, payload, low_bikes, low_docks)


def _print_station_with_bikes(item):
    station, status = item
    return f"{station.station_id} {station.name} ({status.bikes})"


def _print_station_with_docks(item):
    station, status = item
    count = status.docks
    label = "place" if count == 1 else "places"
    return f"{station.station_id} {station.name} ({count} {label})"


def alerts(low_bikes=None, low_docks=None):
    config = load_config()
    try:
        result = get_alerts(config, low_bikes=low_bikes, low_docks=low_docks)
    except (
        OSError,
        OverflowError,
        requests.RequestException,
        ValueError,
        KeyError,
        TypeError,
    ) as error:
        raise SystemExit(f"Erreur lors de la récupération des alertes : {error}") from error

    print(
        f"{config['network']['name']} - alertes du "
        f"{result.timestamp:%d/%m/%Y à %H:%M}"
    )

    if result.is_empty:
        print("Aucune alerte.")
        return

    sections = []

    if result.out_of_service:
        names = ", ".join(
            f"{station.station_id} {station.name}"
            for station in result.out_of_service
        )
        sections.append(f"Hors service ({len(result.out_of_service)}) {names}")

    if result.empty:
        names = ", ".join(_print_station_with_bikes(item) for item in result.empty)
        sections.append(f"Vide ou presque ({len(result.empty)}) {names}")

    if result.full:
        names = ", ".join(_print_station_with_docks(item) for item in result.full)
        sections.append(f"Pleine ou presque ({len(result.full)}) {names}")

    print()
    print("\n\n".join(sections))