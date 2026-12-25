from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from answer_revision_analysis.official_relations import align_question, normalize_text


class OfficialRelationTests(unittest.TestCase):
    def test_exact_subject_relation_match(self) -> None:
        triples = [
            ["Alice", "date of birth", "11 February 1860"],
            ["Alice", "date of death", "12 March 1930"],
        ]
        birth = align_question("What is the birth year of Alice?", triples)
        death = align_question("When did Alice die?", triples)
        self.assertEqual(birth["status"], "matched")
        self.assertEqual(birth["target"], "1860")
        self.assertEqual(birth["raw_target"], "11 February 1860")
        self.assertEqual(death["target"], "12 March 1930")
        self.assertEqual(death["granularity"], "full")

    def test_input_is_not_mutated(self) -> None:
        triples = [["Movie", "publication date", "January 13, 2017"]]
        original = copy.deepcopy(triples)
        result = align_question("In which year was Movie released?", triples)
        self.assertEqual(result["target"], "2017")
        self.assertEqual(triples, original)

    def test_duplicate_equivalent_objects_are_allowed(self) -> None:
        triples = [
            ["Movie", "publication date", "2017"],
            ["MOVIE", "PUBLICATION DATE", "２０１７"],
        ]
        result = align_question("What is the release year of Movie?", triples)
        self.assertEqual(result["status"], "matched")
        self.assertEqual(result["target"], "2017")

    def test_distinct_objects_are_excluded_even_if_year_is_same(self) -> None:
        triples = [
            ["Alice", "date of birth", "1 January 1900"],
            ["Alice", "date of birth", "2 January 1900"],
        ]
        result = align_question("What is the birth year of Alice?", triples)
        self.assertEqual(result["status"], "excluded")
        self.assertEqual(result["reason"], "multiple_official_objects")

    def test_aliases_and_partial_subjects_are_not_inferred(self) -> None:
        result = align_question(
            "When was Prince John born?",
            [["Prince Ioann", "date of birth", "1900"]],
        )
        self.assertEqual(result["reason"], "subject_relation_not_matched")

    def test_unsupported_question_and_ambiguous_year_are_excluded(self) -> None:
        triples = [["Movie", "publication date", "2016-2017"]]
        self.assertEqual(
            align_question("Was Movie released in 2017?", triples)["reason"],
            "unsupported_question_template",
        )
        self.assertEqual(
            align_question("What is the release year of Movie?", triples)["reason"],
            "unsupported_or_ambiguous_year_target",
        )

    def test_malformed_triple_is_excluded(self) -> None:
        result = align_question("When was Alice born?", [["Alice", "date of birth"]])
        self.assertEqual(result["reason"], "malformed_official_triple")

    def test_normalization_is_conservative(self) -> None:
        self.assertEqual(normalize_text(" Ａlice—Smith. "), "alice smith")
        self.assertNotEqual(normalize_text("Étaix"), normalize_text("Etaix"))


if __name__ == "__main__":
    unittest.main()
