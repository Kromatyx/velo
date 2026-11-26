from ..config import CONFIG_FILE
import yaml

station_information = ""
system_information = ""
vehicle_types = ""

with open(CONFIG_FILE, "r") as file:
    config = yaml.safe_load(file)
    DATA_PATH = (config["data"]["folder"])

    station_information_path = DATA_PATH + "/vlille/station_information.json"
    system_information_path = DATA_PATH + "/vlille/system_information.json"
    vehicle_types_path = DATA_PATH + "/vlille/vehicle_types.json"

    with open(station_information_path, "r") as file:
        station_information = yaml.safe_load(file)
    with open(system_information_path, "r") as file:
        system_information = yaml.safe_load(file)
    with open(vehicle_types_path, "r") as file:
        vehicle_types = yaml.safe_load(file)

system_name = system_information["data"]["name"]

if __name__ == "__main__":
    print(f"{system_name}")