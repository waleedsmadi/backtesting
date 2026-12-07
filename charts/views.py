import csv
import math

from datetime import datetime, timezone
from pathlib import Path

from django.conf import settings
from django.shortcuts import render


def chart_view(request):
    file_path = (
        Path(settings.BASE_DIR)
        / "market_data"
        / "sample.csv"
    )

    candles = []
    error = None

    try:
        with open(file_path, newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)

            required_columns = {
                "time", "open", "high",
                "low", "close", "volume"
            }

            if not required_columns.issubset(reader.fieldnames or []):
                raise ValueError("CSV columns are incomplete.")

            previous_time = None

            for row in reader:
                dt = datetime.fromisoformat(
                    row["time"].replace("Z", "+00:00")
                )

                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)

                timestamp = int(dt.timestamp())

                candle = {
                    "time": timestamp,
                    "open": float(row["open"]),
                    "high": float(row["high"]),
                    "low": float(row["low"]),
                    "close": float(row["close"]),
                    "volume": float(row["volume"]),
                }

                prices = [
                    candle["open"],
                    candle["high"],
                    candle["low"],
                    candle["close"],
                    candle["volume"],
                ]

                if not all(math.isfinite(x) for x in prices):
                    raise ValueError("Invalid numeric value.")

                if candle["volume"] < 0:
                    raise ValueError("Negative volume.")

                if candle["high"] < max(
                    candle["open"], candle["close"], candle["low"]
                ):
                    raise ValueError("Invalid candle high.")

                if candle["low"] > min(
                    candle["open"], candle["close"], candle["high"]
                ):
                    raise ValueError("Invalid candle low.")

                if previous_time is not None:
                    if timestamp <= previous_time:
                        raise ValueError(
                            "Candles must be strictly chronological."
                        )

                previous_time = timestamp
                candles.append(candle)

    except (OSError, ValueError, TypeError, KeyError) as exc:
        error = str(exc)

    return render(
        request,
        "charts/chart.html",
        {
            "candles": candles,
            "error": error,
        }
    )