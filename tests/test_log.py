import copy
import logging

import pytest

from velo.config import DEFAULT_CONFIG
from velo.log import LOG_FILE_NAME, setup_logging


@pytest.fixture(autouse=True)
def reset_velo_logger():
    """Retire les handlers installés par un test pour ne pas gêner les suivants."""
    yield
    root = logging.getLogger("velo")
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


def test_messages_go_to_console_and_file(tmp_path, capsys):
    setup_logging(make_config(tmp_path))
    logger = logging.getLogger("velo.test")

    logger.info("message info")
    logger.warning("message avertissement")
    logger.error("message erreur")

    console = capsys.readouterr().err
    assert "message info" in console
    assert "Avertissement : message avertissement" in console
    assert "Erreur : message erreur" in console

    content = read_log(tmp_path)
    assert "INFO     velo.test : message info" in content
    assert "WARNING" in content and "ERROR" in content


def test_level_from_config_filters_messages(tmp_path, capsys):
    setup_logging(make_config(tmp_path, level="warning"))
    logger = logging.getLogger("velo.test")

    logger.info("invisible")
    logger.warning("visible")

    console = capsys.readouterr().err
    assert "invisible" not in console and "visible" in console
    assert "invisible" not in read_log(tmp_path)


def test_debug_level_shows_details(tmp_path, capsys):
    setup_logging(make_config(tmp_path, level="DEBUG"))
    logging.getLogger("velo.test").debug("détail")

    assert "détail" in capsys.readouterr().err
    assert "DEBUG" in read_log(tmp_path)


def test_file_only_messages_skip_console(tmp_path, capsys):
    setup_logging(make_config(tmp_path))
    logging.getLogger("velo.test").warning("réseau coupé", extra={"file_only": True})

    assert "réseau coupé" not in capsys.readouterr().err
    assert "réseau coupé" in read_log(tmp_path)


def test_setup_twice_does_not_duplicate_handlers(tmp_path):
    setup_logging(make_config(tmp_path))
    setup_logging(make_config(tmp_path))

    assert len(logging.getLogger("velo").handlers) == 2


def test_traceback_only_in_file(tmp_path, capsys):
    setup_logging(make_config(tmp_path))
    try:
        raise RuntimeError("boum")
    except RuntimeError:
        logging.getLogger("velo.test").exception("erreur inattendue")

    assert "Traceback" not in capsys.readouterr().err
    assert "Traceback" in read_log(tmp_path)


def test_unusable_log_folder_keeps_console(tmp_path, capsys):
    blocker = tmp_path / "fichier"
    blocker.write_text("pas un dossier", encoding="utf-8")
    setup_logging(make_config(blocker / "sous-dossier"))

    assert "fichier de log" in capsys.readouterr().err
    assert len(logging.getLogger("velo").handlers) == 1
