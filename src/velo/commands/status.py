# WIP manque la gestion d'erreur, le logging, readme, utiliser Rich & Textual peut etre
from ..config import CONFIG_FILE
from velo.gbfs import get_station_status

import yaml
import json
import datetime as dt
import time
from pathlib import Path

STATIC_FEEDS = ("system_information", "station_information", "vehicle_types")

# Renvoie l'âge en jours du plus ancien des trois fichiers statiques
def get_static_feeds_age_days(network_dir):
    try:
        oldest = min((network_dir / f"{feed}.json").stat().st_mtime for feed in STATIC_FEEDS)
    except FileNotFoundError:
        return None
    return (time.time() - oldest) / 86400

# Affiche un avertissement si les fichiers statiques datent de plus de max_age_days jours
def check_refresh_needed(network_dir, max_age_days):
    age_days = get_static_feeds_age_days(network_dir)
    if age_days is None:
        print("Avertissement : données du réseau manquantes, lancez « velo refresh »")
    elif age_days > max_age_days:
        print(
            f"Avertissement : les données du réseau datent de {int(age_days)} jours "
            f"(maximum {max_age_days}), lancez « velo refresh »"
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

# Récupérer le nombre total d'emplacement de vélos
def get_network_total_capacity(station_information):
    network_total_capacity = 0
    for station in station_information["data"]["stations"]:
        network_total_capacity += station["capacity"]
    return network_total_capacity

# Récupérer le taux de remplissage des stations en pourcentage
def get_occupancy_rate(station_status, station_information):
    network_total_capacity = get_network_total_capacity(station_information)
    nb_slots_available = get_nb_slots_avalaible(station_status)
    return 100*nb_slots_available/network_total_capacity

def status():
    # Fichiers jsons du réseau
    station_information = ""
    system_information = ""
    station_status = ""

    # Ouverture fichier de conifg local
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as file:
            config = yaml.safe_load(file)
            # Chemins vers les datas locales téléchargées par velo init
            DATA_PATH = (config["data"]["folder"])

            station_information_path = DATA_PATH + "/" + config["network"]["name"] + "/station_information.json"
            system_information_path = DATA_PATH + "/" + config["network"]["name"] + "/system_information.json"

            # Récupération des JSON téléchargés
            try:
                with open(station_information_path, "r", encoding="utf-8") as file:
                    station_information = json.load(file)
            except FileNotFoundError:
                    print("Fichier introuvable")
            try:
                with open(system_information_path, "r", encoding="utf-8") as file:
                    system_information = json.load(file)
            except FileNotFoundError:
                    print("Fichier introuvable")
    except FileNotFoundError:
        print("Fichier introuvable")

    # Récupération station status
    station_status = get_station_status()
            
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
    occupancy_rate = get_occupancy_rate(station_status, station_information)

    print(f"{system_name} - donneés du {last_update}")
    print()
    print(f"Stations    en service {nb_operationals_stations:<4}/{nb_stations_total:4}  hors service: {nb_non_operationals_stations}")
    print(f"            vides {nb_empty_stations:<4}            pleines {nb_full_stations}")
    print(f"Vélos       disponilbes {nb_bikes_available:<5}     places libres {nb_slots_available}")
    print(f"            taux de remplissage {round(occupancy_rate)}%")

    # Demande de refresh si les fichiers qui changent rarement sont trop vieux
    network_dir = Path(config["data"]["folder"]) / config["network"]["name"]
    check_refresh_needed(network_dir, config["refresh"]["max_age_days"])