"""
Extraction logic for Individual CRIF reports (Applicant / Co-Applicant).
"""

from datetime import datetime
from modules.common.pdf_utils import get_next_value, clean_numeric


def calculate_age(dob: str):
    try:
        dob_dt = datetime.strptime(dob, "%d-%m-%Y")
        today = datetime.today()
        return today.year - dob_dt.year - (
            (today.month, today.day) < (dob_dt.month, dob_dt.day)
        )
    except Exception:
        return None


def extract_loans_from_pdf(lines):
    """
    Walk the raw text lines of an Individual CRIF report and pull out
    one dict per loan/account block.
    """
    data_list = []
    temp_data = {}
    payment_values = []

    field_map = {
        "ownership:": ("Ownership", None),
        "disbursed date:": ("Disbursed Date", None),
        "tenure(month):": ("Tenure(month)", None),
        "interest rate:": ("Interest Rate", None),
        "disbd amt/high credit:": ("Disbd Amt/High Credit", clean_numeric),
        "current balance:": ("Current Balance", clean_numeric),
        "instlamt/freq:": ("InstlAmt/Freq", clean_numeric),
        "overdue amt:": ("Overdue Amt", clean_numeric),
        "settlement amt:": ("Settlement Amt", clean_numeric),
        "total writeoff amt:": ("Total Writeoff Amt", clean_numeric),
        "principal writeoff amt:": ("Principal Writeoff Amt", clean_numeric),
        "status:": ("Status", None),
    }

    i = 0
    while i < len(lines):
        line = lines[i].strip()
        line_lower = line.lower()

        if "account type:" in line_lower:
            if temp_data:
                temp_data["Payment History/Asset Classification"] = ", ".join(payment_values)
                data_list.append(temp_data)
                temp_data = {}
                payment_values = []

            if i + 1 < len(lines):
                temp_data["Account Type"] = lines[i + 1].strip()

        else:
            for key, (field_name, transform) in field_map.items():
                if key in line_lower:
                    val = get_next_value(lines, i)
                    temp_data[field_name] = transform(val) if transform else (val if val else None)
                    break

        i += 1

    if temp_data:
        temp_data["Payment History/Asset Classification"] = ", ".join(payment_values)
        data_list.append(temp_data)

    return data_list
