import copy

import pytest

import velo.config as config_module
from velo.config import DEFAULT_CONFIG, ConfigError, load_config, validate_config


@pytest.fixture
def config_file(tmp_path, monkeypatch):
    path = tmp_path / "config.yaml"
    monkeypatch.setattr(config_module, "CONFIG_FILE", path)
    return path


def test_missing_settings_take_default_values(config_file):
    config_file.write_text("alerts:\n  low_bikes: 5\n", encoding="utf-8")

    config = load_config()

    assert config["alerts"]["low_bikes"] == 5
    assert config["alerts"]["low_docks"] == DEFAULT_CONFIG["alerts"]["low_docks"]
    assert config["logging"]["level"] == "INFO"


def test_invalid_yaml_is_a_clear_error(config_file):
    config_file.write_text("alerts: [oups\n", encoding="utf-8")

    with pytest.raises(ConfigError, match="YAML"):
        load_config()


def test_default_config_is_valid():
    assert validate_config(copy.deepcopy(DEFAULT_CONFIG))


@pytest.mark.parametrize(
    ("section", "key", "value", "message"),
    [
        ("collect", "interval_seconds", 30, "collect.interval_seconds"),
        ("dashboard", "refresh_seconds", "60", "dashboard.refresh_seconds"),
        ("alerts", "low_bikes", -1, "alerts.low_bikes"),
        ("network", "gbfs_url", "http://exemple.fr", "network.gbfs_url"),
        ("logging", "level", "BAVARD", "logging.level"),
    ],
)
def test_invalid_setting_is_named(section, key, value, message):
    config = copy.deepcopy(DEFAULT_CONFIG)
    config[section][key] = value

    with pytest.raises(ConfigError, match=message):
        validate_config(config)
