from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from math import isfinite


@dataclass(frozen=True)
class IndicatorResult:

    name: str

    values: tuple

    timestamps: tuple

    parameters: dict

    def __len__(self):
        return len(self.values)

    def __getitem__(self, index):
        return self.values[index]

    def to_chart_data(self):
        """
        Return only valid values for chart rendering.
        """

        result = []

        for timestamp, value in zip(
            self.timestamps,
            self.values
        ):

            if value is None:
                continue

            result.append({
                "time": int(timestamp.timestamp()),
                "value": value,
            })

        return result


class Indicator(ABC):

    name = None

    def __init__(self, **parameters):

        self.parameters = parameters

    @staticmethod
    def extract_source(candles, source="close"):

        supported_sources = {
            "open",
            "high",
            "low",
            "close",
            "hl2",
            "hlc3",
            "ohlc4",
        }

        if source not in supported_sources:

            raise ValueError(
                f"Unsupported price source: {source}"
            )

        values = []

        for candle in candles:

            if isinstance(candle, dict):

                get = candle.get

            else:

                get = lambda key: getattr(
                    candle,
                    key
                )

            if source == "hl2":

                value = (
                    get("high") + get("low")
                ) / 2

            elif source == "hlc3":

                value = (
                    get("high")
                    + get("low")
                    + get("close")
                ) / 3

            elif source == "ohlc4":

                value = (
                    get("open")
                    + get("high")
                    + get("low")
                    + get("close")
                ) / 4

            else:

                value = get(source)

            if not isfinite(value):

                raise ValueError(
                    "Price source contains invalid values."
                )

            values.append(float(value))

        return values

    @abstractmethod
    def calculate(self, candles):
        pass