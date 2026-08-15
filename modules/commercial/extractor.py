"""
Extraction logic for Commercial CRIF reports.
"""

import re
from modules.common.pdf_utils import get_value


def has_dpd(payment_history) -> bool:
    if not payment_history:
        return False
    matches = re.findall(r":(\d+)", payment_history)
    return any(int(m) > 0 for m in matches)


def extract_borrower_name(lines):
    borrower_name = ""
    for i, line in enumerate(lines):
        if "borrower details" in line.lower():
            for j in range(i, min(i + 20, len(lines))):
                if lines[j].lower().startswith("name:"):
                    if ":" in lines[j] and lines[j].split(":")[1].strip():
                        borrower_name = lines[j].split(":", 1)[1].strip()
                    else:
                        borrower_name = lines[j + 1].strip()

    borrower_name = re.sub(r'[\\/*?:"<>|]', "", borrower_name)
    return borrower_name


def extract_data_from_pdf(lines):
    data_list = []
    temp_data = {}

    simple_fields = {
        "account #:": "Account #",
        "dpd/asset classification:": "DPD/Asset Classification",
        "sanctioned date:": "Sanctioned Date",
        "account remarks:": "Account Remarks",
        "closure reason:": "Closure Reason",
        "suit filed status:": "Suit Filed Status",
        "date of suit:": "Date of Suit",
        "suit reference:": "Suit Reference",
        "wilful defaulter:": "Wilful Defaulter",
        "wilful default as on:": "Wilful Default As On",
    }

    numeric_fields = {
        "sanctioned amount:": "Sanctioned Amount",
        "current balance:": "Current Balance",
        "amount overdue:": "Amount Overdue",
        "drawing power:": "Drawing Power",
        "suit amount:": "Suit Amount",
    }

    i = 0
    while i < len(lines):
        line = lines[i]
        line_lower = line.lower()

        if "type:" in line_lower:
            if temp_data:
                data_list.append(temp_data)
                temp_data = {}
            temp_data["Type"] = get_value(line, i, lines)

        elif line_lower == "payment history/asset classification:":
            ptr = i + 1
            months = []
            payment_values = []

            for _ in range(12):
                if ptr >= len(lines):
                    break
                months.append(lines[ptr])
                ptr += 1

            while ptr < len(lines):
                year_line = lines[ptr].strip()
                if not re.fullmatch(r"20\d{2}", year_line):
                    break
                year = year_line
                ptr += 1

                values = []
                for _ in range(12):
                    if ptr >= len(lines):
                        break
                    values.append(lines[ptr])
                    ptr += 1

                for m, v in zip(months, values):
                    if re.search(r"[1-9]", v):
                        payment_values.append(f"{m}-{year}:{v}")

            temp_data["Payment History/Asset Classification"] = ", ".join(payment_values)
            i = ptr
            continue

        else:
            matched = False
            for key, field_name in simple_fields.items():
                if key in line_lower:
                    temp_data[field_name] = get_value(line, i, lines)
                    matched = True
                    break
            if not matched:
                for key, field_name in numeric_fields.items():
                    if key in line_lower:
                        temp_data[field_name] = re.sub(r"[^\d.]", "", get_value(line, i, lines))
                        break

        i += 1

    if temp_data:
        data_list.append(temp_data)

    return data_list
