"""Aggregation helpers for saved intermediate-revision records.

The functions in this module are deliberately model-free. They operate on
already saved predictions or complete-case state records and make no network,
retrieval, or inference calls.
"""

from __future__ import annotations

import math
import random
import statistics
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from .acceptance import normalize_qa_answer


ACTIONS = ("same_docs", "reretrieve")
TRANSITIONS = (
    "nonmatch->nonmatch",
    "nonmatch->match",
    "match->nonmatch",
    "match->match",
)


def transition_label(original_match: bool, candidate_match: bool) -> str:
    """Return the paper's original-to-candidate transition label."""

    return (
        ("match" if original_match else "nonmatch")
        + "->"
        + ("match" if candidate_match else "nonmatch")
    )


def _required(row: Mapping[str, Any], key: str) -> Any:
    if key not in row:
        raise ValueError(f"missing required field {key!r}")
    return row[key]


def _strict_bool(value: Any, field: str) -> bool:
    if not isinstance(value, bool):
        raise ValueError(f"{field!r} must be a boolean")
    return value


def summarize_forced_actions(
    rows: Iterable[Mapping[str, Any]],
) -> dict[str, Any]:
    """Summarize matched forced-action state records.

    Each row must contain ``qid``, ``original_answer``, ``policy_eligible`` and,
    for both ``same_docs`` and ``reretrieve``, ``<action>_candidate`` and
    ``<action>_adopted``. Calendar-complete rows additionally contain
    ``original_match`` and ``<action>_match``. Rows without those match fields
    contribute to candidate/adoption counts but not calendar transitions.
    """

    materialized = list(rows)
    question_ids: set[str] = set()
    eligible_states = 0
    date_states = 0
    by_action: dict[str, Counter[str]] = {action: Counter() for action in ACTIONS}

    for row_index, row in enumerate(materialized):
        qid = str(_required(row, "qid"))
        question_ids.add(qid)
        old_answer = _required(row, "original_answer")
        eligible = _strict_bool(_required(row, "policy_eligible"), "policy_eligible")
        eligible_states += int(eligible)

        has_calendar = "original_match" in row
        if has_calendar:
            original_match = _strict_bool(row["original_match"], "original_match")
            date_states += 1

        for action in ACTIONS:
            candidate = _required(row, f"{action}_candidate")
            adopted = _strict_bool(
                _required(row, f"{action}_adopted"), f"{action}_adopted"
            )
            counts = by_action[action]
            counts["states"] += 1
            counts["adopted"] += int(adopted)

            differs = normalize_qa_answer(old_answer) != normalize_qa_answer(candidate)
            if eligible:
                counts["eligible_states"] += 1
                if differs:
                    counts["eligible_different"] += 1
                    counts[
                        "eligible_different_adopted"
                        if adopted
                        else "eligible_different_not_adopted"
                    ] += 1
                else:
                    counts["eligible_same"] += 1

            if has_calendar:
                match_key = f"{action}_match"
                if match_key not in row:
                    raise ValueError(
                        f"row {row_index} has original_match but lacks {match_key!r}"
                    )
                candidate_match = _strict_bool(row[match_key], match_key)
                transition = transition_label(original_match, candidate_match)
                counts[f"calendar_{transition}"] += 1
                counts[f"calendar_{transition}_adopted"] += int(adopted)

    result: dict[str, Any] = {
        "states": len(materialized),
        "questions": len(question_ids),
        "policy_eligible_states": eligible_states,
        "calendar_evaluable_states": date_states,
        "by_action": {},
    }
    for action in ACTIONS:
        counts = by_action[action]
        result["by_action"][action] = {
            "states": counts["states"],
            "adopted": counts["adopted"],
            "eligible": {
                "states": counts["eligible_states"],
                "same_candidate": counts["eligible_same"],
                "different_not_adopted": counts["eligible_different_not_adopted"],
                "different_adopted": counts["eligible_different_adopted"],
            },
            "calendar_transitions": {
                transition: {
                    "count": counts[f"calendar_{transition}"],
                    "adopted": counts[f"calendar_{transition}_adopted"],
                }
                for transition in TRANSITIONS
            },
        }
    return result


def summarize_policy_questions(
    rows: Iterable[Mapping[str, Any]],
    *,
    values_are_points: bool = False,
) -> list[dict[str, Any]]:
    """Aggregate question-level EM/F1 and intermediate replacements by policy.

    Input EM/F1 values are expected in the interval [0, 1] unless
    ``values_are_points=True``. Duplicate ``(policy, qid)`` records are rejected.
    """

    grouped: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    seen: set[tuple[str, str]] = set()
    for row in rows:
        policy = str(_required(row, "policy"))
        qid = str(_required(row, "qid"))
        identity = (policy, qid)
        if identity in seen:
            raise ValueError(f"duplicate policy/question record: {identity!r}")
        seen.add(identity)
        for metric in ("em", "f1"):
            value = float(_required(row, metric))
            upper = 100.0 if values_are_points else 1.0
            if not math.isfinite(value) or not 0.0 <= value <= upper:
                raise ValueError(f"{metric!r} must be finite and in [0, {upper:g}]")
        replacements = _required(row, "replacements")
        if not isinstance(replacements, int) or replacements < 0:
            raise ValueError("'replacements' must be a nonnegative integer")
        grouped[policy].append(row)

    multiplier = 1.0 if values_are_points else 100.0
    return [
        {
            "policy": policy,
            "questions": len(policy_rows),
            "replacements": sum(int(row["replacements"]) for row in policy_rows),
            "em": multiplier
            * statistics.fmean(float(row["em"]) for row in policy_rows),
            "f1": multiplier
            * statistics.fmean(float(row["f1"]) for row in policy_rows),
        }
        for policy, policy_rows in grouped.items()
    ]


def paired_bootstrap_interval(
    treatment: Sequence[float],
    control: Sequence[float],
    *,
    samples: int = 2_000,
    seed: int = 2026,
    confidence: float = 0.95,
) -> tuple[float, float]:
    """Return a deterministic paired percentile-bootstrap interval.

    Values may be proportions or points, but both sequences must use one unit.
    Resampling is over paired questions, never over intermediate states/actions.
    """

    if len(treatment) != len(control) or not treatment:
        raise ValueError("treatment and control must be nonempty and equally sized")
    if samples < 2:
        raise ValueError("samples must be at least 2")
    if not 0.0 < confidence < 1.0:
        raise ValueError("confidence must be in (0, 1)")

    deltas = [float(t) - float(c) for t, c in zip(treatment, control)]
    if not all(math.isfinite(value) for value in deltas):
        raise ValueError("all paired values must be finite")
    rng = random.Random(seed)
    size = len(deltas)
    means = sorted(
        statistics.fmean(deltas[rng.randrange(size)] for _ in range(size))
        for _ in range(samples)
    )
    tail = (1.0 - confidence) / 2.0

    def percentile(probability: float) -> float:
        position = probability * (samples - 1)
        lower = math.floor(position)
        upper = math.ceil(position)
        if lower == upper:
            return means[lower]
        fraction = position - lower
        return means[lower] * (1.0 - fraction) + means[upper] * fraction

    return percentile(tail), percentile(1.0 - tail)
