import copy
import logging

import pytest

from velo.config import DEFAULT_CONFIG
from velo.log import LOG_FILE_NAME, setup_logging


@pytest.fixture(autouse=True)
def reset_root_logger():
    """Retire les handlers installés par un test pour ne pas gêner les suivants."""
    yield
    root = logging.getLogger()
    for handler in list(root.handlers):
        root.removeHandler(handler)
        handler.close()


def make_config(folder, level="INFO"):
    config = copy.deepcopy(DEFAULT_CONFIG)
    config["data"]["folder"] = str(folder)
    config["logging"]["level"] = level
    return config


def read_log(folder):
    return (folder / LOG_FILE_NAME).read_text(encoding="utf-8")


def test_messages_go_to_file_only(tmp_path, capsys):
    setup_logging(make_config(tmp_path))
    logging.getLogger("velo.test").info("message info")
    logging.getLogger("velo.test").error("message erreur")

    captured = capsys.readouterr()
    assert captured.out == "" and captured.err == ""
    content = read_log(tmp_path)
    assert "[INFO] message info" in content
    assert "[ERROR] message erreur" in content


def test_level_from_config_filters_messages(tmp_path):
    setup_logging(make_config(tmp_path, level="warning"))
    logger = logging.getLogger("velo.test")

    logger.info("invisible")
    logger.warning("visible")

    content = read_log(tmp_path)
    assert "invisible" not in content
    assert "visible" in content


def test_debug_level_shows_details(tmp_path):
    setup_logging(make_config(tmp_path, level="DEBUG"))
    logging.getLogger("velo.test").debug("détail")

    assert "[DEBUG] détail" in read_log(tmp_path)


def test_setup_twice_does_not_duplicate_handlers(tmp_path):
    setup_logging(make_config(tmp_path))
    setup_logging(make_config(tmp_path))
    logging.getLogger("velo.test").info("une seule fois")

    assert len(logging.getLogger().handlers) == 1
    assert read_log(tmp_path).count("une seule fois") == 1
