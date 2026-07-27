# Hematology Data Quality & Registry Builder

A privacy-by-design health-informatics portfolio project demonstrating how a
legacy-style hematology spreadsheet can be converted into an auditable,
analysis-ready registry.

The application uses **fully synthetic records only**. It does not contain,
accept or process real patient information.

## What the project demonstrates

- Reproducible synthetic registry generation
- Diagnosis and demographic terminology standardization
- Mixed Jalali/Gregorian date validation and conversion
- Laboratory-unit harmonization for WBC, hemoglobin and platelets
- Missingness and duplicate-record analysis
- Identifier-like column screening
- Transparent record-quality scoring
- Research data dictionary
- Privacy-minimized synthetic export
- Interactive Streamlit quality dashboard

## Project structure

```text
hematology-registry-builder/
├── app.py
├── generate_synthetic_data.py
├── registry_quality.py
├── requirements.txt
├── data/
│   ├── synthetic_hematology_registry.csv
│   └── data_dictionary.csv
└── tests/
    └── test_registry_quality.py
```

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python generate_synthetic_data.py
streamlit run app.py
```

## Run tests

```bash
pytest -q
```

## Privacy design

The public application intentionally does not provide a patient-file uploader.
Its synthetic identifier-like columns are included only to demonstrate
screening and removal. Name removal alone is not treated as proof of
anonymization.

## Limitations

- Rules are demonstrations, not an institutional master-data standard.
- Unit conversions cover only explicitly documented examples.
- Jalali conversion should be independently verified for production systems.
- Privacy screening based on column names cannot certify de-identification.
- The application is not a clinical registry or decision-support system.

## Suggested GitHub description

Privacy-by-design Streamlit prototype for converting a synthetic hematology
spreadsheet into a standardized, quality-scored and analysis-ready registry.

## Author

Saman Raftari — Molecular genetics, clinical diagnostics and AI in healthcare.

