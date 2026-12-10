# WIP readme, utiliser Rich & Textual peut etre
import datetime as dt
import logging

import requests

from ..config import load_config
from ..gbfs import (
    download_station_status,
    get_static_feeds_age_days,
    load_station_information,
    load_system_information,
)

logger = logging.getLogger(__name__)

# Affiche un avertissement si les fichiers statiques datent de plus de max_age_days jours
def check_refresh_needed(config):
    max_age_days = config["refresh"]["max_age_days"]
    age_days = get_static_feeds_age_days(config)
    if age_days is None:
        logger.warning("données du réseau manquantes, lancez « velo refresh »")
    elif age_days > max_age_days:
        logger.warning(
            "les données du réseau datent de %d jours (maximum %d), lancez « velo refresh »",
            int(age_days),
            max_age_days,
        )

def get_nb_operationals_stations(station_status):
    nb_operationals_stations = 0
    for station in station_status["data"]["stations"]:
        if station["is_renting"]:
            nb_operationals_stations += 1
    return nb_operationals_stations

def get_nb_empty_stations(station_status):
    nb_empty_stations = 0
    for station in station_status["data"]["stations"]:
            if (station["is_renting"]) and (station["num_bikes_available"] == 0):
                 nb_empty_stations += 1
    return nb_empty_stations

def get_nb_full_stations(station_status):
    nb_full_stations = 0
    for station in station_status["data"]["stations"]:
            if station["is_renting"] and (station["num_docks_available"] == 0):
                 nb_full_stations += 1
    return nb_full_stations

def get_nb_bikes_avalaible(station_status):
    nb_bikes_available = 0
    for station in station_status["data"]["stations"]:
        if station["is_renting"]:
            nb_bikes_available += station["num_bikes_available"]
    return nb_bikes_available

def get_nb_slots_avalaible(station_status):
    nb_slots_available = 0
    for station in station_status["data"]["stations"]:
        if station["is_renting"]:
            nb_slots_available += station["num_docks_available"]
    return nb_slots_available

def get_occupancy_rate(station_status):
    nb_bikes_available = get_nb_bikes_avalaible(station_status)
    nb_slots_available = get_nb_slots_avalaible(station_status)
    total = nb_bikes_available + nb_slots_available
    if total == 0:
        return 0
    return 100*nb_bikes_available/total

def status():
    config = load_config()
    try:
        station_information = load_station_information(config)
        system_information = load_system_information(config)
        station_status = download_station_status(config)
    except (requests.RequestException, ValueError, KeyError, TypeError) as error:
        raise SystemExit(str(error)) from error

    system_name = system_information["data"]["name"]

    timestamp = station_status["last_updated"]
    last_update = dt.datetime.fromtimestamp(timestamp).strftime("%d/%m/%Y %H:%M")

    nb_stations_total = len(station_information["data"]["stations"])
    nb_operationals_stations = get_nb_operationals_stations(station_status)
    nb_non_operationals_stations = nb_stations_total-nb_operationals_stations
    nb_empty_stations = get_nb_empty_stations(station_status)
    nb_full_stations = get_nb_full_stations(station_status)

    nb_bikes_available = get_nb_bikes_avalaible(station_status)
    nb_slots_available = get_nb_slots_avalaible(station_status)
    occupancy_rate = get_occupancy_rate(station_status)

    print(f"{system_name} - donneés du {last_update}")
    print()
    print(f"Stations    en service {nb_operationals_stations:<4}/{nb_stations_total:4}  hors service: {nb_non_operationals_stations}")
    print(f"            vides {nb_empty_stations:<4}            pleines {nb_full_stations}")
    print(f"Vélos       disponilbes {nb_bikes_available:<5}     places libres {nb_slots_available}")
    print(f"            taux de remplissage {round(occupancy_rate)}%")

    # Demande de refresh si les fichiers qui changent rarement sont trop vieux
    check_refresh_needed(config)