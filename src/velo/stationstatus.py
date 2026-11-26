import requests
import yaml
from .config import CONFIG_FILE

config = ""

with open(CONFIG_FILE, "r") as file:
    config = yaml.safe_load(file)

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