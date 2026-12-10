import doctest
import random
import unittest
from datetime import timedelta

import durly
from durly import DurationError, format_duration, parse_duration


def load_tests(loader, tests, pattern):
    """Also run the examples in the package docstring."""
    tests.addTests(doctest.DocTestSuite(durly))
    return tests


class ParseTests(unittest.TestCase):
    def check(self, text, expected, **kwargs):
        self.assertEqual(parse_duration(text, **kwargs), expected, msg=text)

    def test_compact(self):
        self.check("1h30m", timedelta(hours=1, minutes=30))
        self.check("90s", timedelta(seconds=90))
        self.check("2d", timedelta(days=2))
        self.check("1w", timedelta(weeks=1))
        self.check("250ms", timedelta(milliseconds=250))
        self.check("10us", timedelta(microseconds=10))
        self.check("10µs", timedelta(microseconds=10))
        self.check(
            "1d2h3m4s5ms6us",
            timedelta(days=1, hours=2, minutes=3, seconds=4, milliseconds=5, microseconds=6),
        )

    def test_spaces_and_words(self):
        self.check("1h 30m", timedelta(hours=1, minutes=30))
        self.check("1 hour 30 minutes", timedelta(hours=1, minutes=30))
        self.check("2 days, 3 hours", timedelta(days=2, hours=3))
        self.check("1 hour and 30 minutes", timedelta(hours=1, minutes=30))
        self.check("1 day, 2 hours and 3 minutes", timedelta(days=1, hours=2, minutes=3))
        self.check("  5 mins  ", timedelta(minutes=5))

    def test_fractions(self):
        self.check("1.5h", timedelta(minutes=90))
        self.check(".5s", timedelta(milliseconds=500))
        self.check("0.1s", timedelta(milliseconds=100))
        self.check("1.25d", timedelta(days=1, hours=6))

    def test_case_insensitive(self):
        self.check("1H30M", timedelta(hours=1, minutes=30))
        self.check("5 MIN", timedelta(minutes=5))
        self.check("250MS", timedelta(milliseconds=250))

    def test_clock_style(self):
        self.check("1:30:00", timedelta(hours=1, minutes=30))
        self.check("05:30", timedelta(minutes=5, seconds=30))
        self.check("0:00:01.5", timedelta(seconds=1, milliseconds=500))
        self.check("5:30.250", timedelta(minutes=5, seconds=30, milliseconds=250))
        self.check("100:00:00", timedelta(hours=100))

    def test_clock_style_rejects_out_of_range_fields(self):
        for bad in ("1:75", "1:60:00"):
            with self.subTest(bad=bad):
                with self.assertRaises(DurationError):
                    parse_duration(bad)

    def test_iso8601(self):
        self.check("PT1H30M", timedelta(hours=1, minutes=30))
        self.check("P1DT2H", timedelta(hours=26))
        self.check("P2W", timedelta(days=14))
        self.check("PT0.5S", timedelta(milliseconds=500))
        self.check("PT1,5S", timedelta(seconds=1, milliseconds=500))
        self.check("pt5m", timedelta(minutes=5))

    def test_sign(self):
        self.check("-5m", timedelta(minutes=-5))
        self.check("+5m", timedelta(minutes=5))
        self.check("-PT5M", timedelta(minutes=-5))
        self.check("-1:30:00", -timedelta(hours=1, minutes=30))

    def test_default_unit(self):
        self.check("90", timedelta(seconds=90), default_unit="s")
        self.check("1.5", timedelta(seconds=90), default_unit="m")
        self.check("2", timedelta(hours=2), default_unit="hours")

    def test_default_unit_only_applies_to_a_lone_number(self):
        with self.assertRaises(DurationError):
            parse_duration("1h30", default_unit="s")

    def test_bare_number_without_default_unit(self):
        with self.assertRaises(DurationError):
            parse_duration("90")

    def test_invalid_default_unit(self):
        with self.assertRaises(DurationError):
            parse_duration("90", default_unit="parsecs")

    def test_errors(self):
        bad_inputs = [
            "",
            "   ",
            "abc",
            "h",
            "1x",
            "1 month",
            "1y",
            "P1Y",
            "P1M",
            "P",
            "PT",
            "P1DT",
            "1h,",
            "1h and",
            "1:2:3",
            "--5m",
        ]
        for bad in bad_inputs:
            with self.subTest(bad=bad):
                with self.assertRaises(DurationError):
                    parse_duration(bad)

    def test_duration_error_is_a_value_error(self):
        self.assertTrue(issubclass(DurationError, ValueError))
        with self.assertRaises(ValueError):
            parse_duration("nope")

    def test_overflow_is_reported_as_duration_error(self):
        with self.assertRaises(DurationError):
            parse_duration("99999999999999d")

    def test_non_string_input(self):
        for bad in (90, None, b"5m", timedelta(seconds=1)):
            with self.subTest(bad=bad):
                with self.assertRaises(TypeError):
                    parse_duration(bad)


class FormatTests(unittest.TestCase):
    def test_compact(self):
        self.assertEqual(format_duration(timedelta(hours=1, minutes=30)), "1h 30m")
        self.assertEqual(format_duration(timedelta(days=1, seconds=1)), "1d 1s")
        self.assertEqual(format_duration(timedelta(milliseconds=1500)), "1s 500ms")
        self.assertEqual(format_duration(timedelta(microseconds=1)), "1us")

    def test_long(self):
        self.assertEqual(
            format_duration(timedelta(hours=1, minutes=30), style="long"),
            "1 hour, 30 minutes",
        )
        self.assertEqual(
            format_duration(timedelta(days=2, hours=1), style="long"), "2 days, 1 hour"
        )

    def test_zero(self):
        self.assertEqual(format_duration(timedelta(0)), "0s")
        self.assertEqual(format_duration(timedelta(0), style="long"), "0 seconds")

    def test_negative(self):
        self.assertEqual(format_duration(timedelta(minutes=-5)), "-5m")
        self.assertEqual(format_duration(timedelta(minutes=-5), style="long"), "-5 minutes")
        self.assertEqual(format_duration(timedelta(seconds=-1.5)), "-1s 500ms")

    def test_weeks_are_expressed_as_days(self):
        self.assertEqual(format_duration(timedelta(days=8)), "8d")

    def test_max_units(self):
        td = timedelta(days=1, hours=2, minutes=3)
        self.assertEqual(format_duration(td, max_units=2), "1d 2h")
        self.assertEqual(format_duration(td, max_units=1), "1d")
        self.assertEqual(format_duration(td, max_units=10), "1d 2h 3m")
        self.assertEqual(format_duration(td, style="long", max_units=2), "1 day, 2 hours")

    def test_invalid_arguments(self):
        with self.assertRaises(ValueError):
            format_duration(timedelta(seconds=1), style="verbose")
        with self.assertRaises(ValueError):
            format_duration(timedelta(seconds=1), max_units=0)
        with self.assertRaises(TypeError):
            format_duration(90)


class RoundTripTests(unittest.TestCase):
    def test_hand_picked_values(self):
        values = [
            timedelta(0),
            timedelta(microseconds=1),
            timedelta(seconds=59, microseconds=999999),
            timedelta(hours=1, minutes=30),
            timedelta(days=100, hours=5, microseconds=123456),
            -timedelta(days=3, minutes=7),
        ]
        for td in values:
            for style in ("compact", "long"):
                with self.subTest(td=td, style=style):
                    self.assertEqual(parse_duration(format_duration(td, style=style)), td)

    def test_random_values(self):
        rng = random.Random(1234)
        for _ in range(500):
            td = timedelta(microseconds=rng.randrange(-(10**15), 10**15))
            for style in ("compact", "long"):
                text = format_duration(td, style=style)
                self.assertEqual(parse_duration(text), td, msg=text)


class PackageTests(unittest.TestCase):
    def test_public_api(self):
        self.assertEqual(
            sorted(durly.__all__), ["DurationError", "format_duration", "parse_duration"]
        )
        self.assertRegex(durly.__version__, r"^\d+\.\d+\.\d+")


if __name__ == "__main__":
    unittest.main()
