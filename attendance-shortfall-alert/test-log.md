# Test Log

**Run date:** 2026-12-07  
**Command:** `python -m unittest discover -s tests -v`  
**Result:** PASS — 13 tests, 0 failures, 0 errors.

## Unit test results

```text
test_attended_cannot_exceed_held ... ok
test_empty_csv_data_is_rejected ... ok
test_exactly_75_percent_is_not_low_attendance ... ok
test_invalid_columns_are_rejected ... ok
test_recoverability_and_non_recoverability ... ok
test_zero_held_is_zero_percent_and_recoverable ... ok
test_exactly_75_percent_needs_no_additional_classes ... ok
test_hand_calculated_recovery_from_half_attendance ... ok
test_invalid_counts_raise_error ... ok
test_rounds_up_to_whole_class ... ok
test_shortfall_requires_four_classes_when_counts_grow ... ok
test_very_low_attendance_formula ... ok
test_zero_held_has_zero_classes_needed ... ok

Ran 13 tests
OK
```

Additional verification:

- Both sample CSV files load and validate successfully: **100 records**, **100 unique students**, **5 sections**, no validation errors.
- Python compilation (`python -m compileall -q app.py attendance_logic.py tests`) passed.
- Streamlit `AppTest` smoke test rendered the dashboard with sample data, reported all four summary metrics, and had **0 app exceptions**.
