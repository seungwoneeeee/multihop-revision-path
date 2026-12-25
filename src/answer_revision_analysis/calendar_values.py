"""Strict, annotation-free parsing of date and year answers."""

from __future__ import annotations

import calendar
import datetime as dt
import re
import unicodedata
from typing import Any


RULE_VERSION = "strict-calendar-common-pairs-v1"
MONTHS = {
    name.casefold(): index
    for index, name in enumerate(calendar.month_name)
    if index
}
_MONTH_PATTERN = "(?:" + "|".join(MONTHS) + ")"
_YEAR_PATTERN = r"[0-9]{3,4}"
_DATE_FORMATS = (
    (
        re.compile(
            r"(?P<year>[0-9]{4})-(?P<month>[0-9]{2})-(?P<day>[0-9]{2})"
        ),
        "iso",
    ),
    (
        re.compile(
            rf"(?P<day>[0-9]{{1,2}})(?P<suffix>st|nd|rd|th)? "
            rf"(?P<month>{_MONTH_PATTERN}) (?P<year>{_YEAR_PATTERN})"
        ),
        "day_month_year",
    ),
    (
        re.compile(
            rf"(?P<month>{_MONTH_PATTERN}) (?P<day>[0-9]{{1,2}})"
            rf"(?P<suffix>st|nd|rd|th)?,? (?P<year>{_YEAR_PATTERN})"
        ),
        "month_day_year",
    ),
)
_PARTIAL_DATE = re.compile(
    rf"(?:{_YEAR_PATTERN}|{_MONTH_PATTERN} {_YEAR_PATTERN}|[0-9]{{4}}-[0-9]{{2}})"
)


def normalize_calendar_text(text: object | None) -> str:
    """Apply NFKC/case normalization and remove one sentence-final period."""

    value = " ".join(
        unicodedata.normalize("NFKC", str(text or "")).casefold().split()
    )
    return value[:-1] if value.endswith(".") and not value.endswith("..") else value


def parse_calendar_date(text: object | None) -> dict[str, Any]:
    """Parse a complete, valid calendar date in one supported format."""

    value = normalize_calendar_text(text)
    if not value:
        return {"status": "unscored", "reason": "empty"}

    for pattern, format_name in _DATE_FORMATS:
        match = pattern.fullmatch(value)
        if match is None:
            continue
        fields = match.groupdict()
        year = int(fields["year"])
        day = int(fields["day"])
        month = MONTHS.get(fields["month"])
        if month is None:
            month = int(fields["month"])

        suffix = fields.get("suffix")
        expected_suffix = (
            "th"
            if 10 <= day % 100 <= 20
            else {1: "st", 2: "nd", 3: "rd"}.get(day % 10, "th")
        )
        if suffix and suffix != expected_suffix:
            return {"status": "unscored", "reason": "invalid_ordinal"}
        try:
            date = dt.date(year, month, day)
        except ValueError:
            return {"status": "unscored", "reason": "invalid_calendar_date"}
        return {
            "status": "parsed",
            "reason": "complete_calendar_date",
            "value": date.isoformat(),
            "year": year,
            "format": format_name,
        }

    reason = (
        "incomplete_date"
        if _PARTIAL_DATE.fullmatch(value)
        else "unsupported_or_ambiguous_format"
    )
    return {"status": "unscored", "reason": reason}


def parse_value(text: object | None, granularity: str) -> dict[str, Any]:
    """Parse a full date, or a year/complete date for a year question."""

    if granularity == "full":
        return parse_calendar_date(text)
    if granularity != "year":
        return {"status": "unscored", "reason": "unsupported_granularity"}

    value = normalize_calendar_text(text)
    if re.fullmatch(_YEAR_PATTERN, value):
        year = int(value)
        if 1 <= year <= 9999:
            return {"status": "parsed", "reason": "explicit_year", "value": year}
        return {"status": "unscored", "reason": "invalid_year"}

    complete_date = parse_calendar_date(text)
    if complete_date["status"] == "parsed":
        return {
            "status": "parsed",
            "reason": "year_projected_from_complete_date",
            "value": complete_date["year"],
        }
    return complete_date


def compare_value(
    answer: object | None,
    reference: object | None,
    granularity: str,
) -> dict[str, Any]:
    """Compare parseable calendar values without treating exclusions as errors."""

    target = parse_value(reference, granularity)
    prediction = parse_value(answer, granularity)
    if target["status"] != "parsed":
        return {
            "status": "unscored",
            "reason": "reference_" + target["reason"],
            "reference": target,
            "answer": prediction,
        }
    if prediction["status"] != "parsed":
        return {
            "status": "unscored",
            "reason": "answer_" + prediction["reason"],
            "reference": target,
            "answer": prediction,
        }
    return {
        "status": "match" if prediction["value"] == target["value"] else "nonmatch",
        "reason": "calendar_value_comparison",
        "reference": target,
        "answer": prediction,
    }
