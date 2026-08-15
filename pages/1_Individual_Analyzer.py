import streamlit as st

from modules.individual.processor import process_uploaded_files
from modules.common.excel_utils import build_excel

st.set_page_config(page_title="Individual CRIF Analyzer", layout="wide")
st.title("CRIF Multi Applicant Analyzer")

uploaded_files = st.file_uploader(
    "Upload Applicant and Co-Applicant CRIF Reports (Max 6 Applicants / Co-Applicants)",
    type=["pdf"],
    accept_multiple_files=True,
)

if uploaded_files and len(uploaded_files) > 6:
    st.error("File Upload Limit Exceeds")
    st.stop()

if uploaded_files:
    with st.spinner("Processing PDFs..."):
        final_personal_df, final_loans_df, final_profile_df, errors = process_uploaded_files(uploaded_files)

    for fname, msg in errors:
        st.error(f"{fname}: {msg}")

    st.subheader("Personal Details")
    st.dataframe(final_personal_df, use_container_width=True)

    st.subheader("Loan Details")
    st.dataframe(final_loans_df, use_container_width=True)

    st.subheader("Profile Summary")
    st.dataframe(final_profile_df, use_container_width=True)

    if not final_loans_df.empty:
        output = build_excel({
            "Personal Details": final_personal_df,
            "Loan Details": final_loans_df,
            "Profile Summary": final_profile_df,
        })

        st.success("Processing Completed")

        st.download_button(
            label="Download Consolidated CRIF Report",
            data=output.getvalue(),
            file_name="CRIF_Consolidated_Report.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
    else:
        st.warning("No loan data extracted from the uploaded PDFs.")
