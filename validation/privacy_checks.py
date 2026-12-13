import re
from copy import deepcopy


SENSITIVE_FIELDS = {
    "email",
    "phone",
    "national_id",
    "aadhaar",
    "passport_number",
    "pan_number"
}

EMAIL_PATTERN = re.compile(
    r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"
)
PHONE_PATTERN = re.compile(
    r"(?<!\d)(?:\+?\d[\d\s-]{8,14}\d)(?!\d)"
)


def _find_phone_numbers(text):
    """Find phone-like sequences with at least 10 actual digits."""
    matches = PHONE_PATTERN.findall(text) if isinstance(text, str) else []
    return [match for match in matches if len(re.sub(r"\D", "", match)) >= 10]


def detect_sensitive_fields(record, parent_key=""):
    """Recursively detect sensitive field names and PII in free text."""
    detected_fields = []

    if isinstance(record, dict):
        for key, value in record.items():
            field_path = f"{parent_key}.{key}" if parent_key else key

            if key.lower() in SENSITIVE_FIELDS:
                detected_fields.append(field_path)
                continue

            if isinstance(value, (dict, list)):
                detected_fields.extend(
                    detect_sensitive_fields(value, field_path)
                )
            elif isinstance(value, str):
                if EMAIL_PATTERN.search(value):
                    detected_fields.append(f"{field_path} [email in text]")
                if _find_phone_numbers(value):
                    detected_fields.append(f"{field_path} [phone in text]")

    elif isinstance(record, list):
        for index, item in enumerate(record):
            detected_fields.extend(
                detect_sensitive_fields(item, f"{parent_key}[{index}]")
            )

    elif isinstance(record, str):
        if EMAIL_PATTERN.search(record):
            detected_fields.append(f"{parent_key} [email in text]")
        if _find_phone_numbers(record):
            detected_fields.append(f"{parent_key} [phone in text]")

    return detected_fields


def mask_sensitive_data(record):
    """Return a deep copy with sensitive fields and free-text PII masked."""
    masked_record = deepcopy(record)

    def mask_text(value):
        value = EMAIL_PATTERN.sub("[REDACTED_EMAIL]", value)
        for phone_number in _find_phone_numbers(value):
            value = value.replace(phone_number, "[REDACTED_PHONE]")
        return value

    def apply_mask(data):
        if isinstance(data, dict):
            for key, value in data.items():
                if key.lower() in SENSITIVE_FIELDS:
                    data[key] = "[REDACTED]"
                elif isinstance(value, (dict, list)):
                    apply_mask(value)
                elif isinstance(value, str):
                    data[key] = mask_text(value)

        elif isinstance(data, list):
            for index, item in enumerate(data):
                if isinstance(item, (dict, list)):
                    apply_mask(item)
                elif isinstance(item, str):
                    data[index] = mask_text(item)

    if isinstance(masked_record, (dict, list)):
        apply_mask(masked_record)
    elif isinstance(masked_record, str):
        masked_record = mask_text(masked_record)

    return masked_record


def detect_email_addresses(text):
    """Return email addresses detected in free-text content."""
    if not isinstance(text, str):
        return []
    return EMAIL_PATTERN.findall(text)


def detect_phone_numbers(text):
    """Return phone-like number sequences detected in free-text content."""
    if not isinstance(text, str):
        return []
    return _find_phone_numbers(text)
