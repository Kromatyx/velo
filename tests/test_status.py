import contextlib
import io
import unittest
from unittest.mock import patch

import velo.commands.status as status_module


class StatusCommandTests(unittest.TestCase):
    def setUp(self):
        self.config = {"refresh": {"max_age_days": 7}}
        self.station_information = {
            "data": {
                "stations": [
                    {"station_id": "1"},
                    {"station_id": "2"},
                    {"station_id": "3"},
                ]
            }
        }
        self.system_information = {"data": {"name": "Test Network"}}
        self.station_status = {
            "last_updated": 1798790400,
            "data": {
                "stations": [
                    {
                        "is_renting": True,
                        "num_bikes_available": 2,
                        "num_docks_available": 8,
                    },
                    {
                        "is_renting": True,
                        "num_bikes_available": 0,
                        "num_docks_available": 0,
                    },
                    {
                        "is_renting": False,
                        "num_bikes_available": 10,
                        "num_docks_available": 20,
                    },
                ]
            },
        }

    def _patch_status_data(self):
        return (
            patch.object(status_module, "load_config", return_value=self.config),
            patch.object(
                status_module,
                "load_station_information",
                return_value=self.station_information,
            ),
            patch.object(
                status_module,
                "load_system_information",
                return_value=self.system_information,
            ),
            patch.object(
                status_module,
                "download_station_status",
                return_value=self.station_status,
            ),
        )

    def test_status_prints_network_counts_and_refresh_warning(self):
        output = io.StringIO()
        patches = self._patch_status_data()
        with (
            patches[0],
            patches[1],
            patches[2],
            patches[3],
            patch.object(status_module, "get_static_feeds_age_days", return_value=8),
            contextlib.redirect_stdout(output),
            self.assertLogs(status_module.logger, level="WARNING") as logs,
        ):
            status_module.status()

        rendered = output.getvalue()
        self.assertIn("Test Network", rendered)
        self.assertIn("en service 2", rendered)
        self.assertIn("vides 1", rendered)
        self.assertIn("pleines 1", rendered)
        self.assertIn("places libres 8", rendered)
        self.assertIn("20%", rendered)
        self.assertIn("données du réseau datent de 8 jours", "\n".join(logs.output))

    def test_status_warns_when_static_data_is_missing(self):
        output = io.StringIO()
        patches = self._patch_status_data()
        with (
            patches[0],
            patches[1],
            patches[2],
            patches[3],
            patch.object(status_module, "get_static_feeds_age_days", return_value=None),
            contextlib.redirect_stdout(output),
            self.assertLogs(status_module.logger, level="WARNING") as logs,
        ):
            status_module.status()

        self.assertIn("données du réseau manquantes", "\n".join(logs.output))

    def test_status_converts_feed_error_to_system_exit(self):
        with (
            patch.object(status_module, "load_config", return_value=self.config),
            patch.object(
                status_module,
                "load_station_information",
                side_effect=ValueError("flux invalide"),
            ),
            self.assertRaisesRegex(SystemExit, "flux invalide"),
        ):
            status_module.status()


if __name__ == "__main__":
    unittest.main()