from pathlib import Path

from django.conf import settings
from django.shortcuts import render

from data_engine import load_csv


def chart_view(request):

    file_path = (
        Path(settings.BASE_DIR)
        / "market_data"
        / "sample.csv"
    )

    candles = []

    error = None

    try:

        market_data = load_csv(
            file_path,
            source_timezone="UTC",
            timeframe="H1",
        )

        candles = market_data.to_chart_dicts()

    except Exception as exc:

        error = str(exc)

    return render(
        request,
        "charts/chart.html",
        {
            "candles": candles,
            "error": error,
        }
    )
