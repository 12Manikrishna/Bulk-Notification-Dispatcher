import csv
import io
from collections import Counter
from pathlib import Path

from django.conf import settings

from apps.core.exceptions import InvalidCSVUpload


REQUIRED_CSV_COLUMN = "email"


def validate_csv_upload(uploaded_file) -> list[str]:
    """
    Validate the uploaded file without processing all recipient rows.

    Only the file metadata and first CSV record are inspected. The file
    pointer is reset before this function returns.
    """

    original_filename = Path(uploaded_file.name).name

    if Path(original_filename).suffix.lower() != ".csv":
        raise InvalidCSVUpload(
            "The uploaded file must use the .csv extension.",
            details={
                "filename": original_filename,
            },
        )

    if uploaded_file.size > settings.MAX_CSV_UPLOAD_BYTES:
        raise InvalidCSVUpload(
            "The uploaded CSV exceeds the maximum allowed size.",
            details={
                "maximum_bytes": settings.MAX_CSV_UPLOAD_BYTES,
                "uploaded_bytes": uploaded_file.size,
            },
        )

    try:
        first_line = uploaded_file.readline()
    finally:
        uploaded_file.seek(0)

    if not first_line:
        raise InvalidCSVUpload(
            "The uploaded CSV is empty.",
        )

    try:
        decoded_line = first_line.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise InvalidCSVUpload(
            "The uploaded CSV must use UTF-8 encoding.",
        ) from exc

    try:
        headers = next(
            csv.reader(io.StringIO(decoded_line)),
            [],
        )
    except csv.Error as exc:
        raise InvalidCSVUpload(
            "The uploaded file has an invalid CSV header.",
        ) from exc

    normalized_headers = [
        header.strip()
        for header in headers
    ]

    if not normalized_headers or not any(normalized_headers):
        raise InvalidCSVUpload(
            "The uploaded CSV does not contain a header row.",
        )

    blank_header_positions = [
        index + 1
        for index, header in enumerate(normalized_headers)
        if not header
    ]

    if blank_header_positions:
        raise InvalidCSVUpload(
            "CSV column names cannot be empty.",
            details={
                "blank_column_positions": blank_header_positions,
            },
        )

    duplicate_headers = sorted(
        header
        for header, count in Counter(
            normalized_headers
        ).items()
        if count > 1
    )

    if duplicate_headers:
        raise InvalidCSVUpload(
            "CSV column names must be unique.",
            details={
                "duplicate_columns": duplicate_headers,
            },
        )

    if REQUIRED_CSV_COLUMN not in normalized_headers:
        raise InvalidCSVUpload(
            "The CSV must contain an email column.",
            details={
                "required_columns": [
                    REQUIRED_CSV_COLUMN,
                ],
                "received_columns": normalized_headers,
            },
        )

    return normalized_headers