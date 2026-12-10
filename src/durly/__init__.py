"""durly: parse and format human-friendly durations.

>>> from durly import parse_duration, format_duration
>>> parse_duration("1h30m")
datetime.timedelta(seconds=5400)
>>> format_duration(parse_duration("90m"))
'1h 30m'
"""

from ._core import DurationError, format_duration, parse_duration

__all__ = ["DurationError", "format_duration", "parse_duration"]
__version__ = "0.1.0"
