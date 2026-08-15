"""
Shared helper to build a multi-sheet Excel file in memory,
used by the Individual CRIF and CIBIL analyzers' consolidated reports.
"""

from io import BytesIO
import pandas as pd


def build_excel(sheets: dict) -> BytesIO:
    """
    sheets: dict of {sheet_name: DataFrame}
    returns: BytesIO ready to hand to st.download_button
    """
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        for sheet_name, df in sheets.items():
            df.to_excel(writer, sheet_name=sheet_name, index=False)
    output.seek(0)
    return output
