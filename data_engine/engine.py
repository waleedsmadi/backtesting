
from __future__ import annotations

import csv
import math

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional
from zoneinfo import ZoneInfo


UTC = timezone.utc

REQUIRED_COLUMNS = {
    "time",
    "open",
    "high",
    "low",
    "close",
}

COLUMN_ALIASES = {
    "time": {
        "time", "timestamp", "datetime", "date",
        "date_time", "open_time"
    },
    "open": {"open", "o"},
    "high": {"high", "h"},
    "low": {"low", "l"},
    "close": {"close", "c"},
    "volume": {"volume", "vol", "tick_volume", "v"},
}

TIMEFRAMES = {
    "M1": timedelta(minutes=1),
    "M5": timedelta(minutes=5),
    "M15": timedelta(minutes=15),
    "M30": timedelta(minutes=30),
    "H1": timedelta(hours=1),
    "H4": timedelta(hours=4),
    "D1": timedelta(days=1),
    "W1": timedelta(days=7),
}


class MarketDataError(Exception):
    """Base exception for market data errors."""


class DataValidationError(MarketDataError):
    """Raised when market data contains invalid records."""


@dataclass(frozen=True)
class Candle:
    time: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float = 0.0

    def to_dict(self):
        return {
            "time": self.time.isoformat(),
            "open": self.open,
            "high": self.high,
            "low": self.low,
            "close": self.close,
            "volume": self.volume,
        }


@dataclass(frozen=True)
class DataIssue:
    severity: str
    code: str
    message: str
    row: Optional[int] = None


@dataclass
class MarketData:
    candles: list[Candle]
    source: Optional[str] = None
    source_timezone: str = "UTC"
    timeframe: Optional[str] = None
    issues: list[DataIssue] = field(default_factory=list)

    def __len__(self):
        return len(self.candles)

    def __iter__(self):
        return iter(self.candles)

    @property
    def start_time(self):
        return self.candles[0].time if self.candles else None

    @property
    def end_time(self):
        return self.candles[-1].time if self.candles else None

    def to_dicts(self):
        return [candle.to_dict() for candle in self.candles]

    def validate_gaps(self, timeframe=None):
        """
        Detect missing intervals.

        This is an informational check, not an automatic error.
        Markets may have legitimate session breaks and holidays.
        """
        timeframe = timeframe or self.timeframe

        if timeframe not in TIMEFRAMES:
            raise ValueError(
                "A supported timeframe is required for gap detection."
            )

        if len(self.candles) < 2:
            return []

        interval = TIMEFRAMES[timeframe]
        gaps = []

        for previous, current in zip(
            self.candles, self.candles[1:]
        ):
            difference = current.time - previous.time

            if difference > interval:
                missing = int(difference / interval) - 1

                gaps.append({
                    "after": previous.time.isoformat(),
                    "before": current.time.isoformat(),
                    "missing_intervals": missing,
                })

        return gaps

    def resample(self, timeframe):
        """
        Aggregate candles into a larger timeframe.

        Open  = first candle open
        High  = maximum high
        Low   = minimum low
        Close = last candle close
        Volume = sum of volumes

        Buckets are aligned to UTC boundaries.
        """
        if timeframe not in TIMEFRAMES:
            raise ValueError(
                f"Unsupported timeframe: {timeframe}"
            )

        if not self.candles:
            return MarketData(
                candles=[],
                source=self.source,
                source_timezone=self.source_timezone,
                timeframe=timeframe,
            )

        interval = TIMEFRAMES[timeframe]
        buckets = {}

        for candle in self.candles:
            bucket_time = _bucket_start(candle.time, timeframe)

            if bucket_time not in buckets:
                buckets[bucket_time] = []

            buckets[bucket_time].append(candle)

        result = []

        for bucket_time in sorted(buckets):
            group = buckets[bucket_time]

            result.append(
                Candle(
                    time=bucket_time,
                    open=group[0].open,
                    high=max(c.high for c in group),
                    low=min(c.low for c in group),
                    close=group[-1].close,
                    volume=sum(c.volume for c in group),
                )
            )

        return MarketData(
            candles=result,
            source=self.source,
            source_timezone=self.source_timezone,
            timeframe=timeframe,
        )


def _normalize_header(header):
    header = (
        header.strip()
        .lower()
        .replace(" ", "_")
        .replace("-", "_")
    )

    for canonical, aliases in COLUMN_ALIASES.items():
        if header in aliases:
            return canonical

    return header


def _parse_time(value, source_timezone):
    value = value.strip()

    if not value:
        raise ValueError("Empty timestamp")

    try:
        # Supports ISO-8601 timestamps and timezone offsets.
        parsed = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )
    except ValueError:
        # Supports Unix timestamps in seconds.
        try:
            parsed = datetime.fromtimestamp(
                float(value), tz=UTC
            )
        except (ValueError, OverflowError, OSError):
            raise ValueError(
                f"Invalid timestamp: {value}"
            )

    # Naive timestamps are interpreted using the
    # explicitly supplied source timezone.
    if parsed.tzinfo is None:
        parsed = parsed.replace(
            tzinfo=ZoneInfo(source_timezone)
        )

    return parsed.astimezone(UTC)


def _parse_number(value, column):
    try:
        number = float(value)
    except (ValueError, TypeError):
        raise ValueError(
            f"Invalid numeric value in {column}: {value}"
        )

    if not math.isfinite(number):
        raise ValueError(
            f"Non-finite numeric value in {column}"
        )

    return number


def _validate_candle(candle):
    if candle.open <= 0 or candle.close <= 0:
        return "Open and close must be greater than zero."

    if candle.high <= 0 or candle.low <= 0:
        return "High and low must be greater than zero."

    if candle.high < candle.low:
        return "High cannot be lower than Low."

    if candle.high < max(candle.open, candle.close):
        return "High is below Open or Close."

    if candle.low > min(candle.open, candle.close):
        return "Low is above Open or Close."

    if candle.volume < 0:
        return "Volume cannot be negative."

    return None


def _bucket_start(timestamp, timeframe):
    if timeframe == "W1":
        start = timestamp.date() - timedelta(
            days=timestamp.weekday()
        )
        return datetime(
            start.year, start.month, start.day,
            tzinfo=UTC
        )

    if timeframe == "D1":
        return timestamp.replace(
            hour=0, minute=0, second=0, microsecond=0
        )

    seconds = int(TIMEFRAMES[timeframe].total_seconds())
    epoch = int(timestamp.timestamp())
    bucket_epoch = (epoch // seconds) * seconds

    return datetime.fromtimestamp(bucket_epoch, tz=UTC)


def load_csv(
    file_path,
    source_timezone="UTC",
    timeframe=None,
    duplicate_policy="error",
):
    """
    Load and normalize an OHLCV CSV file.

    duplicate_policy:
        error = reject duplicate timestamps
        first = keep first occurrence
        last  = keep last occurrence

    All resulting timestamps are timezone-aware UTC.
    """

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(
            f"Market data file not found: {path}"
        )

    if not path.is_file():
        raise MarketDataError(
            f"Not a file: {path}"
        )

    if duplicate_policy not in {"error", "first", "last"}:
        raise ValueError("Invalid duplicate_policy")

    try:
        ZoneInfo(source_timezone)
    except Exception as exc:
        raise ValueError(
            f"Unknown source timezone: {source_timezone}"
        ) from exc

    if timeframe is not None and timeframe not in TIMEFRAMES:
        raise ValueError(f"Unsupported timeframe: {timeframe}")

    issues = []
    candles = []

    with path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:

        sample = file.read(4096)
        file.seek(0)

        try:
            dialect = csv.Sniffer().sniff(
                sample, delimiters=",;\t"
            )
        except csv.Error:
            dialect = csv.excel

        reader = csv.DictReader(file, dialect=dialect)

        if not reader.fieldnames:
            raise MarketDataError("CSV has no header.")

        normalized_headers = [
            _normalize_header(name)
            for name in reader.fieldnames
        ]

        if len(normalized_headers) != len(set(normalized_headers)):
            raise MarketDataError(
                "CSV contains duplicate column names after normalization."
            )

        missing = REQUIRED_COLUMNS - set(normalized_headers)

        if missing:
            raise MarketDataError(
                f"Missing required columns: {sorted(missing)}"
            )

        # Map normalized names to original CSV names.
        column_map = dict(
            zip(normalized_headers, reader.fieldnames)
        )

        for row_number, row in enumerate(reader, start=2):
            try:
                timestamp = _parse_time(
                    row[column_map["time"]],
                    source_timezone,
                )

                candle = Candle(
                    time=timestamp,
                    open=_parse_number(
                        row[column_map["open"]], "open"
                    ),
                    high=_parse_number(
                        row[column_map["high"]], "high"
                    ),
                    low=_parse_number(
                        row[column_map["low"]], "low"
                    ),
                    close=_parse_number(
                        row[column_map["close"]], "close"
                    ),
                    volume=_parse_number(
                        row[column_map["volume"]], "volume"
                    ) if "volume" in column_map else 0.0,
                )

                error = _validate_candle(candle)

                if error:
                    raise ValueError(error)

                candles.append(candle)

            except (ValueError, TypeError, KeyError) as exc:
                issues.append(
                    DataIssue(
                        severity="error",
                        code="INVALID_ROW",
                        message=str(exc),
                        row=row_number,
                    )
                )

    if not candles:
        raise DataValidationError(
            "No valid candles were found in the CSV."
        )

    # Sort chronologically.
    candles.sort(key=lambda candle: candle.time)

    # Detect and handle duplicate timestamps.
    deduplicated = []
    seen = {}

    for candle in candles:
        if candle.time not in seen:
            seen[candle.time] = candle
            deduplicated.append(candle)
            continue

        if duplicate_policy == "error":
            raise DataValidationError(
                "Duplicate timestamp detected: "
                f"{candle.time.isoformat()}"
            )

        issues.append(
            DataIssue(
                severity="warning",
                code="DUPLICATE_TIMESTAMP",
                message=(
                    f"Duplicate timestamp: "
                    f"{candle.time.isoformat()}"
                ),
            )
        )

        if duplicate_policy == "last":
            seen[candle.time] = candle

    if duplicate_policy == "last":
        deduplicated = sorted(
            seen.values(), key=lambda candle: candle.time
        )

    if issues:
        errors = [
            issue for issue in issues
            if issue.severity == "error"
        ]

        if errors:
            raise DataValidationError(
                f"{len(errors)} invalid CSV row(s). "
                f"First error: {errors[0].message}"
            )

    return MarketData(
        candles=deduplicated,
        source=str(path.resolve()),
        source_timezone=source_timezone,
        timeframe=timeframe,
        issues=issues,
    )
