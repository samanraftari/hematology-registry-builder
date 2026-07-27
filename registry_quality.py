"""Transparent data-quality pipeline for a fully synthetic hematology registry."""

from __future__ import annotations

from datetime import date, datetime
import re

import numpy as np
import pandas as pd


DIAGNOSIS_MAP = {
    "aml": "Acute myeloid leukemia",
    "acute myeloid leukemia": "Acute myeloid leukemia",
    "aml m3": "Acute promyelocytic leukemia",
    "aml-m3": "Acute promyelocytic leukemia",
    "apl": "Acute promyelocytic leukemia",
    "cml": "Chronic myeloid leukemia",
    "chronic myeloid leukemia": "Chronic myeloid leukemia",
    "all": "Acute lymphoblastic leukemia",
    "mds": "Myelodysplastic neoplasm",
    "myelodysplastic syndrome": "Myelodysplastic neoplasm",
    "mf": "Myelofibrosis",
    "myelofibrosis": "Myelofibrosis",
    "cmml": "Chronic myelomonocytic leukemia",
}

SEX_MAP = {
    "m": "Male",
    "male": "Male",
    "f": "Female",
    "female": "Female",
    "x": "Unknown",
    "unknown": "Unknown",
}

PRIVACY_TERMS = (
    "name",
    "phone",
    "contact",
    "email",
    "address",
    "file_no",
    "medical_record",
    "health_card",
)

ESSENTIAL_FIELDS = (
    "synthetic_record_id",
    "diagnosis_raw",
    "sex_raw",
    "age_years",
    "sample_date_raw",
)


def normalize_text(value: object) -> str | None:
    if pd.isna(value):
        return None
    text = re.sub(r"\s+", " ", str(value).strip().lower())
    return text or None


def standardize_diagnosis(value: object) -> str:
    text = normalize_text(value)
    if text is None:
        return "Missing"
    return DIAGNOSIS_MAP.get(text, "Other / review required")


def standardize_sex(value: object) -> str:
    text = normalize_text(value)
    if text is None:
        return "Missing"
    return SEX_MAP.get(text, "Invalid / review required")


def jalali_to_gregorian(jy: int, jm: int, jd: int) -> date:
    """Convert a valid arithmetic Jalali date to Gregorian without hidden APIs."""
    if not (1 <= jm <= 12):
        raise ValueError("Jalali month must be between 1 and 12.")
    max_day = 31 if jm <= 6 else 30
    if jm == 12:
        max_day = 30
    if not (1 <= jd <= max_day):
        raise ValueError("Invalid Jalali day.")

    jy += 1595
    days = (
        -355668
        + (365 * jy)
        + ((jy // 33) * 8)
        + (((jy % 33) + 3) // 4)
        + jd
    )
    days += (jm - 1) * 31 if jm < 7 else ((jm - 7) * 30) + 186

    gy = 400 * (days // 146097)
    days %= 146097
    if days > 36524:
        gy += 100 * ((days - 1) // 36524)
        days = (days - 1) % 36524
        if days >= 365:
            days += 1
    gy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        gy += (days - 1) // 365
        days = (days - 1) % 365

    gd = days + 1
    leap = gy % 4 == 0 and (gy % 100 != 0 or gy % 400 == 0)
    month_days = [31, 29 if leap else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    gm = 1
    for month_length in month_days:
        if gd <= month_length:
            break
        gd -= month_length
        gm += 1
    return date(gy, gm, gd)


def parse_mixed_date(value: object, calendar: object) -> tuple[str | None, str]:
    """Return ISO date and a transparent status flag."""
    if pd.isna(value) or not str(value).strip():
        return None, "Missing"
    raw = str(value).strip()
    calendar_text = normalize_text(calendar) or ""
    try:
        parts = [int(part) for part in re.split(r"[-/]", raw)]
        if len(parts) != 3:
            return None, "Invalid format"
        year, month, day = parts
        if calendar_text == "jalali" or year < 1700:
            converted = jalali_to_gregorian(year, month, day)
            return converted.isoformat(), "Converted from Jalali"
        converted = datetime(year, month, day).date()
        return converted.isoformat(), "Validated Gregorian"
    except (TypeError, ValueError):
        return None, "Invalid date"


def standardize_lab(value: object, unit: object, analyte: str) -> tuple[float | None, str]:
    """Normalize common laboratory values into documented target units."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None, "Missing or non-numeric"
    if not np.isfinite(number):
        return None, "Missing or non-numeric"

    unit_text = (normalize_text(unit) or "").replace(" ", "")
    if analyte == "wbc":
        if unit_text in {"x10^9/l", "10^9/l"}:
            return number, "Already standardized"
        if unit_text in {"/ul", "cells/ul", "perul"}:
            return number / 1000, "Converted from /uL"
    elif analyte == "platelets":
        if unit_text in {"x10^9/l", "10^9/l"}:
            return number, "Already standardized"
        if unit_text in {"/ul", "cells/ul", "perul"}:
            return number / 1000, "Converted from /uL"
    elif analyte == "hemoglobin":
        if unit_text == "g/dl":
            return number, "Already standardized"
        if unit_text == "g/l":
            return number / 10, "Converted from g/L"
    return None, "Unknown unit"


def identify_sensitive_columns(columns: list[str]) -> list[str]:
    return [
        column
        for column in columns
        if any(term in column.lower().replace(" ", "_") for term in PRIVACY_TERMS)
    ]


def process_registry(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Create an analysis-ready copy and a compact quality report."""
    required = {
        "synthetic_record_id",
        "diagnosis_raw",
        "sex_raw",
        "age_years",
        "sample_date_raw",
        "date_calendar",
        "wbc_value",
        "wbc_unit",
        "hemoglobin_value",
        "hemoglobin_unit",
        "platelets_value",
        "platelets_unit",
    }
    missing_columns = sorted(required.difference(raw.columns))
    if missing_columns:
        raise ValueError(f"Required columns are missing: {', '.join(missing_columns)}")

    clean = raw.copy()
    clean["diagnosis_standard"] = clean["diagnosis_raw"].map(standardize_diagnosis)
    clean["sex_standard"] = clean["sex_raw"].map(standardize_sex)

    date_results = [
        parse_mixed_date(value, calendar)
        for value, calendar in zip(clean["sample_date_raw"], clean["date_calendar"])
    ]
    clean["sample_date_iso"] = [result[0] for result in date_results]
    clean["date_quality_status"] = [result[1] for result in date_results]

    for analyte, value_column, unit_column, output_column in [
        ("wbc", "wbc_value", "wbc_unit", "wbc_x10e9_l"),
        ("hemoglobin", "hemoglobin_value", "hemoglobin_unit", "hemoglobin_g_dl"),
        ("platelets", "platelets_value", "platelets_unit", "platelets_x10e9_l"),
    ]:
        results = [
            standardize_lab(value, unit, analyte)
            for value, unit in zip(clean[value_column], clean[unit_column])
        ]
        clean[output_column] = [result[0] for result in results]
        clean[f"{analyte}_unit_status"] = [result[1] for result in results]

    clean["duplicate_record_flag"] = clean.duplicated(
        subset=["synthetic_record_id"], keep=False
    )
    clean["age_quality_status"] = np.where(
        pd.to_numeric(clean["age_years"], errors="coerce").between(0, 110),
        "Valid",
        "Invalid or missing",
    )

    essential_missing = clean[list(ESSENTIAL_FIELDS)].isna().sum(axis=1)
    unknown_units = clean[
        ["wbc_unit_status", "hemoglobin_unit_status", "platelets_unit_status"]
    ].apply(lambda row: sum(value == "Unknown unit" for value in row), axis=1)
    invalid_dates = clean["sample_date_iso"].isna().astype(int)
    invalid_age = clean["age_quality_status"].ne("Valid").astype(int)

    clean["record_quality_score"] = (
        100
        - essential_missing * 10
        - unknown_units * 8
        - invalid_dates * 12
        - invalid_age * 10
        - clean["duplicate_record_flag"].astype(int) * 15
    ).clip(lower=0)

    sensitive_columns = identify_sensitive_columns(list(raw.columns))
    report = {
        "records": int(len(raw)),
        "columns": int(len(raw.columns)),
        "duplicate_rows": int(clean["duplicate_record_flag"].sum()),
        "sensitive_columns": sensitive_columns,
        "invalid_dates": int(clean["sample_date_iso"].isna().sum()),
        "unknown_diagnoses": int(
            clean["diagnosis_standard"].eq("Other / review required").sum()
        ),
        "mean_quality_score": float(clean["record_quality_score"].mean()),
        "missing_cells": int(raw.isna().sum().sum()),
    }
    return clean, report


def public_analysis_export(clean: pd.DataFrame) -> pd.DataFrame:
    """Remove direct-identifier-like columns from a synthetic processed table."""
    sensitive = identify_sensitive_columns(list(clean.columns))
    return clean.drop(columns=sensitive, errors="ignore").copy()


def missingness_table(data: pd.DataFrame) -> pd.DataFrame:
    count = data.isna().sum()
    return (
        pd.DataFrame(
            {
                "Variable": count.index,
                "Missing records": count.values,
                "Missing percent": count.values / max(len(data), 1) * 100,
            }
        )
        .sort_values("Missing percent", ascending=False)
        .reset_index(drop=True)
    )

