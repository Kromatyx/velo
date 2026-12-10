import logging

import requests

from ..config import CONFIG_FILE, DEFAULT_CONFIG, load_config, save_config
from ..gbfs import download_static_feeds, get_network_dir

logger = logging.getLogger(__name__)


def init(force=False):
    if CONFIG_FILE.exists() and not force:
        logger.info("Configuration déjà existante : %s", CONFIG_FILE)
        config = load_config()
    else:
        save_config(DEFAULT_CONFIG)
        logger.info("Configuration créée : %s", CONFIG_FILE)
        config = DEFAULT_CONFIG

    network_dir = get_network_dir(config)
    network_dir.mkdir(parents=True, exist_ok=True)
    logger.info("Dossier de données créé : %s", network_dir.parent)

    try:
        station_count, _ = download_static_feeds(config)
    except (OSError, OverflowError, requests.RequestException, ValueError, KeyError, TypeError) as error:
        logger.warning("connexion à %s impossible (%s)", config["network"]["name"], error)
        return

    logger.info("Connexion à %s : OK (%d stations)", config["network"]["name"], station_count)
