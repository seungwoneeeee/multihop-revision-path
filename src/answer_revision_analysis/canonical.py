"""Schema checks and deterministic CSV generation for submitted aggregates."""

from __future__ import annotations

import csv
import json
import math
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any


class ValidationError(ValueError):
    """Raised when aggregate data no longer matches the submitted artifact."""


TABLE_SPECS: dict[str, dict[str, Any]] = {
    "table_1": {
        "filename": "table_1_forced_actions.csv",
        "fields": (
            "section",
            "transition",
            "n",
            "same_docs_count",
            "same_docs_adopted",
            "reretrieve_count",
            "reretrieve_adopted",
        ),
    },
    "table_2": {
        "filename": "table_2_policy_comparison.csv",
        "fields": ("policy", "replacements", "em", "f1"),
    },
    "table_3": {
        "filename": "table_3_generator_comparison.csv",
        "fields": (
            "metric",
            "base_count",
            "base_percent",
            "repair_count",
            "repair_percent",
            "n",
        ),
    },
    "table_4": {
        "filename": "table_4_evidence_control.csv",
        "fields": (
            "document_condition",
            "same_docs_count",
            "same_docs_percent",
            "reretrieve_count",
            "reretrieve_percent",
            "n",
        ),
    },
    "answer_intervention": {
        "filename": "answer_intervention.csv",
        "fields": (
            "cohort",
            "action",
            "condition",
            "f1_delta_points",
            "n_states",
            "n_questions",
        ),
    },
}


_EXPECTED_TABLES: dict[str, tuple[dict[str, Any], ...]] = {
    "table_1": (
        {
            "section": "replacement_eligible",
            "transition": "same_as_original",
            "n": 1345,
            "same_docs_count": 1088,
            "same_docs_adopted": 0,
            "reretrieve_count": 925,
            "reretrieve_adopted": 0,
        },
        {
            "section": "replacement_eligible",
            "transition": "different_rejected",
            "n": 1345,
            "same_docs_count": 65,
            "same_docs_adopted": 0,
            "reretrieve_count": 119,
            "reretrieve_adopted": 0,
        },
        {
            "section": "replacement_eligible",
            "transition": "different_adopted",
            "n": 1345,
            "same_docs_count": 192,
            "same_docs_adopted": 192,
            "reretrieve_count": 301,
            "reretrieve_adopted": 301,
        },
        {
            "section": "official_date_or_year",
            "transition": "incorrect_to_correct",
            "n": 1338,
            "same_docs_count": 30,
            "same_docs_adopted": 0,
            "reretrieve_count": 37,
            "reretrieve_adopted": 0,
        },
        {
            "section": "official_date_or_year",
            "transition": "incorrect_to_incorrect",
            "n": 1338,
            "same_docs_count": 1308,
            "same_docs_adopted": 1,
            "reretrieve_count": 1301,
            "reretrieve_adopted": 1,
        },
        {
            "section": "official_date_or_year",
            "transition": "correct_to_incorrect",
            "n": 3011,
            "same_docs_count": 72,
            "same_docs_adopted": 0,
            "reretrieve_count": 136,
            "reretrieve_adopted": 0,
        },
        {
            "section": "official_date_or_year",
            "transition": "correct_to_correct",
            "n": 3011,
            "same_docs_count": 2939,
            "same_docs_adopted": 0,
            "reretrieve_count": 2875,
            "reretrieve_adopted": 0,
        },
    ),
    "table_2": (
        {"policy": "KEEP", "replacements": 0, "em": 49.05, "f1": 54.33},
        {"policy": "Gate+rule", "replacements": 94, "em": 48.98, "f1": 54.27},
        {"policy": "Gate+relaxed", "replacements": 581, "em": 48.58, "f1": 53.88},
    ),
    "table_3": (
        {
            "metric": "repair_reference_recovery",
            "base_count": 68,
            "base_percent": 70.83,
            "repair_count": 87,
            "repair_percent": 90.63,
            "n": 96,
        },
        {
            "metric": "preserve_original_answer",
            "base_count": 79,
            "base_percent": 82.29,
            "repair_count": 96,
            "repair_percent": 100.0,
            "n": 96,
        },
        {
            "metric": "target_evidence_removed_preserve_original",
            "base_count": 84,
            "base_percent": 87.5,
            "repair_count": 95,
            "repair_percent": 98.96,
            "n": 96,
        },
    ),
    "table_4": (
        {
            "document_condition": "retrieved_documents",
            "same_docs_count": 15,
            "same_docs_percent": 3.48,
            "reretrieve_count": 11,
            "reretrieve_percent": 2.55,
            "n": 431,
        },
        {
            "document_condition": "first_document_replaced_with_official_evidence",
            "same_docs_count": 416,
            "same_docs_percent": 96.52,
            "reretrieve_count": 418,
            "reretrieve_percent": 96.98,
            "n": 431,
        },
    ),
}


_EXPECTED_EXPERIMENT = {
    "policy_evaluation_questions": 12166,
    "baseline_intermediate_states": 32591,
    "paired_forced_action_states": 20962,
    "replacement_eligible_states": 1345,
    "calendar_relation_states": 4530,
    "calendar_evaluable_states": 4349,
    "calendar_evaluable_questions": 2480,
    "calendar_excluded_states": 181,
    "calendar_original_incorrect_states": 1338,
    "calendar_original_correct_states": 3011,
}


def _fail(message: str) -> None:
    raise ValidationError(message)


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _same_value(actual: Any, expected: Any) -> bool:
    if _is_number(actual) and _is_number(expected):
        return math.isclose(float(actual), float(expected), rel_tol=0.0, abs_tol=1e-12)
    return actual == expected


def _require_mapping(value: Any, label: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        _fail(f"{label} must be an object")
    return value


def _require_rows(value: Any, label: str) -> list[Mapping[str, Any]]:
    if not isinstance(value, list) or any(not isinstance(row, Mapping) for row in value):
        _fail(f"{label} must be an array of objects")
    return value


def _extract_sections(config: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    tables = _require_mapping(config.get("tables"), "tables")
    expected_names = {"table_1", "table_2", "table_3", "table_4"}
    if set(tables) != expected_names:
        _fail(f"tables must contain exactly {sorted(expected_names)!r}")
    sections = {name: _require_mapping(tables[name], f"tables.{name}") for name in expected_names}
    sections["answer_intervention"] = _require_mapping(
        config.get("answer_intervention"), "answer_intervention"
    )
    return sections


def _validate_section_schema(name: str, section: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    spec = TABLE_SPECS[name]
    if section.get("filename") != spec["filename"]:
        _fail(f"{name}.filename must be {spec['filename']!r}")
    rows = _require_rows(section.get("rows"), f"{name}.rows")
    for index, row in enumerate(rows):
        missing = set(spec["fields"]) - set(row)
        if missing:
            _fail(f"{name}.rows[{index}] lacks fields {sorted(missing)!r}")
    return rows


def _validate_exact_tables(sections: Mapping[str, Mapping[str, Any]]) -> None:
    for name, expected_rows in _EXPECTED_TABLES.items():
        actual_rows = sections[name]["rows"]
        if len(actual_rows) != len(expected_rows):
            _fail(f"{name} must contain {len(expected_rows)} submitted rows")
        for index, (actual, expected) in enumerate(zip(actual_rows, expected_rows)):
            for field, expected_value in expected.items():
                if not _same_value(actual.get(field), expected_value):
                    _fail(
                        f"{name}.rows[{index}].{field}={actual.get(field)!r}; "
                        f"submitted value is {expected_value!r}"
                    )


def _validate_percentages(sections: Mapping[str, Mapping[str, Any]]) -> None:
    checks = (
        ("table_3", "base_count", "base_percent"),
        ("table_3", "repair_count", "repair_percent"),
        ("table_4", "same_docs_count", "same_docs_percent"),
        ("table_4", "reretrieve_count", "reretrieve_percent"),
    )
    for table_name, count_field, percent_field in checks:
        for index, row in enumerate(sections[table_name]["rows"]):
            expected = 100.0 * row[count_field] / row["n"]
            if not math.isclose(row[percent_field], expected, rel_tol=0.0, abs_tol=0.0051):
                _fail(
                    f"{table_name}.rows[{index}].{percent_field} is inconsistent "
                    f"with {count_field}/n"
                )


def _validate_intervention(section: Mapping[str, Any]) -> None:
    rows = section["rows"]
    if len(rows) != 16:
        _fail("answer_intervention must contain the 16 submitted aggregate rows")
    required_details = {
        "em_delta_points",
        "f1_improved",
        "f1_unchanged",
        "f1_worsened",
        "f1_bootstrap_low",
        "f1_bootstrap_high",
    }
    identities: dict[tuple[str, str, str], Mapping[str, Any]] = {}
    for index, row in enumerate(rows):
        missing = required_details - set(row)
        if missing:
            _fail(f"answer_intervention.rows[{index}] lacks {sorted(missing)!r}")
        identity = (str(row["cohort"]), str(row["action"]), str(row["condition"]))
        if identity in identities:
            _fail(f"duplicate answer-intervention row {identity!r}")
        identities[identity] = row
        outcomes = row["f1_improved"] + row["f1_unchanged"] + row["f1_worsened"]
        if outcomes != row["n_states"]:
            _fail(f"answer_intervention.rows[{index}] outcome counts do not sum to n_states")
        if row["n_questions"] > row["n_states"] or row["n_questions"] <= 0:
            _fail(f"answer_intervention.rows[{index}] has invalid denominators")
        if row["f1_bootstrap_low"] > row["f1_bootstrap_high"]:
            _fail(f"answer_intervention.rows[{index}] has a reversed bootstrap interval")

    highlighted = {
        ("original_incorrect", "SAME_DOCS", "stored_candidate"): (-0.5492, 424, 350),
        ("original_incorrect", "SAME_DOCS", "official_value"): (15.6761, 424, 350),
        ("original_incorrect", "RERETRIEVE", "stored_candidate"): (-0.7469, 424, 350),
        ("original_incorrect", "RERETRIEVE", "official_value"): (15.7469, 424, 350),
    }
    for identity, expected in highlighted.items():
        row = identities.get(identity)
        if row is None:
            _fail(f"missing submitted answer-intervention row {identity!r}")
        actual = (row["f1_delta_points"], row["n_states"], row["n_questions"])
        if any(not _same_value(a, e) for a, e in zip(actual, expected)):
            _fail(f"answer-intervention row {identity!r} does not match submitted values")

    correction_outcomes = {
        ("correction_candidate", "SAME_DOCS", "stored_candidate"): (15, 5, 9, 1),
        ("correction_candidate", "RERETRIEVE", "stored_candidate"): (13, 4, 8, 1),
    }
    for identity, expected in correction_outcomes.items():
        row = identities.get(identity)
        if row is None:
            _fail(f"missing submitted correction-candidate row {identity!r}")
        actual = (
            row["n_states"],
            row["f1_improved"],
            row["f1_unchanged"],
            row["f1_worsened"],
        )
        if actual != expected:
            _fail(f"correction-candidate row {identity!r} does not match submitted outcomes")


def validate_config(config: Mapping[str, Any]) -> dict[str, Any]:
    """Validate schema, arithmetic invariants, and submitted headline values."""

    if not isinstance(config, Mapping):
        _fail("configuration root must be an object")
    sections = _extract_sections(config)
    for name, section in sections.items():
        _validate_section_schema(name, section)

    experiment = _require_mapping(config.get("experiment"), "experiment")
    for field, expected in _EXPECTED_EXPERIMENT.items():
        if experiment.get(field) != expected:
            _fail(f"experiment.{field} must equal the submitted value {expected}")
    if (
        experiment.get("official_dev_questions")
        - experiment.get("excluded_questions", {}).get("previously_reviewed", -1)
        - experiment.get("excluded_questions", {}).get("technical_checks", -1)
        != experiment["policy_evaluation_questions"]
    ):
        _fail("official dev and exclusion counts do not reproduce the policy denominator")
    if (
        experiment["calendar_original_incorrect_states"]
        + experiment["calendar_original_correct_states"]
        != experiment["calendar_evaluable_states"]
    ):
        _fail("calendar correct/incorrect counts do not reproduce the evaluable denominator")
    if (
        experiment["calendar_evaluable_states"] + experiment["calendar_excluded_states"]
        != experiment["calendar_relation_states"]
    ):
        _fail("calendar evaluable/excluded counts do not reproduce the relation denominator")

    _validate_exact_tables(sections)
    _validate_percentages(sections)
    _validate_intervention(sections["answer_intervention"])

    return {
        "status": "valid",
        "sections": len(sections),
        "rows": sum(len(section["rows"]) for section in sections.values()),
        "policy_questions": experiment["policy_evaluation_questions"],
        "calendar_states": experiment["calendar_evaluable_states"],
    }


def load_config(path: str | Path) -> dict[str, Any]:
    """Load a UTF-8 JSON configuration and reject invalid top-level values."""

    config_path = Path(path)
    try:
        value = json.loads(config_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValidationError(f"could not read {config_path}: {error}") from error
    if not isinstance(value, dict):
        raise ValidationError("configuration root must be an object")
    return value


def _fieldnames(rows: Sequence[Mapping[str, Any]], required: Sequence[str]) -> list[str]:
    names = list(required)
    seen = set(names)
    for row in rows:
        for field in row:
            if field not in seen:
                names.append(field)
                seen.add(field)
    return names


def build_csv_tables(
    config: Mapping[str, Any],
    output_directory: str | Path,
) -> list[Path]:
    """Validate the canonical config and deterministically rewrite five CSVs."""

    validate_config(config)
    sections = _extract_sections(config)
    output = Path(output_directory)
    output.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []

    for name in ("table_1", "table_2", "table_3", "table_4", "answer_intervention"):
        spec = TABLE_SPECS[name]
        section = sections[name]
        rows = section["rows"]
        destination = output / spec["filename"]
        temporary = destination.with_name(f".{destination.name}.tmp")
        try:
            with temporary.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(
                    stream,
                    fieldnames=_fieldnames(rows, spec["fields"]),
                    extrasaction="raise",
                    lineterminator="\n",
                )
                writer.writeheader()
                writer.writerows(rows)
            temporary.replace(destination)
        finally:
            if temporary.exists():
                temporary.unlink()
        written.append(destination)
    return written
