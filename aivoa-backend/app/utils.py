from datetime import date
from dateutil import parser as dateutil_parser

DATE_FIELDS = {"manufacturing_date", "expiry_date", "complaint_date"}

ENUM_FIELDS = {
    "complaint_source": {"email", "phone", "portal", "letter"},
    "complaint_type": {
        "quality_defect", "packaging", "labeling",
        "adverse_event", "counterfeit_suspicion", "other",
    },
}


def normalize_enum_value(field: str, value):
    """LLMs occasionally paraphrase a constrained value ('labeling issue' instead
    of 'labeling') despite explicit prompt instructions. Rather than let a
    near-miss silently fail to match the frontend's <select> options, reject
    values outside the allowed set entirely (return None) so the field is left
    for the user to set manually instead of storing a value the UI can't render."""
    allowed = ENUM_FIELDS.get(field)
    if allowed is None:
        return value
    return value if value in allowed else None


def normalize_date_value(value):
    """LLMs (and source documents) return dates in inconsistent formats
    (DD/MM/YYYY, 'March 15 2025', YYYY-MM-DD, etc). Postgres DATE columns need
    a strict YYYY-MM-DD string or a date object. This parses leniently and
    returns None instead of raising if the value is unparseable, rather than
    letting a bad string crash the whole request at commit time.

    Strict ISO (YYYY-MM-DD) is tried FIRST and returned as-is if it matches —
    dateutil's dayfirst=True fallback below will otherwise happily swap an
    unambiguous ISO date's month/day (e.g. 2026-07-01 -> 2026-01-07), which is
    wrong. dayfirst is only applied to the genuinely ambiguous slash/dash
    formats (DD/MM/YYYY vs MM/DD/YYYY), reflecting this system's primary
    India-context user base.
    """
    if not value or not isinstance(value, str):
        return None

    value = value.strip()
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError:
        pass

    try:
        return dateutil_parser.parse(value, dayfirst=True).date().isoformat()
    except (ValueError, OverflowError):
        return None


def normalize_dates_in_dict(fields: dict) -> dict:
    """Returns a copy of `fields` with any DATE_FIELDS entries normalized."""
    result = dict(fields)
    for key in DATE_FIELDS:
        if key in result:
            result[key] = normalize_date_value(result[key])
    return result
