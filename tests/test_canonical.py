from __future__ import annotations

import copy
import csv
import sys
import tempfile
import unittest
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY_ROOT / "src"))

from answer_revision_analysis.canonical import (
    TABLE_SPECS,
    ValidationError,
    build_csv_tables,
    load_config,
    validate_config,
)


class CanonicalArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.config = load_config(REPOSITORY_ROOT / "configs" / "submitted_main.json")

    def test_submitted_configuration_is_valid(self) -> None:
        result = validate_config(self.config)
        self.assertEqual(result["status"], "valid")
        self.assertEqual(result["rows"], 31)
        self.assertEqual(result["policy_questions"], 12166)

    def test_changed_headline_value_is_rejected(self) -> None:
        changed = copy.deepcopy(self.config)
        changed["tables"]["table_2"]["rows"][0]["f1"] = 99.0
        with self.assertRaises(ValidationError):
            validate_config(changed)

    def test_inconsistent_outcome_counts_are_rejected(self) -> None:
        changed = copy.deepcopy(self.config)
        changed["answer_intervention"]["rows"][0]["f1_unchanged"] -= 1
        with self.assertRaises(ValidationError):
            validate_config(changed)

    def test_all_csv_tables_are_built_with_stable_headers(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            written = build_csv_tables(self.config, directory)
            self.assertEqual(len(written), 5)
            self.assertEqual(
                {path.name for path in written},
                {spec["filename"] for spec in TABLE_SPECS.values()},
            )
            for section_name, spec in TABLE_SPECS.items():
                path = Path(directory) / spec["filename"]
                with path.open(encoding="utf-8", newline="") as stream:
                    reader = csv.DictReader(stream)
                    rows = list(reader)
                expected_rows = (
                    self.config["answer_intervention"]["rows"]
                    if section_name == "answer_intervention"
                    else self.config["tables"][section_name]["rows"]
                )
                self.assertEqual(len(rows), len(expected_rows))
                self.assertEqual(reader.fieldnames[: len(spec["fields"])], list(spec["fields"]))


if __name__ == "__main__":
    unittest.main()
