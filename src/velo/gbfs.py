import requests
import yaml
from pathlib import Path
from velo.config import CONFIG_FILE

config = ""
try:
    with open(CONFIG_FILE, "r") as file:
        config = yaml.safe_load(file)
except FileNotFoundError:
    print("Fichier introuvable")

data_dir = Path(config["data"]["folder"])
network_dir = data_dir / config['network']['name']
network_dir.mkdir(parents=True, exist_ok=True)

def get_gbfs_root():
    try:
        gbfs_root = requests.get(config["network"]["gbfs_url"], timeout=10)
        gbfs_root.raise_for_status()
        return gbfs_root.json()
    except requests.HTTPError as e:
        print(e)

gbfs_root = get_gbfs_root()

def get_station_information():
    for feed in gbfs_root["data"]["en"]["feeds"]:
        if feed["name"] == "station_information":
            try:
                station_information = requests.get(feed["url"], timeout=10)
                station_information.raise_for_status()
                return station_information.json()
            except requests.RequestException as e:
                print(e)

def get_system_information():
    for feed in gbfs_root["data"]["en"]["feeds"]:
        if feed["name"] == "system_information":
            try:
                system_information = requests.get(feed["url"], timeout=10)
                system_information.raise_for_status()
                return system_information.json()
            except requests.RequestException as e:
                print(e)

def get_vehicle_types():
    for feed in gbfs_root["data"]["en"]["feeds"]:
        if feed["name"] == "vehicle_types":
            try:
                vehicle_types = requests.get(feed["url"], timeout=10)
                vehicle_types.raise_for_status()
                return vehicle_types.json()
            except requests.RequestException as e:
                print(e)

def get_station_status():
    for feed in gbfs_root["data"]["en"]["feeds"]:
        if feed["name"] == "station_status":
            try:
                station_status = requests.get(feed["url"], timeout=10)
                station_status.raise_for_status()
                return station_status.json()
            except requests.RequestException as e:
                print(e)

if __name__ == "__main__":
    get_station_information()