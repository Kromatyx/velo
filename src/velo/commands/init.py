import requests

from ..config import CONFIG_FILE, DEFAULT_CONFIG, load_config, save_config
from ..gbfs import download_static_feeds, get_network_dir


def init(force=False):
    if CONFIG_FILE.exists() and not force:
        print("Configuration déjà existante.")
        config = load_config()
    else:
        save_config(DEFAULT_CONFIG)
        print("Configuration créée :", CONFIG_FILE)
        config = DEFAULT_CONFIG

    network_dir = get_network_dir(config)
    network_dir.mkdir(parents=True, exist_ok=True)
    print("Dossier de données créé :", network_dir.parent)

    try:
        station_count, _ = download_static_feeds(config)
    except (OSError, OverflowError, requests.RequestException, ValueError, KeyError, TypeError) as error:
        print(f"Avertissement : connexion à {config['network']['name']} impossible ({error}).")
        return

    print(f"Connexion à {config['network']['name']} : OK ({station_count} stations)")
