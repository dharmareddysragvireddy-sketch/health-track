"""Input rules for symptom logs. Plain functions, no Flask, easy to test."""
import re
import unicodedata

MAX_DESCRIPTION_LENGTH = 1000
PATIENT_ID_PATTERN = re.compile(r"[A-Za-z0-9_-]{1,64}")


def is_valid_patient_id(patient_id):
    return PATIENT_ID_PATTERN.fullmatch(patient_id) is not None


def _description_error(value):
    """Return why the description is unacceptable, or None if it is fine."""
    if not isinstance(value, str):
        return "Description is required and must be text."
    # Reject control characters and broken Unicode, but allow new lines and tabs.
    if any(unicodedata.category(c) in ("Cc", "Cs") and c not in "\n\r\t" for c in value):
        return "Description contains characters that are not allowed."
    # Spaces and invisible characters alone count as empty.
    if not any(c.isprintable() and not c.isspace() for c in value):
        return "Description cannot be empty."
    if len(value.strip()) > MAX_DESCRIPTION_LENGTH:
        return f"Description must be {MAX_DESCRIPTION_LENGTH} characters or fewer."
    return None


def _severity_error(value):
    # type() rather than isinstance(): in Python, True counts as an int.
    if type(value) is not int or not 1 <= value <= 10:
        return "Severity must be a whole number from 1 to 10."
    return None


def validate_log(payload):
    """Check a submitted entry.

    Returns (cleaned_data, errors). Exactly one of the two is None.
    All problems are reported together so the user can fix them in one go.
    """
    errors = {}
    description = payload.get("description")
    severity = payload.get("severity")

    if message := _description_error(description):
        errors["description"] = message
    if message := _severity_error(severity):
        errors["severity"] = message

    if errors:
        return None, errors
    return {"description": description.strip(), "severity": severity}, None
