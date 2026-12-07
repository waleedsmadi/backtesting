
from __future__ import annotations

import csv
import math

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional
from zoneinfo import ZoneInfo


UTC = timezone.utc


# =====================================================
# TIMEFRAMES
# =====================================================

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


# =====================================================
# CSV CONFIGURATION
# =====================================================

REQUIRED_COLUMNS = {
    "time",
    "open",
    "high",
    "low",
    "close",
}

COLUMN_ALIASES = {
    "time": {
        "time", "timestamp", "datetime",
        "date", "date_time", "open_time"
    },
    "open": {"open", "o"},
    "high": {"high", "h"},
    "low": {"low", "l"},
    "close": {"close", "c"},
    "volume": {
        "volume", "vol", "tick_volume", "v"
    },
}


# =====================================================
# EXCEPTIONS
# =====================================================

class MarketDataError(Exception):
    pass


class DataValidationError(MarketDataError):
    pass


# =====================================================
# CANDLE
# =====================================================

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

    def to_chart_dict(self):

        return {
            "time": int(self.time.timestamp()),
            "open": self.open,
            "high": self.high,
            "low": self.low,
            "close": self.close,
        }


# =====================================================
# DATA ISSUE
# =====================================================

@dataclass(frozen=True)
class DataIssue:

    severity: str
    code: str
    message: str
    row: Optional[int] = None


# =====================================================
# MARKET DATA
# =====================================================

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

    def __getitem__(self, index):
        return self.candles[index]

    @property
    def start_time(self):

        return self.candles[0].time if self.candles else None

    @property
    def end_time(self):

        return self.candles[-1].time if self.candles else None

    def to_dicts(self):

        return [c.to_dict() for c in self.candles]

    def to_chart_dicts(self):

        return [c.to_chart_dict() for c in self.candles]

    # =================================================
    # GAP DETECTION
    # =================================================

    def validate_gaps(self, timeframe=None):

        timeframe = timeframe or self.timeframe

        if timeframe not in TIMEFRAMES:
            raise ValueError("Supported timeframe is required.")

        if len(self.candles) < 2:
            return []

        interval = TIMEFRAMES[timeframe]

        gaps = []

        for previous, current in zip(
            self.candles,
            self.candles[1:]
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

    # =================================================
    # RESAMPLING
    # =================================================

    def resample(self, timeframe):

        if timeframe not in TIMEFRAMES:
            raise ValueError(
                f"Unsupported timeframe: {timeframe}"
            )

        if (
            self.timeframe in TIMEFRAMES
            and TIMEFRAMES[timeframe] < TIMEFRAMES[self.timeframe]
        ):
            raise ValueError(
                "Cannot resample into a smaller timeframe."
            )

        if not self.candles:

            return MarketData(
                candles=[],
                source=self.source,
                source_timezone=self.source_timezone,
                timeframe=timeframe,
            )

        buckets = {}

        for candle in self.candles:

            bucket_time = _bucket_start(
                candle.time,
                timeframe
            )

            buckets.setdefault(bucket_time, []).append(candle)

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


# =====================================================
# HEADER NORMALIZATION
# =====================================================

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


# =====================================================
# TIME PARSING
# =====================================================

def _parse_time(value, source_timezone):

    value = str(value).strip()

    if not value:
        raise ValueError("Empty timestamp.")

    # First: detect numeric Unix timestamps.
    try:
        timestamp = float(value)

        if not math.isfinite(timestamp):
            raise ValueError("Invalid timestamp.")

        absolute = abs(timestamp)

        if absolute >= 1e17:
            # Nanoseconds
            timestamp /= 1_000_000_000

        elif absolute >= 1e14:
            # Microseconds
            timestamp /= 1_000_000

        elif absolute >= 1e11:
            # Milliseconds
            timestamp /= 1_000

        # Otherwise: Seconds
        return datetime.fromtimestamp(
            timestamp,
            tz=UTC
        )

    except ValueError:
        pass

    except (OverflowError, OSError):
        raise ValueError(
            f"Timestamp out of supported range: {value}"
        )

    # Second: ISO-8601 timestamps.
    try:

        parsed = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )

    except ValueError:

        raise ValueError(
            f"Invalid timestamp: {value}"
        )

    if parsed.tzinfo is None:

        parsed = parsed.replace(
            tzinfo=ZoneInfo(source_timezone)
        )

    return parsed.astimezone(UTC)

    value = str(value).strip()

    if not value:
        raise ValueError("Empty timestamp.")

    # ISO-8601
    try:

        parsed = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )

        if parsed.tzinfo is None:

            parsed = parsed.replace(
                tzinfo=ZoneInfo(source_timezone)
            )

        return parsed.astimezone(UTC)

    except ValueError:
        pass

    # Unix timestamp
    try:

        timestamp = float(value)

        if not math.isfinite(timestamp):
            raise ValueError("Invalid timestamp.")

        absolute = abs(timestamp)

        # Nanoseconds
        if absolute >= 1e17:
            timestamp /= 1_000_000_000

        # Microseconds
        elif absolute >= 1e14:
            timestamp /= 1_000_000

        # Milliseconds
        elif absolute >= 1e11:
            timestamp /= 1_000

        return datetime.fromtimestamp(
            timestamp,
            tz=UTC
        )

    except (ValueError, OverflowError, OSError):

        raise ValueError(
            f"Invalid timestamp: {value}"
        )


# =====================================================
# NUMBER PARSING
# =====================================================

def _parse_number(value, column):

    try:
        number = float(value)

    except (ValueError, TypeError):

        raise ValueError(
            f"Invalid numeric value in {column}: {value}"
        )

    if not math.isfinite(number):

        raise ValueError(
            f"Non-finite numeric value in {column}."
        )

    return number


# =====================================================
# CANDLE VALIDATION
# =====================================================

def _validate_candle(candle):

    if min(
        candle.open,
        candle.high,
        candle.low,
        candle.close
    ) <= 0:

        return "OHLC prices must be greater than zero."

    if candle.high < candle.low:

        return "High cannot be lower than Low."

    if candle.high < max(
        candle.open,
        candle.close
    ):

        return "High is below Open or Close."

    if candle.low > min(
        candle.open,
        candle.close
    ):

        return "Low is above Open or Close."

    if candle.volume < 0:

        return "Volume cannot be negative."

    return None


# =====================================================
# TIMEFRAME BUCKETS
# =====================================================

def _bucket_start(timestamp, timeframe):

    if timeframe == "W1":

        start = timestamp.date() - timedelta(
            days=timestamp.weekday()
        )

        return datetime(
            start.year,
            start.month,
            start.day,
            tzinfo=UTC
        )

    if timeframe == "D1":

        return timestamp.replace(
            hour=0,
            minute=0,
            second=0,
            microsecond=0
        )

    seconds = int(
        TIMEFRAMES[timeframe].total_seconds()
    )

    epoch = int(timestamp.timestamp())

    bucket_epoch = (epoch // seconds) * seconds

    return datetime.fromtimestamp(
        bucket_epoch,
        tz=UTC
    )


# =====================================================
# CSV LOADER
# =====================================================

def load_csv(
    file_path,
    source_timezone="UTC",
    timeframe=None,
    duplicate_policy="error",
    invalid_row_policy="error",
):

    path = Path(file_path)

    if not path.exists():

        raise FileNotFoundError(
            f"Market data file not found: {path}"
        )

    if not path.is_file():

        raise MarketDataError(
            f"Not a file: {path}"
        )

    if duplicate_policy not in {
        "error", "first", "last"
    }:

        raise ValueError("Invalid duplicate_policy.")

    if invalid_row_policy not in {
        "error", "skip"
    }:

        raise ValueError("Invalid invalid_row_policy.")

    try:
        ZoneInfo(source_timezone)

    except Exception as exc:

        raise ValueError(
            f"Unknown source timezone: {source_timezone}"
        ) from exc

    if timeframe is not None and timeframe not in TIMEFRAMES:

        raise ValueError(
            f"Unsupported timeframe: {timeframe}"
        )

    candles = []

    issues = []

    # =============================================
    # READ CSV
    # =============================================

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        sample = file.read(4096)

        file.seek(0)

        try:

            dialect = csv.Sniffer().sniff(
                sample,
                delimiters=",;\t"
            )

        except csv.Error:

            dialect = csv.excel

        reader = csv.DictReader(
            file,
            dialect=dialect
        )

        if not reader.fieldnames:

            raise MarketDataError(
                "CSV has no header."
            )

        normalized = [
            _normalize_header(name)
            for name in reader.fieldnames
        ]

        if len(normalized) != len(set(normalized)):

            raise MarketDataError(
                "Duplicate CSV columns detected."
            )

        missing = REQUIRED_COLUMNS - set(normalized)

        if missing:

            raise MarketDataError(
                f"Missing required columns: {sorted(missing)}"
            )

        column_map = dict(
            zip(normalized, reader.fieldnames)
        )

        # =========================================
        # PARSE ROWS
        # =========================================

        for row_number, row in enumerate(
            reader,
            start=2
        ):

            try:

                candle = Candle(

                    time=_parse_time(
                        row[column_map["time"]],
                        source_timezone
                    ),

                    open=_parse_number(
                        row[column_map["open"]],
                        "open"
                    ),

                    high=_parse_number(
                        row[column_map["high"]],
                        "high"
                    ),

                    low=_parse_number(
                        row[column_map["low"]],
                        "low"
                    ),

                    close=_parse_number(
                        row[column_map["close"]],
                        "close"
                    ),

                    volume=_parse_number(
                        row[column_map["volume"]],
                        "volume"
                    ) if "volume" in column_map
                    and row[column_map["volume"]] not in (None, "")
                    else 0.0,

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

    # =============================================
    # INVALID ROW POLICY
    # =============================================

    errors = [
        issue for issue in issues
        if issue.severity == "error"
    ]

    if errors and invalid_row_policy == "error":

        raise DataValidationError(
            f"{len(errors)} invalid row(s). "
            f"First error: {errors[0].message}"
        )

    if errors and invalid_row_policy == "skip":

        issues = [
            DataIssue(
                severity="warning",
                code=issue.code,
                message=issue.message,
                row=issue.row,
            )
            for issue in issues
        ]

    if not candles:

        raise DataValidationError(
            "No valid candles found."
        )

    # =============================================
    # SORT CHRONOLOGICALLY
    # =============================================

    candles.sort(
        key=lambda candle: candle.time
    )

    # =============================================
    # DUPLICATE DETECTION
    # =============================================

    seen = {}

    for candle in candles:

        if candle.time not in seen:

            seen[candle.time] = candle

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
                )
            )
        )

        if duplicate_policy == "last":

            seen[candle.time] = candle

    if duplicate_policy in {"first", "last"}:

        candles = sorted(
            seen.values(),
            key=lambda candle: candle.time
        )

    # =============================================
    # RETURN MARKET DATA
    # =============================================

    return MarketData(

        candles=candles,

        source=str(path.resolve()),

        source_timezone=source_timezone,

        timeframe=timeframe,

        issues=issues,

    )
