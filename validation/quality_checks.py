def check_duplicate_employee_ids(employees):
    """Identify duplicate employee IDs. Returns a set of duplicate IDs."""
    seen_ids = set()
    duplicate_ids = set()

    for employee in employees:
        employee_id = employee.get("employee_id")

        if not isinstance(employee_id, str) or not employee_id.strip():
            continue

        employee_id = employee_id.strip()

        if employee_id in seen_ids:
            duplicate_ids.add(employee_id)
        else:
            seen_ids.add(employee_id)

    return duplicate_ids


def check_missing_employee_ids(employees):
    """Return indexes of records with missing or empty employee IDs."""
    missing_ids = []

    for index, employee in enumerate(employees):
        employee_id = employee.get("employee_id")

        if not isinstance(employee_id, str) or not employee_id.strip():
            missing_ids.append(index)

    return missing_ids


def check_negative_experience(employees):
    """Return indexes of records with negative or invalid experience."""
    invalid_experience = []

    for index, employee in enumerate(employees):
        experience = employee.get("experience_years")

        if (
            isinstance(experience, bool)
            or not isinstance(experience, (int, float))
            or experience < 0
        ):
            invalid_experience.append(index)

    return invalid_experience


def check_duplicate_record_ids(records, id_field):
    """Identify duplicate IDs in any record dataset."""
    seen_ids = set()
    duplicate_ids = set()

    for record in records:
        if not isinstance(record, dict):
            continue

        record_id = record.get(id_field)

        if not isinstance(record_id, str) or not record_id.strip():
            continue

        record_id = record_id.strip()

        if record_id in seen_ids:
            duplicate_ids.add(record_id)
        else:
            seen_ids.add(record_id)

    return duplicate_ids


def check_missing_fields(records, required_fields):
    """Return indexes and missing mandatory fields for each affected record."""
    missing_records = {}

    for index, record in enumerate(records):
        if not isinstance(record, dict):
            missing_records[index] = list(required_fields)
            continue

        missing = []

        for field in required_fields:
            value = record.get(field)

            if value is None or (
                isinstance(value, str) and not value.strip()
            ):
                missing.append(field)

        if missing:
            missing_records[index] = missing

    return missing_records


def check_invalid_ratings(records, rating_fields, minimum=0, maximum=5):
    """Identify records with ratings outside the configured range."""
    invalid_records = {}

    for index, record in enumerate(records):
        invalid_fields = []

        for field in rating_fields:
            value = record.get(field) if isinstance(record, dict) else None

            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not minimum <= value <= maximum
            ):
                invalid_fields.append(field)

        if invalid_fields:
            invalid_records[index] = invalid_fields

    return invalid_records


def check_outdated_versions(
    records,
    current_version,
    version_field="version",
    id_field=None
):
    """
    Identify records whose version differs from the configured current version.

    current_version can be one version string for the whole dataset, or a
    dictionary mapping each record ID to its current version.
    Returns a dictionary mapping record indexes to their found versions.
    """
    outdated_records = {}

    for index, record in enumerate(records):
        if not isinstance(record, dict):
            outdated_records[index] = None
            continue

        if isinstance(current_version, dict):
            record_id = record.get(id_field) if id_field else None
            expected_version = current_version.get(record_id)
        else:
            expected_version = current_version

        record_version = record.get(version_field)

        if expected_version is None or record_version != expected_version:
            outdated_records[index] = record_version

    return outdated_records


def check_conflicting_feedback(
    records,
    employee_field="employee_id",
    period_field="review_period",
    rating_field="rating",
    threshold=3
):
    """Find sharply conflicting ratings for the same employee and period.

    A conflict is flagged when at least two numeric ratings exist for the
    same employee/review period and their range is at least ``threshold``.
    Returns group keys mapped to rating range and affected record indexes.
    """
    grouped_ratings = {}

    for index, record in enumerate(records):
        if not isinstance(record, dict):
            continue

        employee_id = record.get(employee_field)
        review_period = record.get(period_field)
        rating = record.get(rating_field)

        if (
            not isinstance(employee_id, str)
            or not employee_id.strip()
            or not isinstance(review_period, str)
            or not review_period.strip()
            or isinstance(rating, bool)
            or not isinstance(rating, (int, float))
        ):
            continue

        group_key = (employee_id.strip(), review_period.strip())
        grouped_ratings.setdefault(group_key, []).append((index, rating))

    conflicts = {}

    for group_key, entries in grouped_ratings.items():
        ratings = [rating for _, rating in entries]

        if len(ratings) >= 2 and max(ratings) - min(ratings) >= threshold:
            conflicts[group_key] = {
                "minimum_rating": min(ratings),
                "maximum_rating": max(ratings),
                "record_indexes": [index for index, _ in entries]
            }

    return conflicts
