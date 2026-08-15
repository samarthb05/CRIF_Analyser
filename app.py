import streamlit as st

st.set_page_config(page_title="CRIF Analyzer Suite", layout="wide")

st.title("CRIF Analyzer Suite")

st.markdown(
    """
Use the sidebar to pick an analyzer:

- **Individual Analyzer** - Upload up to 6 Applicant / Co-Applicant CRIF PDF
  reports, get consolidated Personal Details, Loan Details, and Profile
  Summary as one downloadable Excel file.
- **Commercial Analyzer** - Upload a single Commercial CRIF PDF report,
  view the extracted account-level data with the DPD business rule applied,
  and download it as CSV.
"""
)
