from __future__ import annotations

import sys
import unittest
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from answer_revision_analysis.summarize import (
    paired_bootstrap_interval,
    summarize_forced_actions,
    summarize_policy_questions,
)


class SummarizationTests(unittest.TestCase):
    def test_forced_action_aggregation(self) -> None:
        rows = [
            {
                "qid": "q1",
                "original_answer": "1999",
                "policy_eligible": False,
                "original_match": False,
                "same_docs_candidate": "2000",
                "same_docs_adopted": False,
                "same_docs_match": True,
                "reretrieve_candidate": "1998",
                "reretrieve_adopted": True,
                "reretrieve_match": False,
            },
            {
                "qid": "q2",
                "original_answer": "unknown",
                "policy_eligible": True,
                "original_match": False,
                "same_docs_candidate": "2000",
                "same_docs_adopted": True,
                "same_docs_match": True,
                "reretrieve_candidate": "unknown",
                "reretrieve_adopted": False,
                "reretrieve_match": False,
            },
        ]
        result = summarize_forced_actions(rows)
        self.assertEqual(result["states"], 2)
        self.assertEqual(result["questions"], 2)
        self.assertEqual(result["policy_eligible_states"], 1)
        self.assertEqual(
            result["by_action"]["same_docs"]["calendar_transitions"][
                "nonmatch->match"
            ],
            {"count": 2, "adopted": 1},
        )
        self.assertEqual(
            result["by_action"]["reretrieve"]["eligible"]["same_candidate"], 1
        )

    def test_missing_action_match_is_rejected(self) -> None:
        row = {
            "qid": "q1",
            "original_answer": "1999",
            "policy_eligible": False,
            "original_match": False,
            "same_docs_candidate": "2000",
            "same_docs_adopted": False,
            "reretrieve_candidate": "2000",
            "reretrieve_adopted": False,
            "reretrieve_match": True,
        }
        with self.assertRaises(ValueError):
            summarize_forced_actions([row])

    def test_policy_aggregation(self) -> None:
        rows = [
            {"policy": "KEEP", "qid": "q1", "em": 1.0, "f1": 1.0, "replacements": 0},
            {"policy": "KEEP", "qid": "q2", "em": 0.0, "f1": 0.5, "replacements": 0},
            {"policy": "Gate", "qid": "q1", "em": 0.0, "f1": 0.4, "replacements": 1},
        ]
        result = {row["policy"]: row for row in summarize_policy_questions(rows)}
        self.assertEqual(result["KEEP"]["em"], 50.0)
        self.assertEqual(result["KEEP"]["f1"], 75.0)
        self.assertEqual(result["Gate"]["replacements"], 1)

    def test_duplicate_policy_question_is_rejected(self) -> None:
        row = {"policy": "KEEP", "qid": "q1", "em": 1.0, "f1": 1.0, "replacements": 0}
        with self.assertRaises(ValueError):
            summarize_policy_questions([row, row])

    def test_bootstrap_is_deterministic_and_paired(self) -> None:
        treatment = [1.0, 0.0, 1.0, 0.5]
        control = [0.5, 0.0, 0.5, 0.5]
        first = paired_bootstrap_interval(treatment, control, samples=200, seed=7)
        second = paired_bootstrap_interval(treatment, control, samples=200, seed=7)
        self.assertEqual(first, second)
        self.assertLessEqual(first[0], 0.25)
        self.assertGreaterEqual(first[1], 0.25)


if __name__ == "__main__":
    unittest.main()
