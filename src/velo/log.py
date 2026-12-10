import logging
from pathlib import Path

LOG_FILE_NAME = "velo.log"


def get_log_file(config: dict) -> Path:
    return Path(config["data"]["folder"]) / LOG_FILE_NAME


def setup_logging(config: dict) -> None:
    log_file = get_log_file(config)
    log_file.parent.mkdir(parents=True, exist_ok=True)
    
    logging.basicConfig(
        filename=log_file,
        encoding="utf-8",
        level=str(config["logging"]["level"]).upper(),
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        force=True,
    )
