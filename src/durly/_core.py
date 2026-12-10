"""Core implementation of durly: parse and format durations."""

from __future__ import annotations

import re
from datetime import timedelta
from decimal import Decimal
from typing import Optional

__all__ = ["DurationError", "parse_duration", "format_duration"]


class DurationError(ValueError):
    """Raised when a duration string cannot be parsed or a value is out of range."""


_US = 1
_MS = 1_000
_SEC = 1_000_000
_MIN = 60 * _SEC
_HOUR = 60 * _MIN
_DAY = 24 * _HOUR
_WEEK = 7 * _DAY

_UNIT_ALIASES = {
    _US: ("us", "µs", "μs", "usec", "usecs", "microsecond", "microseconds"),
    _MS: ("ms", "msec", "msecs", "millisecond", "milliseconds"),
    _SEC: ("s", "sec", "secs", "second", "seconds"),
    _MIN: ("m", "min", "mins", "minute", "minutes"),
    _HOUR: ("h", "hr", "hrs", "hour", "hours"),
    _DAY: ("d", "day", "days"),
    _WEEK: ("w", "wk", "wks", "week", "weeks"),
}
_UNITS = {alias: size for size, aliases in _UNIT_ALIASES.items() for alias in aliases}

_TOKEN = re.compile(r"(\d+(?:\.\d+)?|\.\d+)\s*([a-zµμ]*)", re.IGNORECASE)
_SEP = re.compile(r"\s*(?:,\s*)?(?:and\s+)?", re.IGNORECASE)
_CLOCK = re.compile(r"^(?:(\d+):)?(\d+):(\d{2})(?:\.(\d{1,6}))?$")
_ISO = re.compile(
    r"^P(?:(\d+)W)?(?:(\d+)D)?"
    r"(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+(?:[.,]\d+)?)S)?)?$",
    re.IGNORECASE,
)


def _to_us(value: Decimal | int, size: int) -> int:
    return int((Decimal(value) * size).to_integral_value())


def _parse_iso(s: str) -> Optional[int]:
    m = _ISO.match(s)
    if not m:
        return None
    weeks, days, hours, minutes, seconds = m.groups()
    if all(g is None for g in m.groups()) or s.upper().endswith("T"):
        raise DurationError(f"invalid ISO 8601 duration: {s!r}")
    total = 0
    for value, size in (
        (weeks, _WEEK),
        (days, _DAY),
        (hours, _HOUR),
        (minutes, _MIN),
        (seconds.replace(",", ".") if seconds else None, _SEC),
    ):
        if value is not None:
            total += _to_us(Decimal(value), size)
    return total


def _parse_clock(s: str) -> Optional[int]:
    m = _CLOCK.match(s)
    if not m:
        return None
    hours, minutes, seconds, frac = m.groups()
    mins, secs = int(minutes), int(seconds)
    if secs >= 60 or (hours is not None and mins >= 60):
        raise DurationError(f"invalid clock-style duration: {s!r}")
    total = (int(hours or 0) * 60 + mins) * _MIN + secs * _SEC
    if frac:
        total += int(frac.ljust(6, "0"))
    return total


def _parse_tokens(s: str, default_unit: Optional[str]) -> int:
    pos, total, count = 0, 0, 0
    while pos < len(s):
        m = _TOKEN.match(s, pos)
        if not m:
            raise DurationError(f"cannot parse duration: {s!r}")
        number, unit = m.group(1), m.group(2).lower()
        if unit == "":
            if count == 0 and m.end() == len(s) and default_unit:
                unit = default_unit
            else:
                raise DurationError(f"missing unit in duration: {s!r}")
        size = _UNITS.get(unit)
        if size is None:
            raise DurationError(f"unknown unit {unit!r} in duration: {s!r}")
        total += _to_us(Decimal(number), size)
        count += 1
        sep = _SEP.match(s, m.end())
        if sep.end() == len(s) and sep.group().strip():
            raise DurationError(f"trailing separator in duration: {s!r}")
        pos = sep.end()
    if count == 0:
        raise DurationError(f"cannot parse duration: {s!r}")
    return total


def parse_duration(text: str, *, default_unit: Optional[str] = None) -> timedelta:
    """Parse a human-friendly duration string into a :class:`datetime.timedelta`.

    Accepted forms::

        "1h30m"  "1h 30m"  "2 days, 3 hours"  "1.5h"  "250ms"
        "1:30:00"  "05:30"  "PT1H30M"  "P1DT2H"  "-5m"

    ``m`` always means minutes. Months and years are rejected because their
    length is ambiguous. A bare number such as ``"90"`` is only accepted when
    ``default_unit`` is given (for example ``default_unit="s"``).

    Raises :class:`DurationError` (a ``ValueError``) for anything it cannot parse.
    """
    if not isinstance(text, str):
        raise TypeError(f"expected str, got {type(text).__name__}")
    if default_unit is not None and default_unit.lower() not in _UNITS:
        raise DurationError(f"unknown default_unit: {default_unit!r}")
    s = text.strip()
    sign = 1
    if s[:1] in ("+", "-"):
        sign = -1 if s[0] == "-" else 1
        s = s[1:].lstrip()
    if not s:
        raise DurationError("empty duration")

    micro = None
    if s[:1] in ("P", "p"):
        micro = _parse_iso(s)
        if micro is None:
            raise DurationError(
                f"unsupported ISO 8601 duration (years/months are ambiguous): {s!r}"
            )
    if micro is None:
        micro = _parse_clock(s)
    if micro is None:
        micro = _parse_tokens(s, default_unit.lower() if default_unit else None)

    try:
        return timedelta(microseconds=sign * micro)
    except OverflowError as exc:
        raise DurationError(f"duration out of range: {text!r}") from exc


_FORMAT_UNITS = (
    (_DAY, "d", "day"),
    (_HOUR, "h", "hour"),
    (_MIN, "m", "minute"),
    (_SEC, "s", "second"),
    (_MS, "ms", "millisecond"),
    (_US, "us", "microsecond"),
)


def format_duration(
    td: timedelta, *, style: str = "compact", max_units: Optional[int] = None
) -> str:
    """Format a :class:`datetime.timedelta` as text.

    ``style="compact"`` gives ``"1h 30m"``; ``style="long"`` gives
    ``"1 hour, 30 minutes"``. ``max_units`` keeps only the largest N non-zero
    units (the rest are truncated, not rounded). Negative durations get a
    leading ``-``.
    """
    if style not in ("compact", "long"):
        raise ValueError("style must be 'compact' or 'long'")
    if max_units is not None and max_units < 1:
        raise ValueError("max_units must be at least 1")
    if not isinstance(td, timedelta):
        raise TypeError(f"expected timedelta, got {type(td).__name__}")

    micro = (td.days * 86_400 + td.seconds) * _SEC + td.microseconds
    negative = micro < 0
    micro = abs(micro)
    if micro == 0:
        return "0s" if style == "compact" else "0 seconds"

    parts = []
    for size, short, long_ in _FORMAT_UNITS:
        quantity, micro = divmod(micro, size)
        if quantity:
            if style == "compact":
                parts.append(f"{quantity}{short}")
            else:
                parts.append(f"{quantity} {long_}{'' if quantity == 1 else 's'}")
    if max_units is not None:
        parts = parts[:max_units]
    text = (" " if style == "compact" else ", ").join(parts)
    return f"-{text}" if negative else text
