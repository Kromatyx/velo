import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import velo.commands.favorites as favorites_module


class FavoritesTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.root = Path(self.temp_dir.name)
        self.favorites_file = self.root / "favorites.json"
        self.station_file = self.root / "V'Lille" / "station_information.json"
        self.station_file.parent.mkdir()
        self.station_file.write_text(
            json.dumps(
                {
                    "data": {
                        "stations": [
                            {
                                "station_id": str(station_id),
                                "name": f"Station {station_id}",
                            }
                            for station_id in range(10, 21)
                        ]
                    }
                }
            ),
            encoding="utf-8",
        )
        self.config = {
            "data": {"folder": str(self.root)},
            "network": {"name": "V'Lille"},
        }
        self.favorite_file_patch = patch.object(
            favorites_module, "FAVORITES_FILE", self.favorites_file
        )
        self.favorite_file_patch.start()
        self.addCleanup(self.favorite_file_patch.stop)

    def test_add_valid_station_and_reject_duplicate(self):
        with patch.object(favorites_module, "load_config", return_value=self.config):
            favorites_module.add_favorite("10")
            with self.assertRaisesRegex(favorites_module.FavoritesError, "déjà"):
                favorites_module.add_favorite("10")

        self.assertEqual(json.loads(self.favorites_file.read_text(encoding="utf-8")), ["10"])

    def test_add_rejects_unknown_station_and_full_list(self):
        with patch.object(favorites_module, "load_config", return_value=self.config):
            with self.assertRaisesRegex(favorites_module.FavoritesError, "n'existe pas"):
                favorites_module.add_favorite("999")

            favorites_module._save_favorites([str(station_id) for station_id in range(10, 20)])
            with self.assertRaisesRegex(favorites_module.FavoritesError, "Retirez-en un"):
                favorites_module.add_favorite("20")

    def test_remove_requires_existing_favorite(self):
        with self.assertRaisesRegex(favorites_module.FavoritesError, "n'est pas"):
            favorites_module.remove_favorite("10")

        favorites_module._save_favorites(["10"])
        favorites_module.remove_favorite("10")
        self.assertEqual(json.loads(self.favorites_file.read_text(encoding="utf-8")), [])

    def test_show_favorites_prints_station_and_live_counts(self):
        favorites_module._save_favorites(["10"])
        status_data = {
            "data": {
                "stations": [
                    {
                        "station_id": "10",
                        "num_bikes_available": 3,
                        "num_docks_available": 17,
                    }
                ]
            }
        }
        output = io.StringIO()
        with (
            patch.object(favorites_module, "load_config", return_value=self.config),
            patch.object(favorites_module, "download_station_status", return_value=status_data),
            contextlib.redirect_stdout(output),
        ):
            favorites_module.show_favorites()

        self.assertEqual(
            output.getvalue().splitlines()[0].split(),
            ["ID", "Station", "Vélos", "Places"],
        )
        self.assertIn("10  Station 10  3      17", output.getvalue())

    def test_empty_list_explains_how_to_add_a_favorite(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            favorites_module.show_favorites()

        self.assertIn("velo favorites add <id>", output.getvalue())


if __name__ == "__main__":
    unittest.main()
