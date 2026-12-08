
from indicator_engine.base import (
    Indicator,
    IndicatorResult,
)

from indicator_engine.registry import (
    register_indicator,
)


@register_indicator
class SMA(Indicator):

    name = "sma"

    def __init__(
        self,
        length=14,
        source="close"
    ):

        if (
            not isinstance(length, int)
            or isinstance(length, bool)
            or length < 1
        ):

            raise ValueError(
                "SMA length must be a positive integer."
            )

        super().__init__(
            length=length,
            source=source
        )

        self.length = length
        self.source = source

    def calculate(self, candles):

        prices = self.extract_source(
            candles,
            self.source
        )

        timestamps = tuple(
            candle["time"]
            if isinstance(candle, dict)
            else candle.time
            for candle in candles
        )

        values = []

        rolling_sum = 0.0

        for index, price in enumerate(prices):

            rolling_sum += price

            if index >= self.length:

                rolling_sum -= prices[
                    index - self.length
                ]

            if index < self.length - 1:

                values.append(None)

            else:

                values.append(
                    rolling_sum / self.length
                )

        return IndicatorResult(

            name=self.name,

            values=tuple(values),

            timestamps=timestamps,

            parameters={
                "length": self.length,
                "source": self.source,
            }

        )
