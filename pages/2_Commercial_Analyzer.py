from io import BytesIO

import streamlit as st

from modules.commercial.processor import process_uploaded_file

st.set_page_config(page_title="Commercial CRIF Analyzer", layout="wide")
st.title("Commercial CRIF Report Analyzer")

uploaded_file = st.file_uploader("Upload Commercial CRIF PDF", type=["pdf"])

if uploaded_file:
    with st.spinner("Processing PDF..."):
        borrower_name, df, filtered_df, error = process_uploaded_file(uploaded_file)

    if error:
        st.error(f"{uploaded_file.name}: {error}")
    elif not df.empty:
        st.success(f"{len(filtered_df)} Accounts After Applying Business Rule")

        st.subheader("Extracted Data Preview")
        st.subheader(f"Customer Name: {borrower_name}")
        st.dataframe(filtered_df, use_container_width=True)

        csv_buffer = BytesIO()
        filtered_df.drop(columns=["Has_DPD"], errors="ignore").to_csv(csv_buffer, index=False)
        csv_buffer.seek(0)

        st.download_button(
            label="Download Extracted CSV",
            data=csv_buffer,
            file_name=f"{borrower_name}_CRIF_Output.csv",
            mime="text/csv",
        )
    else:
        st.error("No data extracted from PDF.")
