import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import ClassVar

LOG_FILE_NAME = "velo.log"
LOG_FILE_MAX_BYTES = 1_000_000
LOG_FILE_BACKUPS = 3
FILE_FORMAT = "%(asctime)s %(levelname)-8s %(name)s : %(message)s"

logger = logging.getLogger(__name__)


class ConsoleFormatter(logging.Formatter):

    PREFIXES: ClassVar[dict[int, str]] = {
        logging.WARNING: "Avertissement : ",
        logging.ERROR: "Erreur : ",
        logging.CRITICAL: "Erreur : ",
    }

    def format(self, record: logging.LogRecord) -> str:
        return self.PREFIXES.get(record.levelno, "") + record.getMessage()


def not_file_only(record: logging.LogRecord) -> bool:
    return not getattr(record, "file_only", False)


def get_log_file(config: dict) -> Path:
    return Path(config["data"]["folder"]) / LOG_FILE_NAME


def setup_logging(config: dict) -> None:
    root = logging.getLogger("velo")
    root.setLevel(str(config["logging"]["level"]).upper())
    for handler in list(root.handlers):
        root.removeHandler(handler)
        handler.close()

    console = logging.StreamHandler()
    console.setFormatter(ConsoleFormatter())
    console.addFilter(not_file_only)
    root.addHandler(console)

    log_file = get_log_file(config)
    try:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=LOG_FILE_MAX_BYTES,
            backupCount=LOG_FILE_BACKUPS,
            encoding="utf-8",
        )
    except OSError as error:
        logger.warning("fichier de log %s inutilisable (%s)", log_file, error)
        return
    file_handler.setFormatter(logging.Formatter(FILE_FORMAT))
    root.addHandler(file_handler)
