import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import velo.commands.init as init_module


class InitCommandTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.root = Path(self.temp_dir.name)
        self.config = {
            "network": {"name": "Test"},
            "data": {"folder": str(self.root)},
        }

    def test_init_creates_configuration_and_downloads_static_feeds(self):
        config_file = self.root / "config.yaml"
        network_dir = self.root / "Test"
        with (
            patch.object(init_module, "CONFIG_FILE", config_file),
            patch.object(init_module, "save_config") as save_config,
            patch.object(init_module, "get_network_dir", return_value=network_dir),
            patch.object(init_module, "download_static_feeds", return_value=(2, None)),
            self.assertLogs(init_module.logger, level="INFO") as logs,
        ):
            init_module.init()

        save_config.assert_called_once_with(init_module.DEFAULT_CONFIG)
        self.assertTrue(network_dir.is_dir())
        self.assertIn("Configuration créée", "\n".join(logs.output))
        self.assertIn("Connexion à V'Lille : OK (2 stations)", "\n".join(logs.output))

    def test_init_reuses_existing_configuration_without_overwriting_it(self):
        config_file = self.root / "config.yaml"
        config_file.touch()
        network_dir = self.root / "Test"
        with (
            patch.object(init_module, "CONFIG_FILE", config_file),
            patch.object(init_module, "load_config", return_value=self.config),
            patch.object(init_module, "save_config") as save_config,
            patch.object(init_module, "get_network_dir", return_value=network_dir),
            patch.object(init_module, "download_static_feeds", return_value=(3, None)),
            self.assertLogs(init_module.logger, level="INFO") as logs,
        ):
            init_module.init()

        save_config.assert_not_called()
        self.assertTrue(network_dir.is_dir())
        self.assertIn("Configuration déjà existante", "\n".join(logs.output))
        self.assertIn("Connexion à Test : OK (3 stations)", "\n".join(logs.output))

    def test_init_reports_static_feed_failure(self):
        with (
            patch.object(init_module, "CONFIG_FILE", self.root / "config.yaml"),
            patch.object(init_module, "save_config"),
            patch.object(init_module, "get_network_dir", return_value=self.root / "Test"),
            patch.object(
                init_module,
                "download_static_feeds",
                side_effect=OSError("hors ligne"),
            ),
            self.assertLogs(init_module.logger, level="INFO") as logs,
        ):
            init_module.init()

        self.assertIn("Configuration créée", "\n".join(logs.output))
        self.assertIn("connexion à V'Lille impossible (hors ligne)", "\n".join(logs.output))


if __name__ == "__main__":
    unittest.main()