"""Streamlit dashboard for a synthetic hematology registry-quality workflow."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from registry_quality import (
    missingness_table,
    process_registry,
    public_analysis_export,
)


ROOT = Path(__file__).resolve().parent
DATA_PATH = ROOT / "data" / "synthetic_hematology_registry.csv"
DICTIONARY_PATH = ROOT / "data" / "data_dictionary.csv"

st.set_page_config(
    page_title="Hematology Registry Quality Builder",
    page_icon="🧬",
    layout="wide",
)

st.title("Hematology Data Quality & Registry Builder")
st.caption(
    "Privacy-by-design demonstration using a fully synthetic hematology registry. "
    "No real patient information is included or accepted."
)

raw = pd.read_csv(DATA_PATH)
dictionary = pd.read_csv(DICTIONARY_PATH)
clean, report = process_registry(raw)
export = public_analysis_export(clean)

with st.sidebar:
    st.header("Registry controls")
    diagnosis_filter = st.multiselect(
        "Standardized diagnosis",
        sorted(clean["diagnosis_standard"].unique()),
        default=[],
    )
    minimum_score = st.slider("Minimum record-quality score", 0, 100, 0)
    st.warning(
        "This public demonstration uses bundled synthetic data only. Never upload "
        "identifiable patient files to a public application."
    )

filtered = clean.loc[clean["record_quality_score"].ge(minimum_score)].copy()
if diagnosis_filter:
    filtered = filtered.loc[filtered["diagnosis_standard"].isin(diagnosis_filter)]

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Synthetic records", report["records"])
k2.metric("Mean quality score", f"{report['mean_quality_score']:.1f}/100")
k3.metric("Duplicate flags", report["duplicate_rows"])
k4.metric("Invalid dates", report["invalid_dates"])
k5.metric("Sensitive columns flagged", len(report["sensitive_columns"]))

overview_tab, standardization_tab, missing_tab, privacy_tab, dictionary_tab, export_tab = st.tabs(
    [
        "Quality overview",
        "Standardization",
        "Missingness",
        "Privacy screen",
        "Data dictionary",
        "Safe export",
    ]
)

with overview_tab:
    left, right = st.columns(2)
    with left:
        score_fig = px.histogram(
            filtered,
            x="record_quality_score",
            nbins=15,
            color_discrete_sequence=["#0F8B8D"],
            title="Record-quality score distribution",
        )
        score_fig.update_layout(xaxis_title="Quality score", yaxis_title="Records")
        st.plotly_chart(score_fig, width="stretch")
    with right:
        diagnosis_counts = (
            filtered["diagnosis_standard"].value_counts().rename_axis("Diagnosis").reset_index(name="Records")
        )
        diagnosis_fig = px.bar(
            diagnosis_counts,
            x="Records",
            y="Diagnosis",
            orientation="h",
            color="Records",
            color_continuous_scale="Teal",
            title="Standardized diagnosis distribution",
        )
        st.plotly_chart(diagnosis_fig, width="stretch")
    st.dataframe(
        filtered[
            [
                "synthetic_record_id",
                "diagnosis_standard",
                "sex_standard",
                "sample_date_iso",
                "wbc_x10e9_l",
                "hemoglobin_g_dl",
                "platelets_x10e9_l",
                "record_quality_score",
            ]
        ].head(30),
        width="stretch",
        hide_index=True,
    )

with standardization_tab:
    st.subheader("Before-and-after transformations")
    st.markdown(
        "Every transformation retains the raw field alongside its standardized value and status."
    )
    st.dataframe(
        filtered[
            [
                "diagnosis_raw",
                "diagnosis_standard",
                "sex_raw",
                "sex_standard",
                "sample_date_raw",
                "date_calendar",
                "sample_date_iso",
                "date_quality_status",
                "wbc_value",
                "wbc_unit",
                "wbc_x10e9_l",
                "wbc_unit_status",
                "hemoglobin_value",
                "hemoglobin_unit",
                "hemoglobin_g_dl",
                "platelets_value",
                "platelets_unit",
                "platelets_x10e9_l",
            ]
        ].head(50),
        width="stretch",
        hide_index=True,
    )

with missing_tab:
    missing = missingness_table(raw)
    missing_fig = px.bar(
        missing.head(15).sort_values("Missing percent"),
        x="Missing percent",
        y="Variable",
        orientation="h",
        color="Missing percent",
        color_continuous_scale="OrRd",
        title="Top missingness indicators",
    )
    st.plotly_chart(missing_fig, width="stretch")
    st.dataframe(missing, width="stretch", hide_index=True)

with privacy_tab:
    st.subheader("Potential identifier screening")
    st.error(
        "Flagged columns are excluded from the safe export. Automated screening "
        "does not replace institutional privacy review."
    )
    privacy_table = pd.DataFrame(
        {
            "Flagged column": report["sensitive_columns"],
            "Action": "Exclude from public/analysis export",
            "Reason": "Column name indicates possible direct or contact identifier",
        }
    )
    st.dataframe(privacy_table, width="stretch", hide_index=True)
    st.markdown(
        """
        **Privacy-by-design rules demonstrated**

        - Preserve the untouched source.
        - Separate identifiers from analysis fields.
        - Minimize variables before export.
        - Never infer that name removal alone guarantees anonymity.
        - Require data-custodian and REB review for real health information.
        """
    )

with dictionary_tab:
    st.dataframe(dictionary, width="stretch", hide_index=True)
    st.download_button(
        "Download data dictionary",
        dictionary.to_csv(index=False),
        "synthetic_registry_data_dictionary.csv",
        "text/csv",
    )

with export_tab:
    st.subheader("Analysis-ready synthetic export")
    st.success(
        f"{len(report['sensitive_columns'])} identifier-like columns were removed "
        "from this demonstration export."
    )
    st.dataframe(export.head(30), width="stretch", hide_index=True)
    st.download_button(
        "Download safe synthetic CSV",
        export.to_csv(index=False),
        "analysis_ready_synthetic_hematology_registry.csv",
        "text/csv",
    )

st.divider()
st.markdown(
    """
### Responsible-use statement

This is an informatics portfolio prototype using entirely synthetic records.
It is not a clinical registry, research authorization, de-identification
certification or clinical decision-support system.
"""
)

