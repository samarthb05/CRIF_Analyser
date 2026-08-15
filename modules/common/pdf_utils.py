"""
Shared helpers for reading PDFs and cleaning extracted values.
Used by both the Individual and Commercial CRIF extractors.
"""

import re
import pymupdf as fitz


def read_pdf(uploaded_file) -> str:
    """Read all text out of an uploaded PDF (Streamlit UploadedFile)."""
    text = ""
    with fitz.open(stream=uploaded_file.read(), filetype="pdf") as doc:
        for page in doc:
            text += page.get_text()
    return text


def safe_search(pattern: str, text: str):
    """Return the first regex group match, or None."""
    m = re.search(pattern, text, re.MULTILINE)
    return m.group(1).strip() if m else None


def clean_numeric(value):
    """Strip currency symbols/commas etc. and return a float, or None."""
    if not value:
        return None
    value = re.sub(r"[^\d.]", "", str(value))
    return float(value) if value else None


def get_next_value(lines, i):
    """
    Individual-report style lookup: given a 'Label:' line at index i,
    return the next non-blank line's value, unless that line is itself
    another label (ends with ':').
    """
    j = i + 1
    while j < len(lines):
        val = lines[j].strip()
        if val == "":
            j += 1
            continue
        if re.search(r":$", val):
            return None
        return val
    return None


def get_value(line, idx, lines):
    """
    Commercial-report style lookup: value may be inline after 'Label: value',
    or on the next line if nothing follows the colon.
    """
    if ":" in line:
        v = line.split(":", 1)[1].strip()
        if v:
            return v
    if idx + 1 < len(lines):
        return lines[idx + 1].strip()
    return ""


class InvalidReportError(ValueError):
    """Raised when an uploaded file doesn't look like the expected report type."""


def validate_report_text(text, required_markers, report_label):
    """
    Guard against a wrong file being uploaded (wrong report type, a
    corrupted PDF, or a random document). Raises InvalidReportError if
    none of the required marker strings appear anywhere in the extracted
    text — the caller catches this and skips the file instead of crashing.
    """
    if not text or not any(marker.lower() in text.lower() for marker in required_markers):
        raise InvalidReportError(
            f"Wrong file uploaded — this doesn't look like a {report_label} report."
        )

