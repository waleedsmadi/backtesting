
import unittest

from datetime import datetime, timezone

from data_engine import Candle, MarketData

from indicator_engine import IndicatorEngine


class SMATest(unittest.TestCase):

    def setUp(self):

        self.candles = []

        prices = [
            10,
            20,
            30,
            40,
            50,
            60,
            70,
        ]

        for index, price in enumerate(prices):

            self.candles.append(

                Candle(

                    time=datetime.fromtimestamp(
                        1767225600 + index * 3600,
                        tz=timezone.utc
                    ),

                    open=price,
                    high=price + 2,
                    low=price - 2,
                    close=price,

                    volume=100,

                )

            )

        self.market_data = MarketData(
            candles=self.candles
        )

        self.engine = IndicatorEngine()

    def test_sma_calculation(self):

        result = self.engine.calculate(
            "sma",
            self.market_data,
            length=3
        )

        expected = [
            None,
            None,
            20,
            30,
            40,
            50,
            60,
        ]

        self.assertEqual(
            list(result.values),
            expected
        )

    def test_result_length(self):

        result = self.engine.calculate(
            "sma",
            self.market_data,
            length=3
        )

        self.assertEqual(
            len(result),
            len(self.candles)
        )

    def test_custom_source(self):

        result = self.engine.calculate(
            "sma",
            self.market_data,
            length=2,
            source="hl2"
        )

        self.assertEqual(
            result[1],
            15
        )

    def test_invalid_length(self):

        with self.assertRaises(ValueError):

            self.engine.calculate(
                "sma",
                self.market_data,
                length=0
            )

    def test_invalid_source(self):

        with self.assertRaises(ValueError):

            self.engine.calculate(
                "sma",
                self.market_data,
                length=3,
                source="invalid"
            )

    def test_chart_data(self):

        result = self.engine.calculate(
            "sma",
            self.market_data,
            length=3
        )

        chart_data = result.to_chart_data()

        self.assertEqual(
            len(chart_data),
            5
        )

        self.assertEqual(
            chart_data[0]["value"],
            20
        )


if __name__ == "__main__":

    unittest.main()
