import datetime as dt
import io
import unittest

from rich.console import Console

from velo.commands.dashboard import _calculate_statistics, render_dashboard
from velo.models import Alerts, Station, StationStatus


class DashboardTests(unittest.TestCase):
    def test_statistics_use_operational_stations_and_network_capacity(self):
        statistics = _calculate_statistics(
            [{"station_id": "1", "capacity": 10}],
            {
                "last_updated": 1796389200,
                "data": {
                    "stations": [
                        {
                            "station_id": "1",
                            "is_installed": True,
                            "is_renting": True,
                            "is_returning": True,
                            "num_bikes_available": 3,
                            "num_docks_available": 6,
                        },
                        {
                            "station_id": "2",
                            "is_installed": True,
                            "is_renting": False,
                            "is_returning": True,
                            "num_bikes_available": 8,
                            "num_docks_available": 0,
                        },
                    ]
                },
            },
        )

        self.assertEqual(statistics["in_service"], 1)
        self.assertEqual(statistics["out_of_service"], 0)
        self.assertEqual(statistics["bikes"], 3)
        self.assertEqual(statistics["docks"], 6)
        self.assertEqual(statistics["fill_rate"], 0.3)

    def test_render_shows_sections_favorite_changes_and_alert_details(self):
        summary = {
            "timestamp": dt.datetime(2026, 12, 4, 13, 0),
            "stations_total": 100,
            "in_service": 98,
            "out_of_service": 2,
            "empty": 3,
            "full": 4,
            "bikes": 1200,
            "docks": 800,
            "fill_rate": 0.6,
        }
        favorite = {
            "id": "42",
            "name": "Vauban",
            "bikes": 3,
            "docks": 17,
            "bike_delta": 1,
            "dock_delta": -2,
        }
        station = Station("43", "Gare Lille Flandres", 0.0, 0.0)
        status = StationStatus(
            "43", 0, 20, True, True, True, dt.datetime(2026, 12, 4, 13, 0)
        )
        alerts = Alerts(
            timestamp=summary["timestamp"],
            empty=[(station, status)],
        )
        output = io.StringIO()
        console = Console(file=output, force_terminal=False, width=120)

        console.print(render_dashboard(
            {"network": {"name": "V'Lille"}},
            summary,
            [favorite],
            alerts,
            countdown=60,
        ))

        rendered = output.getvalue()
        self.assertIn("Réseau", rendered)
        self.assertIn("Favoris", rendered)
        self.assertIn("Alertes", rendered)
        self.assertIn("prochaine actualisation dans 01:00", rendered)
        self.assertIn("3 (+1)", rendered)
        self.assertIn("17 (-2)", rendered)
        self.assertIn("Gare Lille Flandres", rendered)
        self.assertIn("0 vélo(s)", rendered)

    def test_render_outputs_alerts_beyond_terminal_height(self):
        summary = {
            "timestamp": dt.datetime(2026, 12, 4, 13, 0),
            "stations_total": 100,
            "in_service": 80,
            "out_of_service": 20,
            "empty": 0,
            "full": 0,
            "bikes": 1000,
            "docks": 1000,
            "fill_rate": 0.5,
        }
        alerts = Alerts(
            timestamp=summary["timestamp"],
            out_of_service=[
                Station(str(index), f"Station {index}", 0.0, 0.0)
                for index in range(20)
            ],
        )
        output = io.StringIO()
        console = Console(file=output, force_terminal=False, width=80, height=10)

        console.print(
            render_dashboard(
                {"network": {"name": "V'Lille"}},
                summary,
                [],
                alerts,
                countdown=60,
            )
        )

        self.assertIn("Station 19", output.getvalue())


if __name__ == "__main__":
    unittest.main()
