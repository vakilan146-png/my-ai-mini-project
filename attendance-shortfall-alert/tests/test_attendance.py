import sys
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from attendance_logic import (  # noqa: E402
    calculate_attendance,
    classes_needed,
    validate_attendance,
)


class ClassesNeededTests(unittest.TestCase):
    def test_exactly_75_percent_needs_no_additional_classes(self):
        self.assertEqual(classes_needed(20, 15), 0)

    def test_shortfall_requires_four_classes_when_counts_grow(self):
        self.assertEqual(classes_needed(20, 14), 4)

    def test_hand_calculated_recovery_from_half_attendance(self):
        self.assertEqual(classes_needed(20, 10), 20)

    def test_rounds_up_to_whole_class(self):
        self.assertEqual(classes_needed(21, 15), 3)

    def test_zero_held_has_zero_classes_needed(self):
        self.assertEqual(classes_needed(0, 0), 0)

    def test_very_low_attendance_formula(self):
        self.assertEqual(classes_needed(40, 20), 40)

    def test_invalid_counts_raise_error(self):
        with self.assertRaises(ValueError):
            classes_needed(5, 6)


class AttendanceDataTests(unittest.TestCase):
    def test_recoverability_and_non_recoverability(self):
        data = pd.DataFrame(
            [
                ["s1", "A", "Math", 20, 14, 6],
                ["s2", "A", "Math", 20, 14, 3],
            ],
            columns=[
                "student_id", "section", "subject", "classes_held",
                "classes_attended", "remaining_classes",
            ],
        )
        result = calculate_attendance(data)
        self.assertEqual(result["status"].tolist(), ["Recoverable", "Non-recoverable"])
        self.assertEqual(result["classes_needed"].tolist(), [4, 4])

    def test_zero_held_is_zero_percent_and_recoverable(self):
        data = pd.DataFrame(
            [["s1", "A", "Math", 0, 0, 10]],
            columns=[
                "student_id", "section", "subject", "classes_held",
                "classes_attended", "remaining_classes",
            ],
        )
        result = calculate_attendance(data).iloc[0]
        self.assertEqual(result["attendance_percentage"], 0)
        self.assertEqual(result["status"], "Recoverable")

    def test_exactly_75_percent_is_not_low_attendance(self):
        data = pd.DataFrame(
            [["s1", "A", "Math", 20, 15, 5]],
            columns=[
                "student_id", "section", "subject", "classes_held",
                "classes_attended", "remaining_classes",
            ],
        )
        result = calculate_attendance(data).iloc[0]
        self.assertFalse(result["low_attendance"])
        self.assertEqual(result["classes_needed"], 0)

    def test_empty_csv_data_is_rejected(self):
        data = pd.DataFrame(columns=[
            "student_id", "section", "subject", "classes_held",
            "classes_attended", "remaining_classes",
        ])
        self.assertTrue(any("no student records" in issue for issue in validate_attendance(data)))

    def test_invalid_columns_are_rejected(self):
        data = pd.DataFrame({"student_id": ["s1"], "classes_attended": [3]})
        issues = validate_attendance(data)
        self.assertTrue(any("Missing required columns" in issue for issue in issues))

    def test_attended_cannot_exceed_held(self):
        data = pd.DataFrame(
            [["s1", "A", "Math", 2, 3, 1]],
            columns=[
                "student_id", "section", "subject", "classes_held",
                "classes_attended", "remaining_classes",
            ],
        )
        self.assertTrue(any("cannot exceed" in issue for issue in validate_attendance(data)))


if __name__ == "__main__":
    unittest.main(verbosity=2)
