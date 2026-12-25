"""Pure candidate-acceptance rules used in the submitted analysis.

These are surface-form heuristics. A type-valid answer is not necessarily
factually correct, and a rejected candidate is not necessarily incorrect.
"""

from __future__ import annotations

import re
import string
from dataclasses import dataclass


_NATIONALITY_HINTS = {
    "american",
    "british",
    "canadian",
    "chinese",
    "danish",
    "english",
    "french",
    "german",
    "indian",
    "irish",
    "italian",
    "japanese",
    "mexican",
    "polish",
    "russian",
    "spanish",
    "swedish",
}
_COUNTRY_HINTS = {
    "united states",
    "united kingdom",
    "england",
    "france",
    "germany",
    "india",
    "italy",
    "spain",
    "canada",
    "china",
    "japan",
    "russia",
    "mexico",
    "poland",
    "sweden",
    "denmark",
    "ireland",
}
_DATE_TOKEN_RE = re.compile(
    r"\b(?:\d{4}|\d{1,2}\s+[A-Z][a-z]+(?:\s+\d{4})?)\b"
)
_MONTH_TOKEN_RE = re.compile(
    r"\b(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|"
    r"jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|"
    r"nov(?:ember)?|dec(?:ember)?)\b",
    flags=re.IGNORECASE,
)
_LOW_INFORMATION = {
    "",
    "unknown",
    "unk",
    "n/a",
    "none",
    "not sure",
    "cannot determine",
    "can't determine",
    "cannot be determined",
    "not given",
    "no answer",
}
_EXPECTED_KINDS = {"person", "date", "nationality", "boolean", "location", "other"}


def normalize_surface(text: object | None) -> str:
    return " ".join(str(text or "").strip().split())


def infer_expected_kind(question: str) -> str:
    """Infer the original coarse answer type from a subquestion."""

    normalized = normalize_surface(question).lower()
    if normalized.startswith("who ") or any(
        cue in normalized
        for cue in (
            "director",
            "composer",
            "author",
            "writer",
            "performer",
            "singer",
            "spouse",
            "producer",
        )
    ):
        return "person"
    if (
        any(
            cue in normalized
            for cue in (
                "date of birth",
                "birth date",
                "birth year",
                "date of death",
                "death date",
                "death year",
                "release year",
                "year of release",
                "publication year",
                "year of publication",
                "air date",
                "airdate",
                "premiere year",
            )
        )
        or re.search(r"\bwhat year\b", normalized)
        or normalized.startswith("when ")
    ):
        return "date"
    if "nationality" in normalized or re.search(
        r"\bwhich country\b|\bcountry is\b|\bcountry was\b", normalized
    ):
        return "nationality"
    if normalized.startswith(("is ", "are ", "was ", "were ", "did ", "does ", "do ", "can ")):
        return "boolean"
    if (
        normalized.startswith("where ")
        or "place of birth" in normalized
        or "birthplace" in normalized
        or "place of death" in normalized
        or "where was" in normalized
        or "where is" in normalized
    ):
        return "location"
    return "other"


def looks_boolean(answer: object | None) -> bool:
    return normalize_surface(answer).lower() in {"yes", "no"}


def looks_date(answer: object | None) -> bool:
    value = normalize_surface(answer)
    if not value:
        return False
    return bool(
        re.fullmatch(r"\d{4}", value)
        or _DATE_TOKEN_RE.search(value)
        or _MONTH_TOKEN_RE.search(value)
    )


def looks_nationality_or_country(answer: object | None) -> bool:
    value = normalize_surface(answer).lower()
    if value.startswith("the "):
        value = value[4:]
    return bool(value) and value in (_NATIONALITY_HINTS | _COUNTRY_HINTS)


def looks_person(answer: object | None) -> bool:
    value = normalize_surface(answer)
    if (
        not value
        or looks_boolean(value)
        or looks_date(value)
        or looks_nationality_or_country(value)
    ):
        return False
    tokens = re.findall(r"[A-Za-z][A-Za-z'’.-]*", value)
    if not tokens or len(tokens) > 6:
        return False
    return sum(token[:1].isupper() for token in tokens) >= 1 and len("".join(tokens)) >= 3


def looks_location(answer: object | None) -> bool:
    value = normalize_surface(answer)
    if not value or looks_boolean(value) or looks_date(value):
        return False
    if looks_nationality_or_country(value) or "," in value:
        return True
    tokens = re.findall(r"[A-Za-z][A-Za-z'’.-]*", value)
    return bool(tokens) and len(tokens) <= 6 and any(token[:1].isupper() for token in tokens)


def is_low_information(answer: object | None, expected_kind: str = "other") -> bool:
    value = normalize_surface(answer).lower()
    return (
        value in _LOW_INFORMATION
        or (expected_kind != "boolean" and value in {"yes", "no"})
        or (expected_kind != "date" and bool(re.fullmatch(r"\d+", value)))
    )


def matches_expected_kind(answer: object | None, expected_kind: str) -> bool:
    if expected_kind not in _EXPECTED_KINDS:
        raise ValueError(f"unsupported expected kind: {expected_kind!r}")
    if expected_kind == "other":
        return True
    if is_low_information(answer, expected_kind):
        return False
    checks = {
        "boolean": looks_boolean,
        "date": looks_date,
        "nationality": looks_nationality_or_country,
        "person": looks_person,
        "location": looks_location,
    }
    return checks[expected_kind](answer)


@dataclass(frozen=True)
class AcceptanceDecision:
    accepted: bool
    reason: str
    old_type_valid: bool
    candidate_type_valid: bool
    old_low_information: bool
    candidate_low_information: bool


def classify_acceptance(
    old_answer: object | None,
    candidate: object | None,
    expected_kind: str,
) -> AcceptanceDecision:
    """Replay the submitted type/information acceptance decision."""

    old_valid = matches_expected_kind(old_answer, expected_kind)
    candidate_valid = matches_expected_kind(candidate, expected_kind)
    old_low = is_low_information(old_answer, expected_kind)
    candidate_low = is_low_information(candidate, expected_kind)

    if not normalize_surface(candidate):
        accepted, reason = False, "empty_candidate"
    elif candidate_valid and not old_valid:
        accepted, reason = True, "accept_type_recovery"
    elif candidate_valid and old_low and not candidate_low:
        accepted, reason = True, "accept_low_information_recovery"
    elif old_valid and not old_low:
        accepted, reason = False, "reject_original_already_type_valid_and_informative"
    elif not candidate_valid:
        accepted, reason = False, "reject_candidate_type_invalid"
    else:
        accepted, reason = False, "reject_other_no_recovery"

    return AcceptanceDecision(
        accepted=accepted,
        reason=reason,
        old_type_valid=old_valid,
        candidate_type_valid=candidate_valid,
        old_low_information=old_low,
        candidate_low_information=candidate_low,
    )


def normalize_qa_answer(answer: object | None) -> str:
    """Normalize an answer as in the relaxed-policy difference check."""

    value = str(answer or "").lower().translate(str.maketrans("", "", string.punctuation))
    return " ".join(re.sub(r"\b(a|an|the)\b", " ", value).split())


def accept_different_nonempty(
    old_answer: object | None,
    candidate: object | None,
    expected_kind: str | None = None,
) -> bool:
    """Relaxed ablation: accept every nonempty normalized different output."""

    del expected_kind
    normalized_candidate = normalize_qa_answer(candidate)
    return bool(normalized_candidate) and normalize_qa_answer(old_answer) != normalized_candidate
