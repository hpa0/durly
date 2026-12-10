# durly

Parse and format human-friendly durations in Python. Zero dependencies, fully typed, one small module.

```python
>>> from datetime import timedelta
>>> from durly import parse_duration, format_duration

>>> parse_duration("1h30m")
datetime.timedelta(seconds=5400)
>>> parse_duration("2 days, 3 hours")
datetime.timedelta(days=2, seconds=10800)
>>> parse_duration("PT1H30M")
datetime.timedelta(seconds=5400)

>>> format_duration(timedelta(seconds=5400))
'1h 30m'
>>> format_duration(timedelta(seconds=5400), style="long")
'1 hour, 30 minutes'
```

## Install

```sh
pip install durly
```

Requires Python 3.9+.

## Accepted input

| Form | Examples |
| --- | --- |
| Compact | `1h30m`, `90s`, `250ms`, `1d2h3m4s` |
| Spaced / worded | `1h 30m`, `1 hour 30 minutes`, `2 days, 3 hours`, `1 hour and 30 minutes` |
| Fractions | `1.5h`, `.5s` |
| Clock style | `1:30:00` (H:MM:SS), `05:30` (MM:SS), `0:00:01.5` |
| ISO 8601 | `PT1H30M`, `P1DT2H`, `P2W`, `PT0.5S` |
| Signed | `-5m`, `+5m`, `-PT5M` |
| Bare number | `90`, only with `default_unit="s"` (any unit works) |

Units: `us`/`µs`, `ms`, `s`, `m`, `h`, `d`, `w`, plus the long names (`minutes`, `hours`, ...). Matching is case-insensitive, and `m` always means minutes.

Months and years are rejected on purpose, because their length depends on the calendar. `P1Y` and `1 month` raise `DurationError`.

## API

### `parse_duration(text, *, default_unit=None) -> timedelta`

Parses a string into a `datetime.timedelta`. Raises `DurationError` (a subclass of `ValueError`) if the text is not a valid duration or is out of range for `timedelta`, and `TypeError` if `text` is not a `str`. Values finer than a microsecond are rounded.

### `format_duration(td, *, style="compact", max_units=None) -> str`

Formats a `timedelta`.

- `style="compact"` gives `1h 30m`; `style="long"` gives `1 hour, 30 minutes`.
- `max_units=2` keeps only the two largest non-zero units (truncating, not rounding).
- Output uses days as the largest unit, and negative durations get a leading `-`.

`parse_duration(format_duration(td)) == td` holds for every `timedelta`, in both styles.

## Development

```sh
pip install -e .
python -m unittest discover -s tests -v
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

## License

MIT, see [LICENSE](LICENSE).
