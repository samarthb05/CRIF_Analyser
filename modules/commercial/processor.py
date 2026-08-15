"""
End-to-end processing pipeline for the Commercial CRIF Analyzer.
"""

import pandas as pd

from modules.common.pdf_utils import read_pdf, validate_report_text, InvalidReportError
from modules.commercial.extractor import extract_borrower_name, extract_data_from_pdf, has_dpd


def process_uploaded_file(uploaded_file):
    """
    Returns (borrower_name, full_df, filtered_df, error) — error is None
    on success, or a message string if the upload was rejected/failed.
    """
    try:
        pdf_text = read_pdf(uploaded_file)
        validate_report_text(
            pdf_text,
            required_markers=["DPD/Asset Classification:", "Sanctioned Amount:"],
            report_label="Commercial CRIF",
        )

        lines = [line.strip() for line in pdf_text.splitlines() if line.strip()]

        borrower_name = extract_borrower_name(lines)
        extracted_data = extract_data_from_pdf(lines)

        if not extracted_data:
            return borrower_name, pd.DataFrame(), pd.DataFrame(), None

        df = pd.DataFrame(extracted_data)

        # Guard against a file that passed validation but is missing one of
        # these columns (an unusual/edge-case account block) — fill with a
        # safe default instead of letting the lines below raise a KeyError.
        if "Current Balance" not in df.columns:
            df["Current Balance"] = 0
        if "Payment History/Asset Classification" not in df.columns:
            df["Payment History/Asset Classification"] = ""

        df["Current Balance"] = pd.to_numeric(df["Current Balance"], errors="coerce").fillna(0)
        df["Has_DPD"] = df["Payment History/Asset Classification"].apply(has_dpd)

        filtered_df = df[
            (df["Current Balance"] > 0) | ((df["Current Balance"] == 0) & (df["Has_DPD"] == True))
        ]

        return borrower_name, df, filtered_df, None

    except InvalidReportError as e:
        return None, pd.DataFrame(), pd.DataFrame(), str(e)
    except Exception as e:
        return None, pd.DataFrame(), pd.DataFrame(), f"Could not process file: {e}"
