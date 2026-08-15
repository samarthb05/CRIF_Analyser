"""
End-to-end processing pipeline for the Individual (Multi-Applicant)
CRIF Analyzer: reads uploaded files -> personal details, loan-level
table, and a per-applicant profile summary.
"""

import re
import pandas as pd

from modules.common.pdf_utils import read_pdf, safe_search, validate_report_text, InvalidReportError
from modules.individual.extractor import calculate_age, extract_loans_from_pdf


def _has_dpd(payment_history) -> bool:
    if pd.isna(payment_history):
        return False
    return bool(re.search(r":\d+", str(payment_history)))


def process_uploaded_files(uploaded_files):
    """
    Returns (final_personal_df, final_loans_df, final_profile_df, errors)
    where errors is a list of (filename, message) tuples for any files that
    were skipped — a bad upload never stops the rest of the batch.
    """
    all_personal = []
    all_loans = []
    all_profiles = []
    errors = []

    for file in uploaded_files:
        try:
            pdf_text = read_pdf(file)
            validate_report_text(
                pdf_text,
                required_markers=["Account Type:", "DOB/Age:"],
                report_label="CRIF Individual",
            )

            lines = pdf_text.splitlines()

            applicant_name = safe_search(r"Name:\s*\n(.+)", pdf_text)
            dob = safe_search(r"DOB/Age:\s*(\d{2}-\d{2}-\d{4})", pdf_text)

            personal_data = {
                "Applicant": applicant_name,
                "DOB": dob,
                "Age": calculate_age(dob),
                "Phone": safe_search(r"Phone Numbers:\s*(\d+)", pdf_text),
                "PAN": safe_search(r"\b([A-Z]{5}[0-9]{4}[A-Z])\b", pdf_text),
                "PAN Variations": len(set(re.findall(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b", pdf_text))),
            }
            all_personal.append(personal_data)

            loans_df = pd.DataFrame(extract_loans_from_pdf(lines))

            if not loans_df.empty:
                loans_df["Applicant"] = applicant_name
                if "Disbursed Date" not in loans_df.columns:
                    loans_df["Disbursed Date"] = pd.NaT
                loans_df["Disbursed Date"] = pd.to_datetime(
                    loans_df["Disbursed Date"], errors="coerce", dayfirst=True
                )
                all_loans.append(loans_df)

                today = pd.to_datetime("today")
                first_loan_date = loans_df["Disbursed Date"].min()
                bureau_vintage = (
                    round((today - first_loan_date).days / 365, 2)
                    if pd.notna(first_loan_date)
                    else None
                )

                written_off_count = (
                    loans_df["Status"].fillna("").str.contains("Written", case=False).sum()
                    if "Status" in loans_df.columns else None
                )
                settled_count = (
                    loans_df["Status"].fillna("").str.contains("Settled", case=False).sum()
                    if "Status" in loans_df.columns else None
                )

                profile_data = {
                    "Applicant": applicant_name,
                    "Total Loans": len(loans_df),
                    "Active Loans": (loans_df["Current Balance"] > 0).sum()
                        if "Current Balance" in loans_df.columns else None,
                    "Written Off": written_off_count,
                    "Settled": settled_count,
                    "Total Writeoff Amount": loans_df["Total Writeoff Amt"].sum()
                        if "Total Writeoff Amt" in loans_df.columns else None,
                    "Principal Writeoff Amount": loans_df["Principal Writeoff Amt"].sum()
                        if "Principal Writeoff Amt" in loans_df.columns else None,
                    "Settlement Amount": loans_df["Settlement Amt"].sum()
                        if "Settlement Amt" in loans_df.columns else None,
                    "Overdue >10K": (loans_df["Overdue Amt"] > 10000).sum()
                        if "Overdue Amt" in loans_df.columns else None,
                    "Highest Loan": loans_df["Disbd Amt/High Credit"].max()
                        if "Disbd Amt/High Credit" in loans_df.columns else None,
                    "Bureau Vintage": bureau_vintage,
                }
                all_profiles.append(profile_data)

        except InvalidReportError as e:
            errors.append((getattr(file, "name", "uploaded file"), str(e)))
            continue
        except Exception as e:
            errors.append((getattr(file, "name", "uploaded file"), f"Could not process file: {e}"))
            continue

    final_personal_df = pd.DataFrame(all_personal)
    final_loans_df = pd.concat(all_loans, ignore_index=True) if all_loans else pd.DataFrame()

    # Guard against a file that validated as "CRIF Individual" but was missing
    # one of these fields (e.g. an unusual/edge-case account block) — fill
    # with NA instead of letting the groupby/filter below raise a KeyError.
    if not final_loans_df.empty:
        for col in ["Disbursed Date", "Disbd Amt/High Credit", "Current Balance",
                    "Payment History/Asset Classification"]:
            if col not in final_loans_df.columns:
                final_loans_df[col] = pd.NA

    # De-duplicate loans shared across co-applicants (same disbursed date + amount)
    if not final_loans_df.empty:
        grouped = final_loans_df.groupby(
            ["Disbursed Date", "Disbd Amt/High Credit"], dropna=False
        )
        unique_rows = []
        for _, group in grouped:
            applicants = sorted(group["Applicant"].dropna().unique())
            row = group.iloc[0].copy()
            row["Applicant"] = " & ".join(applicants) if len(applicants) > 1 else applicants[0]
            unique_rows.append(row)
        final_loans_df = pd.DataFrame(unique_rows)

    # Drop closed loans with no DPD history
    if not final_loans_df.empty:
        final_loans_df = final_loans_df[
            (pd.to_numeric(final_loans_df["Current Balance"], errors="coerce") > 0)
            | (final_loans_df["Payment History/Asset Classification"].apply(_has_dpd))
        ]

    final_profile_df = pd.DataFrame(all_profiles)

    return final_personal_df, final_loans_df, final_profile_df, errors
