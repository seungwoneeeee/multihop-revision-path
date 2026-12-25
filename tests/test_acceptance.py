from __future__ import annotations

import sys
import unittest
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from answer_revision_analysis.acceptance import (
    accept_different_nonempty,
    classify_acceptance,
    infer_expected_kind,
    matches_expected_kind,
)


class AcceptanceTests(unittest.TestCase):
    def test_expected_kind_inference(self) -> None:
        examples = {
            "Who directed the film?": "person",
            "When was the film released?": "date",
            "Which country is the city in?": "nationality",
            "Did the event happen?": "boolean",
            "Where was the person born?": "location",
            "What is its title?": "other",
        }
        for question, expected in examples.items():
            with self.subTest(question=question):
                self.assertEqual(infer_expected_kind(question), expected)

    def test_type_valid_swap_is_blocked(self) -> None:
        decision = classify_acceptance("John Smith", "Jane Brown", "person")
        self.assertFalse(decision.accepted)
        self.assertEqual(
            decision.reason, "reject_original_already_type_valid_and_informative"
        )

    def test_type_recovery_is_accepted(self) -> None:
        decision = classify_acceptance("unknown", "Jane Brown", "person")
        self.assertTrue(decision.accepted)
        self.assertEqual(decision.reason, "accept_type_recovery")

    def test_low_information_recovery_for_other_type(self) -> None:
        decision = classify_acceptance("unknown", "A specific title", "other")
        self.assertTrue(decision.accepted)
        self.assertEqual(decision.reason, "accept_low_information_recovery")

    def test_empty_and_invalid_candidate_are_rejected(self) -> None:
        self.assertEqual(
            classify_acceptance("unknown", "", "person").reason, "empty_candidate"
        )
        self.assertEqual(
            classify_acceptance("unknown", "yes", "person").reason,
            "reject_candidate_type_invalid",
        )

    def test_coarse_type_checks(self) -> None:
        self.assertTrue(matches_expected_kind("25 March 2017", "date"))
        self.assertTrue(matches_expected_kind("Canada", "nationality"))
        self.assertTrue(matches_expected_kind("Paris, France", "location"))
        self.assertFalse(matches_expected_kind("yes", "person"))

    def test_relaxed_policy_uses_normalized_difference(self) -> None:
        self.assertFalse(accept_different_nonempty("The United States", "united states."))
        self.assertFalse(accept_different_nonempty("1999", "..."))
        self.assertTrue(accept_different_nonempty("1999", "2000"))

    def test_unknown_expected_kind_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            matches_expected_kind("answer", "organization")


if __name__ == "__main__":
    unittest.main()
