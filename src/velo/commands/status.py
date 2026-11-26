from ..config import CONFIG_FILE

import yaml
import json
import datetime as dt
import requests

def get_station_status(): 
    gbfs_root = requests.get(config["network"]["gbfs_url"])
    if gbfs_root.status_code == 200:
        data = gbfs_root.json()
        for feed in data["data"]["en"]["feeds"]:
            if feed["name"] == "station_status":
                station_status_request = requests.get(feed["url"])
                if station_status_request.status_code == 200:
                    station_status = station_status_request.json()
                    return station_status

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
station_status = get_station_status()
        
system_name = system_information["data"]["name"]
timestamp = station_status["last_updated"]
last_update = dt.datetime.fromtimestamp(timestamp).strftime("%d/%m/%Y %H:%M")

print(f"{system_name} - donneés du {last_update}")
print()
print(f"Stations")