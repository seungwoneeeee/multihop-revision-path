from __future__ import annotations

import sys
import unittest
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from answer_revision_analysis.calendar_values import (
    compare_value,
    parse_calendar_date,
    parse_value,
)


class CalendarValueTests(unittest.TestCase):
    def test_equivalent_complete_date_formats(self) -> None:
        values = (
            "25 March 2017",
            "March 25, 2017",
            "2017-03-25",
            "25th March 2017",
            "MARCH 25TH, 2017.",
        )
        for value in values:
            with self.subTest(value=value):
                self.assertEqual(
                    compare_value(value, "25 March 2017", "full")["status"],
                    "match",
                )

    def test_valid_and_invalid_leap_days(self) -> None:
        self.assertEqual(parse_calendar_date("2000-02-29")["status"], "parsed")
        self.assertEqual(parse_calendar_date("1900-02-29")["status"], "unscored")

    def test_ordinal_suffix_is_validated(self) -> None:
        self.assertEqual(parse_calendar_date("11th March 2017")["status"], "parsed")
        self.assertEqual(
            parse_calendar_date("11st March 2017")["reason"], "invalid_ordinal"
        )

    def test_full_date_does_not_accept_partial_date(self) -> None:
        for value in ("2017", "March 2017", "2017-03"):
            with self.subTest(value=value):
                self.assertEqual(
                    compare_value(value, "25 March 2017", "full")["status"],
                    "unscored",
                )

    def test_year_can_be_projected_from_complete_date(self) -> None:
        for value in ("2017", "25 March 2017", "2017-03-25"):
            with self.subTest(value=value):
                self.assertEqual(compare_value(value, "2017", "year")["status"], "match")
        self.assertEqual(
            compare_value("2016-03-25", "2017", "year")["status"], "nonmatch"
        )

    def test_ranges_bce_prose_and_multiple_dates_are_unscored(self) -> None:
        values = (
            "2016–2017",
            "2017 or 2018",
            "about 2017",
            "489 BC",
            "25 March 2017 / 26 March 2017",
            "Born on 25 March 2017",
            "25/03/2017",
        )
        for value in values:
            with self.subTest(value=value):
                self.assertEqual(parse_value(value, "year")["status"], "unscored")

    def test_nfkc_and_whitespace_normalization(self) -> None:
        result = compare_value(" ２５ March\n２０１７ ", "2017-03-25", "full")
        self.assertEqual(result["status"], "match")

    def test_invalid_granularity_is_unscored(self) -> None:
        self.assertEqual(parse_value("2017", "month")["reason"], "unsupported_granularity")


if __name__ == "__main__":
    unittest.main()
