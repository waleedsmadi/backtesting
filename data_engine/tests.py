
import unittest

from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from data_engine import (
    load_csv,
    DataValidationError,
)


class MarketDataTests(unittest.TestCase):

    def create_csv(self, directory, content):

        path = Path(directory) / "test.csv"

        path.write_text(
            content,
            encoding="utf-8"
        )

        return path

    def test_load_csv(self):

        content = (
            "time,open,high,low,close,volume\n"
            "1735772400000,1.1,1.2,1.0,1.15,100\n"
        )

        with TemporaryDirectory() as directory:

            path = self.create_csv(directory, content)

            data = load_csv(path, timeframe="H1")

            self.assertEqual(len(data), 1)

            self.assertEqual(
                data[0].time.tzinfo,
                timezone.utc
            )

    def test_millisecond_timestamp(self):

        content = (
            "time,open,high,low,close\n"
            "1735772400000,1,2,0.5,1.5\n"
        )

        with TemporaryDirectory() as directory:

            path = self.create_csv(directory, content)

            data = load_csv(path)

            self.assertEqual(
                data[0].time.year,
                2025
            )

    def test_sorting(self):

        content = (
            "time,open,high,low,close\n"
            "2026-01-01T02:00:00Z,1,2,0.5,1.5\n"
            "2026-01-01T01:00:00Z,1,2,0.5,1.5\n"
        )

        with TemporaryDirectory() as directory:

            path = self.create_csv(directory, content)

            data = load_csv(path)

            timestamps = [c.time for c in data]

            self.assertEqual(
                timestamps,
                sorted(timestamps)
            )

    def test_timezone_conversion(self):

        content = (
            "time,open,high,low,close\n"
            "2026-01-01T03:00:00,1,2,0.5,1.5\n"
        )

        with TemporaryDirectory() as directory:

            path = self.create_csv(directory, content)

            data = load_csv(
                path,
                source_timezone="Asia/Amman"
            )

            self.assertEqual(
                data[0].time.hour,
                0
            )

    def test_duplicate_rejection(self):

        content = (
            "time,open,high,low,close\n"
            "2026-01-01T00:00:00Z,1,2,0.5,1.5\n"
            "2026-01-01T00:00:00Z,1,2,0.5,1.5\n"
        )

        with TemporaryDirectory() as directory:

            path = self.create_csv(directory, content)

            with self.assertRaises(DataValidationError):

                load_csv(path)

    def test_duplicate_last_policy(self):

        content = (
            "time,open,high,low,close\n"
            "2026-01-01T00:00:00Z,1,2,0.5,1.5\n"
            "2026-01-01T00:00:00Z,1.2,2,0.5,1.8\n"
        )

        with TemporaryDirectory() as directory:

            path = self.create_csv(directory, content)

            data = load_csv(
                path,
                duplicate_policy="last"
            )

            self.assertEqual(len(data), 1)

            self.assertEqual(
                data[0].open,
                1.2
            )

    def test_invalid_ohlc(self):

        content = (
            "time,open,high,low,close\n"
            "2026-01-01T00:00:00Z,1,0.5,0.8,1.2\n"
        )

        with TemporaryDirectory() as directory:

            path = self.create_csv(directory, content)

            with self.assertRaises(DataValidationError):

                load_csv(path)

    def test_skip_invalid_rows(self):

        content = (
            "time,open,high,low,close\n"
            "2026-01-01T00:00:00Z,1,2,0.5,1.5\n"
            "invalid,abc,2,0.5,1.5\n"
        )

        with TemporaryDirectory() as directory:

            path = self.create_csv(directory, content)

            data = load_csv(
                path,
                invalid_row_policy="skip"
            )

            self.assertEqual(len(data), 1)

            self.assertEqual(len(data.issues), 1)

    def test_resample_h1_to_h4(self):

        content = (
            "time,open,high,low,close,volume\n"
            "2026-01-01T00:00:00Z,1,2,0.5,1.5,10\n"
            "2026-01-01T01:00:00Z,1.5,3,1,2,20\n"
            "2026-01-01T04:00:00Z,2,4,1.5,3,30\n"
        )

        with TemporaryDirectory() as directory:

            path = self.create_csv(directory, content)

            data = load_csv(
                path,
                timeframe="H1"
            )

            result = data.resample("H4")

            self.assertEqual(len(result), 2)

            first = result[0]

            self.assertEqual(first.open, 1)

            self.assertEqual(first.high, 3)

            self.assertEqual(first.low, 0.5)

            self.assertEqual(first.close, 2)

            self.assertEqual(first.volume, 30)

    def test_gap_detection(self):

        content = (
            "time,open,high,low,close\n"
            "2026-01-01T00:00:00Z,1,2,0.5,1.5\n"
            "2026-01-01T03:00:00Z,1,2,0.5,1.5\n"
        )

        with TemporaryDirectory() as directory:

            path = self.create_csv(directory, content)

            data = load_csv(
                path,
                timeframe="H1"
            )

            gaps = data.validate_gaps()

            self.assertEqual(
                gaps[0]["missing_intervals"],
                2
            )


if __name__ == "__main__":

    unittest.main()
