"""Conservative alignment of calendar questions to official relation triples.

The alignment intentionally supports only the birth, death, and publication
relations used by the submitted analysis. It requires a whole-question template
match and exactly one normalized official object. It does not perform fuzzy
entity matching, alias expansion, or factual inference.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable
from typing import Any


RULE_VERSION = "official-calendar-relation-v1"


def normalize_text(text: object) -> str:
    """Normalize case, Unicode width, punctuation, and whitespace."""

    value = unicodedata.normalize("NFKC", str(text)).casefold()
    value = "".join(
        " " if unicodedata.category(character).startswith("P") else character
        for character in value
    )
    return " ".join(value.split())


_TEMPLATES: tuple[tuple[str, str, str], ...] = (
    (r"What is the birth year of (.+)", "date of birth", "year"),
    (r"(?:What|In what|In which) year was (.+) born", "date of birth", "year"),
    (r"What is the (?:birth date|date of birth) of (.+)", "date of birth", "full"),
    (r"When was (.+) born", "date of birth", "full"),
    (r"What is the death year of (.+)", "date of death", "year"),
    (r"(?:What|In what|In which) year did (.+) die", "date of death", "year"),
    (r"What is the (?:death date|date of death) of (.+)", "date of death", "full"),
    (r"When did (.+) die", "date of death", "full"),
    (r"What is the (?:release|publication) year of (.+)", "publication date", "year"),
    (
        r"(?:What|In what|In which) year was (.+) (?:released|published)",
        "publication date",
        "year",
    ),
    (r"What is the (?:release|publication) date of (.+)", "publication date", "full"),
    (r"When was (.+) (?:released|published)", "publication date", "full"),
)
_COMPILED_TEMPLATES = tuple(
    (re.compile(pattern, re.IGNORECASE), relation, granularity)
    for pattern, relation, granularity in _TEMPLATES
)

_MONTH = (
    r"(?:January|February|March|April|May|June|July|August|September|"
    r"October|November|December)"
)
_YEAR_FORMATS = tuple(
    re.compile(pattern, re.IGNORECASE)
    for pattern in (
        r"(?P<year>\d{3,4})",
        rf"\d{{1,2}}(?:st|nd|rd|th)? {_MONTH} (?P<year>\d{{3,4}})",
        rf"{_MONTH} \d{{1,2}}(?:st|nd|rd|th)?,? (?P<year>\d{{3,4}})",
        rf"{_MONTH} (?P<year>\d{{3,4}})",
        r"(?P<year>\d{4})-\d{2}-\d{2}",
    )
)


def _project_year(raw_target: str) -> str | None:
    """Project one CE year from an explicitly supported official format."""

    value = " ".join(unicodedata.normalize("NFKC", raw_target).split())
    for pattern in _YEAR_FORMATS:
        match = pattern.fullmatch(value)
        if match:
            year = int(match["year"])
            return str(year) if year > 0 else None
    return None


def _excluded(reason: str) -> dict[str, Any]:
    return {
        "status": "excluded",
        "reason": reason,
        "subject": None,
        "relation": None,
        "target": None,
        "raw_target": None,
        "granularity": None,
        "matched_triples": [],
        "rule_version": RULE_VERSION,
    }


def align_question(
    question: str,
    triples: Iterable[Iterable[str]] | None,
) -> dict[str, Any]:
    """Align a supported question to one official subject-relation object.

    Triples must be three nonempty strings: ``(subject, relation, object)``.
    Duplicate equivalent objects are allowed. Distinct objects are excluded,
    even when they would project to the same year.
    """

    result = _excluded("unsupported_question_template")
    text = " ".join(unicodedata.normalize("NFKC", str(question)).split())
    if text.endswith("?"):
        text = text[:-1].rstrip()

    parsed = []
    for pattern, relation, granularity in _COMPILED_TEMPLATES:
        match = pattern.fullmatch(text)
        if match:
            parsed.append((match[1], relation, granularity))
    if not parsed:
        return result

    unique_parses = {
        (normalize_text(subject), relation, granularity)
        for subject, relation, granularity in parsed
    }
    if len(unique_parses) != 1:
        result["reason"] = "ambiguous_question_template"
        return result

    subject, relation, granularity = parsed[0]
    result.update(subject=subject, relation=relation, granularity=granularity)
    supplied = list(triples or [])
    if not supplied:
        result["reason"] = "no_official_triples"
        return result
    if any(
        not isinstance(triple, (list, tuple))
        or len(triple) != 3
        or not all(isinstance(field, str) and field.strip() for field in triple)
        for triple in supplied
    ):
        result["reason"] = "malformed_official_triple"
        return result

    hits = [
        list(triple)
        for triple in supplied
        if normalize_text(triple[0]) == normalize_text(subject)
        and normalize_text(triple[1]) == normalize_text(relation)
    ]
    result["matched_triples"] = hits
    if not hits:
        result["reason"] = "subject_relation_not_matched"
        return result
    if len({normalize_text(triple[2]) for triple in hits}) != 1:
        result["reason"] = "multiple_official_objects"
        return result

    raw_target = hits[0][2]
    target = _project_year(raw_target) if granularity == "year" else raw_target
    result["raw_target"] = raw_target
    if target is None:
        result["reason"] = "unsupported_or_ambiguous_year_target"
        return result
    if not normalize_text(target):
        result["reason"] = "empty_normalized_target"
        return result

    result.update(
        status="matched",
        reason="canonical_subject_relation_match",
        target=target,
    )
    return result
