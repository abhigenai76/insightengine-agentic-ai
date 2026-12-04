"""Source catalogue validator for InsightEngine.

Validates data/source_catalog.csv against the provenance schema rules:
  - Required columns are present
  - No duplicate source_id values
  - provenance_class values are only the four allowed classes
  - source_url is non-empty for all records whose status is NOT REFERENCE_INDEX
  - Required string fields are non-empty
  - status field contains only recognised values

This script does NOT download anything.
It only reads source_catalog.csv and provenance_schema.json from the local filesystem.

Usage (from project root):
    python backend/scripts/validate_source_catalog.py

Exit codes:
    0  — validation passed (warnings are printed but not fatal)
    1  — one or more validation errors found
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

# ─── Paths ───────────────────────────────────────────────────────────────────
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
_CATALOG_PATH = _PROJECT_ROOT / "data" / "source_catalog.csv"
_SCHEMA_PATH = _PROJECT_ROOT / "data" / "provenance_schema.json"

# ─── Expected columns ─────────────────────────────────────────────────────────
REQUIRED_COLUMNS: list[str] = [
    "source_id",
    "source_name",
    "source_type",
    "company",
    "dataset_or_document",
    "source_url",
    "publisher",
    "publication_date",
    "accessed_date",
    "license_or_usage_notes",
    "provenance_class",
    "description",
    "intended_agents",
    "status",
]

# Required non-empty string fields for every row
REQUIRED_NONEMPTY_FIELDS: list[str] = [
    "source_id",
    "source_name",
    "source_type",
    "company",
    "publisher",
    "provenance_class",
    "description",
    "status",
]

# Statuses for which source_url may be empty or a placeholder
URL_OPTIONAL_STATUSES: set[str] = {"REFERENCE_INDEX"}

# Recognised status values
VALID_STATUSES: set[str] = {
    "APPROVED_NOT_YET_INGESTED",
    "PENDING_TERMS_REVIEW",
    "INGESTED",
    "DEPRECATED",
    "REFERENCE_INDEX",
}


def load_provenance_classes(schema_path: Path) -> set[str]:
    """Return the set of valid provenance class codes from provenance_schema.json."""
    with schema_path.open(encoding="utf-8") as fh:
        schema = json.load(fh)
    return set(schema.get("provenance_classes", {}).keys())


def validate_catalog(catalog_path: Path, valid_provenance_classes: set[str]) -> list[str]:
    """Validate source_catalog.csv.

    Returns a list of error strings.  An empty list means the catalog is valid.
    This function does NOT download or open any URLs.
    """
    errors: list[str] = []
    warnings: list[str] = []

    if not catalog_path.exists():
        return [f"CATALOG_NOT_FOUND: {catalog_path} does not exist."]

    with catalog_path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)

        # ── Column check ──────────────────────────────────────────────────
        if reader.fieldnames is None:
            return ["EMPTY_FILE: source_catalog.csv has no rows or header."]

        actual_columns = set(reader.fieldnames)
        missing_columns = [c for c in REQUIRED_COLUMNS if c not in actual_columns]
        if missing_columns:
            errors.append(
                f"MISSING_COLUMNS: The following required columns are absent: {missing_columns}"
            )
            # Cannot validate rows meaningfully without required columns
            return errors

        seen_ids: dict[str, int] = {}
        rows = list(reader)

    for row_num, row in enumerate(rows, start=2):  # start=2 because row 1 is the header
        source_id = row.get("source_id", "").strip()
        row_label = f"Row {row_num} (source_id={source_id!r})"

        # ── Required non-empty fields ─────────────────────────────────────
        for field in REQUIRED_NONEMPTY_FIELDS:
            value = row.get(field, "").strip()
            if not value:
                errors.append(f"EMPTY_REQUIRED_FIELD: {row_label} — field '{field}' is empty.")

        # ── Duplicate source_id ───────────────────────────────────────────
        if source_id:
            if source_id in seen_ids:
                errors.append(
                    f"DUPLICATE_SOURCE_ID: '{source_id}' appears on rows "
                    f"{seen_ids[source_id]} and {row_num}."
                )
            else:
                seen_ids[source_id] = row_num

        # ── Valid provenance_class ────────────────────────────────────────
        pclass = row.get("provenance_class", "").strip()
        if pclass and pclass not in valid_provenance_classes:
            errors.append(
                f"INVALID_PROVENANCE_CLASS: {row_label} — '{pclass}' is not one of "
                f"{sorted(valid_provenance_classes)}."
            )

        # ── Valid status ──────────────────────────────────────────────────
        status = row.get("status", "").strip()
        if status and status not in VALID_STATUSES:
            errors.append(
                f"INVALID_STATUS: {row_label} — '{status}' is not one of "
                f"{sorted(VALID_STATUSES)}."
            )

        # ── source_url required unless status allows omission ─────────────
        url = row.get("source_url", "").strip()
        if not url and status not in URL_OPTIONAL_STATUSES:
            errors.append(
                f"MISSING_URL: {row_label} — source_url is empty but status='{status}' "
                f"requires a URL. Only {URL_OPTIONAL_STATUSES} may omit the URL."
            )

        # ── Warn if accessed_date is a placeholder ─────────────────────────
        accessed = row.get("accessed_date", "").strip()
        if accessed == "NOT_YET_ACCESSED":
            warnings.append(
                f"WARNING: {row_label} — accessed_date is 'NOT_YET_ACCESSED'. "
                f"Update this when the source is retrieved."
            )

    # Print warnings (non-fatal)
    for w in warnings:
        print(w, file=sys.stderr)

    return errors


def main() -> int:
    print(f"InsightEngine source catalogue validator")
    print(f"  Catalog : {_CATALOG_PATH}")
    print(f"  Schema  : {_SCHEMA_PATH}")
    print()

    if not _SCHEMA_PATH.exists():
        print(f"ERROR: Provenance schema not found at {_SCHEMA_PATH}", file=sys.stderr)
        return 1

    valid_provenance_classes = load_provenance_classes(_SCHEMA_PATH)
    print(f"Valid provenance classes from schema: {sorted(valid_provenance_classes)}")
    print()

    errors = validate_catalog(_CATALOG_PATH, valid_provenance_classes)

    if errors:
        print(f"VALIDATION FAILED — {len(errors)} error(s) found:\n", file=sys.stderr)
        for err in errors:
            print(f"  ✗ {err}", file=sys.stderr)
        return 1

    print(f"VALIDATION PASSED — source_catalog.csv is valid.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
