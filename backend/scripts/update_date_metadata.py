"""Update publication date metadata for automotive narrative sources in PostgreSQL.

Ensures publication/filing dates reflect authoritative release dates
while keeping covered reporting periods (2023-01-01 to 2023-12-31) distinct.
"""

from __future__ import annotations

import sys
from pathlib import Path

_BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_BACKEND_DIR))

from app.db.session import _require_session_factory
from app.models.infrastructure import Source, SourceDocument

DATES = {
    "SRC-SEC-FORD-2023-10K": "2024-02-07",
    "SRC-FORD-SALES-CY2023": "2024-01-04",
    "SRC-SEC-TSLA-2023-10K": "2024-01-29",
    "SRC-SEC-RIVN-2023-10K": "2024-02-26",
    "SRC-SEC-GM-2023-10K": "2024-01-30",
}


def update_dates():
    session = _require_session_factory()()
    print("Updating publication_date metadata in PostgreSQL...")
    for sid, pub_date in DATES.items():
        src = session.query(Source).filter_by(source_id=sid).first()
        if src:
            old_pub = src.publication_date
            src.publication_date = pub_date
            print(f"  Source {sid}: publication_date: '{old_pub}' -> '{pub_date}'")

        doc = session.query(SourceDocument).filter_by(source_id=sid).first()
        if doc:
            old_doc_pub = doc.publication_date
            doc.publication_date = pub_date
            if not doc.covered_period_start:
                doc.covered_period_start = "2023-01-01"
            if not doc.covered_period_end:
                doc.covered_period_end = "2023-12-31"
            print(
                f"  Doc {doc.document_id}: publication_date: '{old_doc_pub}' -> '{pub_date}', "
                f"period={doc.covered_period_start}..{doc.covered_period_end}"
            )

    session.commit()
    session.close()
    print("[OK] Metadata update committed successfully.")


if __name__ == "__main__":
    update_dates()
