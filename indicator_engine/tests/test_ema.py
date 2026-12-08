
import unittest
from datetime import datetime, timedelta

from data_engine import Candle
from indicator_engine import IndicatorEngine


class TestEMA(unittest.TestCase):

    def setUp(self):
        self.candles = []

        prices = [10, 20, 30, 40, 50]

        for i, price in enumerate(prices):
            self.candles.append(
                Candle(
                    time=datetime(2026, 1, 1) + timedelta(minutes=i),
                    open=price,
                    high=price + 2,
                    low=price - 2,
                    close=price,
                    volume=100
                )
            )

        self.engine = IndicatorEngine()

    def test_ema_calculation(self):

        result = self.engine.calculate(
            "ema",
            self.candles,
            length=3
        )

        expected = [
            10,
            15,
            22.5,
            31.25,
            40.625
        ]

        for actual, expected_value in zip(
            result.values,
            expected
        ):
            self.assertAlmostEqual(
                actual,
                expected_value
            )

    def test_result_length(self):

        result = self.engine.calculate(
            "ema",
            self.candles,
            length=3
        )

        self.assertEqual(
            len(result),
            len(self.candles)
        )

    def test_custom_source(self):

        result = self.engine.calculate(
            "ema",
            self.candles,
            length=3,
            source="hl2"
        )

        self.assertEqual(
            len(result),
            len(self.candles)
        )

    def test_invalid_length(self):

        with self.assertRaises(ValueError):
            self.engine.calculate(
                "ema",
                self.candles,
                length=0
            )

    def test_invalid_source(self):

        with self.assertRaises(ValueError):
            self.engine.calculate(
                "ema",
                self.candles,
                length=3,
                source="invalid"
            )

    def test_chart_data(self):

        result = self.engine.calculate(
            "ema",
            self.candles,
            length=3
        )

        chart_data = result.to_chart_data()

        self.assertEqual(
            len(chart_data),
            len(self.candles)
        )

        self.assertIn("time", chart_data[0])
        self.assertIn("value", chart_data[0])


if __name__ == "__main__":
    unittest.main()
