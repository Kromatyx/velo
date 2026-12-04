import contextlib
import csv
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import velo.commands.collect as collect_module
import velo.commands.history as history_module
import velo.commands.query as query_module
from velo.history import CSV_COLUMNS, get_history_dir


class HistoryCommandsTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.config = {
            "network": {"name": "Test"},
            "data": {"folder": self.temp_dir.name},
            "collect": {"interval_seconds": 60},
        }

    def _write_snapshot(self, timestamp, rows):
        history_dir = get_history_dir(self.config)
        history_dir.mkdir(parents=True, exist_ok=True)
        path = history_dir / f"{timestamp[:10]}.csv"
        write_header = not path.exists()
        with path.open("a", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=CSV_COLUMNS)
            if write_header:
                writer.writeheader()
            for station_id, bikes, docks in rows:
                writer.writerow(
                    {
                        "timestamp": timestamp,
                        "station_id": station_id,
                        "bikes": bikes,
                        "docks": docks,
                        "is_installed": "true",
                        "is_renting": "true",
                        "is_returning": "true",
                        "last_reported": timestamp,
                    }
                )

    def test_collect_once_writes_snapshot_with_required_csv_fields(self):
        payload = {
            "last_updated": 1798790400,
            "data": {
                "stations": [
                    {
                        "station_id": "42",
                        "num_bikes_available": 3,
                        "num_docks_available": 17,
                        "is_installed": True,
                        "is_renting": True,
                        "is_returning": True,
                        "last_reported": 1798790390,
                    }
                ]
            },
        }
        with (
            patch.object(collect_module, "load_config", return_value=self.config),
            patch.object(
                collect_module, "download_station_status", return_value=payload
            ),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            collect_module.collect(once=True)

        files = list(get_history_dir(self.config).glob("*.csv"))
        self.assertEqual(len(files), 1)
        with files[0].open(encoding="utf-8", newline="") as file:
            rows = list(csv.DictReader(file))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["station_id"], "42")
        self.assertEqual(rows[0]["bikes"], "3")
        self.assertEqual(set(rows[0]), set(CSV_COLUMNS))

    def test_history_splits_gaps_and_query_computes_station_empty_rate(self):
        self._write_snapshot("2026-11-18T07:00:00+00:00", [("42", 0, 5)])
        self._write_snapshot("2026-11-18T07:01:00+00:00", [("42", 2, 0)])
        self._write_snapshot("2026-11-18T07:20:00+00:00", [("42", 0, 5)])
        snapshots, periods = history_module.get_history(self.config)
        self.assertEqual(len(snapshots), 3)
        self.assertEqual([period.count for period in periods], [2, 1])

        with (
            patch.object(query_module, "load_config", return_value=self.config),
            patch.object(query_module, "_station_names", return_value={"42": "Central"}),
        ):
            results, count, used_periods, has_gaps = query_module.run_query(
                ["empty_rate"], by="station", period_numbers=[1]
            )
        self.assertEqual(results[0]["label"], "Central")
        self.assertEqual(results[0]["values"]["empty_rate"], 0.5)
        self.assertEqual(count, 2)
        self.assertEqual(used_periods, [1])
        self.assertFalse(has_gaps)

    def test_query_reports_missing_period_and_history_date_filter(self):
        self._write_snapshot("2026-11-18T07:00:00+00:00", [("42", 1, 5)])
        self._write_snapshot("2026-11-20T07:00:00+00:00", [("42", 1, 5)])
        with patch.object(query_module, "load_config", return_value=self.config):
            with self.assertRaisesRegex(ValueError, "périodes disponibles"):
                query_module.run_query(["avg_bikes"], period_numbers=[9])

        snapshots, periods = history_module.get_history(
            self.config, from_date=history_module.date(2026, 11, 20)
        )
        self.assertEqual(len(snapshots), 1)
        self.assertEqual(len(periods), 1)


if __name__ == "__main__":
    unittest.main()
