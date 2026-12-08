
from ..base import Indicator, IndicatorResult
from ..registry import register_indicator


@register_indicator
class EMA(Indicator):

    name = "ema"

    def calculate(self, candles):

        # Get parameters from Indicator initialization
        length = self.parameters.get("length", 14)
        source = self.parameters.get("source", "close")

        # Validate length
        if (
            not isinstance(length, int)
            or isinstance(length, bool)
            or length <= 0
        ):
            raise ValueError(
                "EMA length must be a positive integer"
            )

        # Extract source prices
        prices = self.extract_source(
            candles,
            source
        )

        # Calculate alpha
        alpha = 2 / (length + 1)

        values = []
        previous_ema = None

        for price in prices:

            if previous_ema is None:

                current_ema = price

            else:

                current_ema = (
                    alpha * price
                    + (1 - alpha) * previous_ema
                )

            values.append(current_ema)

            previous_ema = current_ema

        return IndicatorResult(
            name="ema",
            values=tuple(values),
            timestamps=tuple(
                candle.time for candle in candles
            ),
            parameters={
                "length": length,
                "source": source
            }
        )
