
import unittest

from datetime import timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from data_engine import (
    load_csv,
    DataValidationError,
)


PROJECT_ROOT = Path(__file__).resolve().parent.parent
SAMPLE_CSV = PROJECT_ROOT / "market_data" / "sample.csv"


class MarketDataTests(unittest.TestCase):

    def test_load_sample_csv(self):
        data = load_csv(
            SAMPLE_CSV,
            source_timezone="UTC",
            timeframe="H1",
        )

        self.assertGreater(len(data), 0)
        self.assertEqual(data.candles[0].time.tzinfo, timezone.utc)

    def test_candles_are_sorted(self):
        data = load_csv(
            SAMPLE_CSV,
            source_timezone="UTC",
        )

        timestamps = [c.time for c in data]

        self.assertEqual(timestamps, sorted(timestamps))

    def test_ohlc_validity(self):
        data = load_csv(
            SAMPLE_CSV,
            source_timezone="UTC",
        )

        for candle in data:
            self.assertGreaterEqual(candle.high, candle.low)
            self.assertGreaterEqual(
                candle.high,
                max(candle.open, candle.close),
            )
            self.assertLessEqual(
                candle.low,
                min(candle.open, candle.close),
            )

    def test_resample_h1_to_h4(self):
        data = load_csv(
            SAMPLE_CSV,
            source_timezone="UTC",
            timeframe="H1",
        )

        result = data.resample("H4")

        self.assertGreater(len(result), 0)

        for candle in result:
            self.assertGreaterEqual(candle.high, candle.low)

    def test_missing_intervals(self):
        data = load_csv(
            SAMPLE_CSV,
            source_timezone="UTC",
            timeframe="H1",
        )

        gaps = data.validate_gaps()

        self.assertIsInstance(gaps, list)

    def test_duplicate_timestamps_are_rejected(self):
        csv_content = (
            "time,open,high,low,close,volume\n"
            "2026-01-01T00:00:00,1,2,0.5,1.5,100\n"
            "2026-01-01T00:00:00,1,2,0.5,1.5,200\n"
        )

        with TemporaryDirectory() as directory:
            path = Path(directory) / "duplicate.csv"
            path.write_text(csv_content, encoding="utf-8")

            with self.assertRaises(DataValidationError):
                load_csv(path)

    def test_invalid_ohlc_is_rejected(self):
        csv_content = (
            "time,open,high,low,close,volume\n"
            "2026-01-01T00:00:00,1,0.5,0.8,1.2,100\n"
        )

        with TemporaryDirectory() as directory:
            path = Path(directory) / "invalid.csv"
            path.write_text(csv_content, encoding="utf-8")

            with self.assertRaises(DataValidationError):
                load_csv(path)


if __name__ == "__main__":
    unittest.main()
