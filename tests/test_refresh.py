import contextlib
import datetime as dt
import io
import unittest
from unittest.mock import patch

import velo.commands.refresh as refresh_module


class RefreshCommandTests(unittest.TestCase):
    def setUp(self):
        self.config = {"network": {"name": "Test"}}

    def test_refresh_prints_update_time_and_station_count(self):
        output = io.StringIO()
        with (
            patch.object(refresh_module, "load_config", return_value=self.config),
            patch.object(
                refresh_module,
                "download_static_feeds",
                return_value=(12, dt.datetime(2026, 12, 10, 8, 0)),
            ),
            contextlib.redirect_stdout(output),
        ):
            refresh_module.refresh()

        self.assertIn("Test mis à jour le", output.getvalue())
        self.assertIn("(12 stations)", output.getvalue())

    def test_refresh_reports_download_failure(self):
        with (
            patch.object(refresh_module, "load_config", return_value=self.config),
            patch.object(
                refresh_module,
                "download_static_feeds",
                side_effect=OSError("hors ligne"),
            ),
        ):
            with self.assertRaisesRegex(SystemExit, "Test.*hors ligne"):
                refresh_module.refresh()


if __name__ == "__main__":
    unittest.main()