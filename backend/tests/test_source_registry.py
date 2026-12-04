import tempfile
from pathlib import Path

import pytest

from app.ingestion.registry import SourceRegistry, compute_sha256


def test_registry_loads_approved_sources() -> None:
    registry = SourceRegistry()
    sources = registry.list_sources()
    assert len(sources) >= 10

    # Verify key approved Walmart sources
    wmt_10k = registry.get_source("WMT-SEC-10K-FY2024")
    assert wmt_10k.source_name == "Walmart FY2024 Annual Report (Form 10-K)"
    assert wmt_10k.provenance_class == "REAL_PUBLIC_DATA"
    assert wmt_10k.status == "APPROVED_NOT_YET_INGESTED"


def test_registry_rejects_unregistered_source() -> None:
    registry = SourceRegistry()
    with pytest.raises(ValueError, match="is not registered in source_catalog.csv"):
        registry.get_source("NON-EXISTENT-SOURCE-ID")


def test_registry_enforces_pending_terms_review() -> None:
    registry = SourceRegistry()
    with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as tf:
        tf.write(b"sample data")
        temp_path = Path(tf.name)

    try:
        # M5-KAGGLE-DATASET is PENDING_TERMS_REVIEW
        with pytest.raises(PermissionError, match="PENDING_TERMS_REVIEW"):
            registry.stage_raw_file(
                source_id="M5-KAGGLE-DATASET",
                input_file=temp_path,
                domain="sales",
                acknowledge_terms=False,
            )
    finally:
        temp_path.unlink(missing_ok=True)


def test_registry_stages_file_and_prevents_silent_overwrite() -> None:
    with tempfile.TemporaryDirectory() as temp_dir:
        raw_dir = Path(temp_dir) / "raw"
        registry = SourceRegistry(raw_dir=raw_dir)

        # Create dummy file 1
        file1 = Path(temp_dir) / "filing.txt"
        file1.write_text("Walmart FY24 Revenue: $648 Billion", encoding="utf-8")

        staged = registry.stage_raw_file(
            source_id="WMT-SEC-10K-FY2024",
            input_file=file1,
            domain="company",
            target_filename="wmt-10k.txt",
        )

        assert staged.raw_file_path.exists()
        assert staged.raw_file_sha256 == compute_sha256(file1)

        # Re-staging identical file is idempotent
        staged_again = registry.stage_raw_file(
            source_id="WMT-SEC-10K-FY2024",
            input_file=file1,
            domain="company",
            target_filename="wmt-10k.txt",
        )
        assert staged_again.raw_file_sha256 == staged.raw_file_sha256

        # Attempting to overwrite with conflicting content raises ValueError
        conflicting_file = Path(temp_dir) / "different.txt"
        conflicting_file.write_text("Tampered contents", encoding="utf-8")

        with pytest.raises(ValueError, match="Conflict: File .* already exists with different checksum"):
            registry.stage_raw_file(
                source_id="WMT-SEC-10K-FY2024",
                input_file=conflicting_file,
                domain="company",
                target_filename="wmt-10k.txt",
            )
