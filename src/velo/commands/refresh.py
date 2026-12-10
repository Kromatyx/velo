import logging

import requests

from ..config import load_config
from ..gbfs import download_static_feeds

logger = logging.getLogger(__name__)


def refresh():
    config = load_config()
    try:
        station_count, updated_at = download_static_feeds(config)
    except (OSError, OverflowError, requests.RequestException, ValueError, KeyError, TypeError) as error:
        raise SystemExit(
            f"actualisation de {config['network']['name']} impossible : {error}"
        ) from error

    logger.info(
        "%s mis à jour le %s (%d stations)",
        config["network"]["name"],
        f"{updated_at:%d/%m/%Y à %H:%M}",
        station_count,
    )
