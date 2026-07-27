"""Generate a reproducible synthetic registry containing intentional quality issues."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "data" / "synthetic_hematology_registry.csv"


def build_synthetic_registry(n: int = 180, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    diagnoses = ["AML", "aml ", "AML-M3", "CML", "cml", "ALL", "MDS", "MF", "CMML", "MPN?"]
    sex_values = ["M", "F", "male", "female", "X", None]
    iscn = [
        "46,XX[20]",
        "46,XY[20]",
        "47,XY,+8[20]",
        "46,XX,t(15;17)(q24;q21)[20]",
        "46,XY,t(9;22)(q34;q11.2)[20]",
        "45,XX,-7[20]",
        None,
    ]
    fish = ["Negative", "17p deletion", "PML::RARA pattern", "BCR::ABL1 pattern", None]

    rows = []
    for index in range(n):
        calendar = "Jalali" if index % 3 == 0 else "Gregorian"
        if calendar == "Jalali":
            sample_date = f"{1390 + index % 14:04d}/{1 + index % 12:02d}/{1 + index % 27:02d}"
        else:
            sample_date = f"{2011 + index % 14:04d}-{1 + index % 12:02d}-{1 + index % 27:02d}"
        if index in {17, 91}:
            sample_date = "not-a-date"

        wbc_standard = round(float(rng.lognormal(2.5, 1.0)), 2)
        wbc_unit = "/uL" if index % 4 == 0 else "x10^9/L"
        wbc_value = round(wbc_standard * 1000, 0) if wbc_unit == "/uL" else wbc_standard

        hb_standard = round(float(rng.normal(9.5, 1.8)), 1)
        hb_unit = "g/L" if index % 5 == 0 else "g/dL"
        hb_value = round(hb_standard * 10, 1) if hb_unit == "g/L" else hb_standard

        plt_standard = round(float(rng.lognormal(4.5, 0.8)), 0)
        plt_unit = "/uL" if index % 6 == 0 else "x10^9/L"
        plt_value = plt_standard * 1000 if plt_unit == "/uL" else plt_standard

        rows.append(
            {
                "synthetic_record_id": f"SYN-{index + 1:04d}",
                "synthetic_name": f"Synthetic Person {index + 1:03d}",
                "synthetic_phone": f"555-01{index:04d}",
                "diagnosis_raw": rng.choice(diagnoses),
                "sex_raw": rng.choice(sex_values),
                "age_years": int(rng.integers(8, 85)),
                "sample_date_raw": sample_date,
                "date_calendar": calendar,
                "wbc_value": wbc_value,
                "wbc_unit": wbc_unit,
                "hemoglobin_value": hb_value,
                "hemoglobin_unit": hb_unit,
                "platelets_value": plt_value,
                "platelets_unit": plt_unit,
                "fish_result": rng.choice(fish),
                "iscn_karyotype": rng.choice(iscn),
            }
        )

    data = pd.DataFrame(rows)
    data.loc[[8, 44, 119], "hemoglobin_value"] = np.nan
    data.loc[[11, 77], "wbc_unit"] = "unknown"
    data.loc[62, "age_years"] = 145
    data.loc[130, "diagnosis_raw"] = None
    data.loc[150, "synthetic_record_id"] = data.loc[149, "synthetic_record_id"]
    return data


if __name__ == "__main__":
    registry = build_synthetic_registry()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    registry.to_csv(OUTPUT, index=False)
    print(f"Wrote {len(registry)} synthetic records to {OUTPUT}")

