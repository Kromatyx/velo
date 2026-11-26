# WIP manque la gestion d'erreur, le logging, readme, demande de refresh

from ..config import CONFIG_FILE

import yaml
import json
import datetime as dt
import requests

# Recupérer stationstatus.json dans une variable
def get_station_status(config): 
    gbfs_root = requests.get(config["network"]["gbfs_url"])
    if gbfs_root.status_code == 200:
        data = gbfs_root.json()
        for feed in data["data"]["en"]["feeds"]:
            if feed["name"] == "station_status":
                station_status_request = requests.get(feed["url"])
                if station_status_request.status_code == 200:
                    station_status = station_status_request.json()
                    return station_status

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
    vehicle_types = ""
    station_status = ""

    # Ouverture fichier de conifg local
    with open(CONFIG_FILE, "r") as file:
        config = yaml.safe_load(file)
        # Chemins vers les datas locales téléchargées par velo init
        DATA_PATH = (config["data"]["folder"])

        station_information_path = DATA_PATH + "/" + config["network"]["name"] + "/station_information.json"
        system_information_path = DATA_PATH + "/" + config["network"]["name"] + "/system_information.json"
        vehicle_types_path = DATA_PATH + "/" + config["network"]["name"] + "/vehicle_types.json"

        # Récupération des JSON téléchargés
        with open(station_information_path, "r") as file:
            station_information = json.load(file)
        with open(system_information_path, "r") as file:
            system_information = json.load(file)
        with open(vehicle_types_path, "r") as file:
            vehicle_types = json.load(file)

    # Récupération station status
    station_status = get_station_status(config)
            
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