from indicator_engine.registry import (
    get_indicator,
    list_indicators,
)

# Import indicators to register them.
from indicator_engine.trend import sma, ema


class IndicatorEngine:

    def __init__(self):

        self.results = {}

    def calculate(
        self,
        name,
        market_data,
        **parameters
    ):

        indicator_class = get_indicator(name)

        indicator = indicator_class(
            **parameters
        )

        candles = list(market_data)

        result = indicator.calculate(
            candles
        )

        if len(result) != len(candles):

            raise RuntimeError(
                "Indicator result length does not match candles."
            )

        self.results[name] = result

        return result

    def get_result(self, name):

        if name not in self.results:

            raise ValueError(
                f"No calculated result for: {name}"
            )

        return self.results[name]

    def available_indicators(self):

        return list_indicators()

    def clear(self):

        self.results.clear()
