# CRIF Analyzer Suite

Combined Streamlit app for the two CRIF report parsers:

- **Individual (Multi-Applicant) Analyzer** — multiple retail CRIF PDFs -> consolidated Excel
  (Personal Details / Loan Details / Profile Summary)
- **Commercial Analyzer** — single commercial CRIF PDF -> filtered account-level CSV

## Folder structure

```
crif_analyzer/
├── app.py                          # Landing page (Streamlit auto-discovers pages/)
├── requirements.txt
├── README.md
├── pages/
│   ├── 1_Individual_Analyzer.py    # UI for the multi-applicant flow
│   └── 2_Commercial_Analyzer.py    # UI for the commercial flow
└── modules/
    ├── common/
    │   ├── pdf_utils.py            # read_pdf, safe_search, clean_numeric,
    │   │                           # get_next_value, get_value
    │   └── excel_utils.py          # build_excel (multi-sheet writer)
    ├── individual/
    │   ├── extractor.py            # calculate_age, extract_loans_from_pdf
    │   └── processor.py            # process_uploaded_files -> 3 DataFrames
    └── commercial/
        ├── extractor.py            # extract_borrower_name, extract_data_from_pdf, has_dpd
        └── processor.py            # process_uploaded_file -> borrower name + DataFrames
```

## Running it

```bash
cd crif_analyzer
pip install -r requirements.txt
streamlit run app.py
```
