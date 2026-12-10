import contextlib
import io
import unittest
from unittest.mock import patch

import velo.commands.station as station_module
from velo.gbfs import GbfsError


class StationCommandTests(unittest.TestCase):
    def setUp(self):
        self.stations = [
            {"station_id": "2", "name": "Vauban"},
            {"station_id": "1", "name": "Gare Lille Flandres"},
        ]

    def test_list_prints_stations_sorted_by_name(self):
        output = io.StringIO()
        with (
            patch.object(station_module, "load_stations", return_value=self.stations),
            contextlib.redirect_stdout(output),
        ):
            station_module.station("list")

        rendered = output.getvalue()
        self.assertLess(rendered.index("Gare Lille Flandres"), rendered.index("Vauban"))
        self.assertIn("ID     Station", rendered)

    def test_search_is_case_insensitive_and_reports_no_match(self):
        output = io.StringIO()
        with (
            patch.object(station_module, "load_stations", return_value=self.stations),
            contextlib.redirect_stdout(output),
        ):
            station_module.station("search", "VAUBAN")

        self.assertIn("Vauban", output.getvalue())
        self.assertNotIn("Gare Lille Flandres", output.getvalue())

        output = io.StringIO()
        with (
            patch.object(station_module, "load_stations", return_value=self.stations),
            contextlib.redirect_stdout(output),
        ):
            station_module.station("search", "inconnue")

        self.assertIn("Aucune station ne correspond", output.getvalue())

    def test_search_rejects_invalid_regular_expression(self):
        with (
            patch.object(station_module, "load_stations", return_value=self.stations),
            self.assertRaisesRegex(SystemExit, "expression régulière invalide"),
        ):
            station_module.station("search", "[")

    def test_missing_station_data_is_reported(self):
        with (
            patch.object(
                station_module, "load_stations", side_effect=GbfsError("fichier absent")
            ),
            self.assertRaisesRegex(SystemExit, "fichier absent"),
        ):
            station_module.station("list")


if __name__ == "__main__":
    unittest.main()