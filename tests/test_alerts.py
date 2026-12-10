import contextlib
import datetime as dt
import io
import unittest
from unittest.mock import patch

import velo.commands.alerts as alerts_module


class AlertsCommandTests(unittest.TestCase):
    def setUp(self):
        self.config = {
            "network": {"name": "Test"},
            "alerts": {"low_bikes": 1, "low_docks": 0},
        }
        self.stations = [
            {"station_id": "42", "name": "Central", "lat": 50.6, "lon": 3.0},
            {"station_id": "43", "name": "Gare", "lat": 50.6, "lon": 3.1},
        ]
        self.payload = {
            "last_updated": 1798790400,
            "data": {
                "stations": [
                    {
                        "station_id": "42",
                        "num_bikes_available": 1,
                        "num_docks_available": 0,
                        "is_installed": True,
                        "is_renting": True,
                        "is_returning": True,
                    },
                    {
                        "station_id": "43",
                        "num_bikes_available": 5,
                        "num_docks_available": 5,
                        "is_installed": True,
                        "is_renting": False,
                        "is_returning": True,
                    },
                    {
                        "station_id": "unknown",
                        "num_bikes_available": 0,
                        "num_docks_available": 0,
                        "is_installed": True,
                        "is_renting": True,
                        "is_returning": True,
                    },
                ]
            },
        }

    def test_command_displays_out_of_service_empty_and_full_alerts(self):
        output = io.StringIO()
        with (
            patch.object(alerts_module, "load_config", return_value=self.config),
            patch.object(alerts_module, "load_stations", return_value=self.stations),
            patch.object(
                alerts_module, "download_station_status", return_value=self.payload
            ),
            contextlib.redirect_stdout(output),
        ):
            alerts_module.alerts()

        rendered = output.getvalue()
        self.assertIn("Test - alertes du", rendered)
        self.assertIn("Hors service (1) 43 Gare", rendered)
        self.assertIn("Vide ou presque (1) 42 Central (1)", rendered)
        self.assertIn("Pleine ou presque (1) 42 Central (0 places)", rendered)
        self.assertNotIn("unknown", rendered)

    def test_command_reports_no_alerts(self):
        payload = {
            "last_updated": self.payload["last_updated"],
            "data": {
                "stations": [
                    {
                        "station_id": "42",
                        "num_bikes_available": 5,
                        "num_docks_available": 5,
                        "is_installed": True,
                        "is_renting": True,
                        "is_returning": True,
                    }
                ]
            },
        }
        output = io.StringIO()
        with (
            patch.object(alerts_module, "load_config", return_value=self.config),
            patch.object(alerts_module, "load_stations", return_value=self.stations),
            patch.object(
                alerts_module, "download_station_status", return_value=payload
            ),
            contextlib.redirect_stdout(output),
        ):
            alerts_module.alerts()

        self.assertIn("Aucune alerte.", output.getvalue())

    def test_command_rejects_negative_threshold_before_fetching_status(self):
        with (
            patch.object(alerts_module, "load_config", return_value=self.config),
            patch.object(alerts_module, "download_station_status") as download_status,
            self.assertRaisesRegex(SystemExit, "ne peut pas être négatif"),
        ):
            alerts_module.alerts(low_bikes=-1)

        download_status.assert_not_called()

    def test_alert_calculation_rejects_invalid_station_status(self):
        payload = {
            "last_updated": dt.datetime.now().timestamp(),
            "data": {"stations": [{"station_id": "42", "num_bikes_available": True}]},
        }
        with (
            patch.object(alerts_module, "load_stations", return_value=self.stations),
            self.assertRaisesRegex(ValueError, "ligne station_status invalide"),
        ):
            alerts_module.calculate_alerts(self.config, payload, 1, 0)


if __name__ == "__main__":
    unittest.main()