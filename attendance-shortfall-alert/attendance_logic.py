"""Attendance validation and calculations, independent of the Streamlit UI."""

from __future__ import annotations

import math
from typing import Iterable

import pandas as pd

REQUIRED_COLUMNS = (
    "student_id",
    "section",
    "subject",
    "classes_held",
    "classes_attended",
    "remaining_classes",
)
ATTENDANCE_THRESHOLD = 75.0


def validate_attendance(data: pd.DataFrame) -> list[str]:
    """Return all user-correctable issues found in an attendance data frame."""
    issues: list[str] = []
    if data.empty:
        issues.append("The CSV contains no student records.")

    missing = [column for column in REQUIRED_COLUMNS if column not in data.columns]
    if missing:
        issues.append("Missing required columns: " + ", ".join(missing) + ".")
        return issues

    if data[list(REQUIRED_COLUMNS)].isna().any().any():
        issues.append("Required columns cannot contain blank values.")

    for column in ("student_id", "section", "subject"):
        if data[column].astype("string").str.strip().eq("").any():
            issues.append(f"{column} cannot contain blank values.")

    numeric_columns = ("classes_held", "classes_attended", "remaining_classes")
    for column in numeric_columns:
        numeric = pd.to_numeric(data[column], errors="coerce")
        if numeric.isna().any():
            issues.append(f"{column} must contain whole numbers.")
        elif (numeric < 0).any() or (numeric % 1 != 0).any():
            issues.append(f"{column} must contain non-negative whole numbers.")

    if not any("must contain whole numbers" in issue for issue in issues):
        held = pd.to_numeric(data["classes_held"], errors="coerce")
        attended = pd.to_numeric(data["classes_attended"], errors="coerce")
        if (attended > held).any():
            issues.append("classes_attended cannot exceed classes_held.")

    return issues


def classes_needed(classes_held: int, classes_attended: int) -> int:
    """Minimum future classes to attend to reach 75%, counting each as held."""
    if classes_held < 0 or classes_attended < 0 or classes_attended > classes_held:
        raise ValueError("Attendance counts must satisfy 0 <= attended <= held.")
    shortfall = ATTENDANCE_THRESHOLD / 100 * classes_held - classes_attended
    return max(0, math.ceil(shortfall / (1 - ATTENDANCE_THRESHOLD / 100)))


def calculate_attendance(data: pd.DataFrame) -> pd.DataFrame:
    """Return a copy enriched with exact attendance and recovery calculations."""
    issues = validate_attendance(data)
    if issues:
        raise ValueError(" ".join(issues))

    result = data.copy()
    for column in ("classes_held", "classes_attended", "remaining_classes"):
        result[column] = pd.to_numeric(result[column]).astype("int64")

    result["attendance_percentage"] = (
        result["classes_attended"]
        .div(result["classes_held"].where(result["classes_held"].ne(0)))
        .mul(100)
        .fillna(0.0)
    )
    result["classes_needed"] = result.apply(
        lambda row: classes_needed(row["classes_held"], row["classes_attended"]),
        axis=1,
    )
    result["low_attendance"] = result["attendance_percentage"] < ATTENDANCE_THRESHOLD
    result["recoverable"] = result["low_attendance"] & (
        result["classes_needed"] <= result["remaining_classes"]
    )
    result["status"] = "Meets requirement"
    result.loc[result["low_attendance"] & result["recoverable"], "status"] = "Recoverable"
    result.loc[result["low_attendance"] & ~result["recoverable"], "status"] = (
        "Non-recoverable"
    )
    return result


def section_summary(data: pd.DataFrame) -> pd.DataFrame:
    """Summarize weighted attendance and risk counts for each section."""
    calculated = calculate_attendance(data)
    summary = calculated.groupby("section", as_index=False).agg(
        students=("student_id", "nunique"),
        classes_held=("classes_held", "sum"),
        classes_attended=("classes_attended", "sum"),
        low_attendance=("low_attendance", "sum"),
        recoverable=("recoverable", lambda values: int(values.sum())),
        non_recoverable=(
            "status",
            lambda values: int((values == "Non-recoverable").sum()),
        ),
    )
    summary["average_attendance_percentage"] = (
        summary["classes_attended"].div(summary["classes_held"]).mul(100).fillna(0.0)
    )
    return summary
