import requests

from ..config import load_config
from .init import download_static_feeds, save_static_feeds


def refresh():
    config = load_config()
    try:
        feeds, station_count, updated_at = download_static_feeds(
            config["network"]["gbfs_url"]
        )
        save_static_feeds(config["data"]["folder"], feeds)
    except (
        OSError,
        OverflowError,
        requests.RequestException,
        ValueError,
        KeyError,
        TypeError,
    ) as error:
        raise SystemExit(
            f"Erreur lors de l'actualisation de {config['network']['name']} : {error}"
        ) from error

    print(
        f"{config['network']['name']} mis à jour le "
        f"{updated_at:%d/%m/%Y à %H:%M} ({station_count} stations)"
    )