import tempfile
from datetime import date
from decimal import Decimal
from pathlib import Path

from app.ingestion.processors.documents import DocumentProcessor, ExtractedDocument, ExtractedPage
from app.ingestion.processors.structured import StructuredDataProcessor


def test_structured_processor_type_coercion() -> None:
    # Date parsing
    assert StructuredDataProcessor.parse_date("2024-03-20") == date(2024, 3, 20)
    assert StructuredDataProcessor.parse_date("") is None

    # Decimal parsing
    assert StructuredDataProcessor.parse_decimal("$648,125.50") == Decimal("648125.50")
    assert StructuredDataProcessor.parse_decimal("N/A") is None


def test_m5_normalization_preserves_historical_provenance() -> None:
    # Create sample wide M5 CSV
    sample_m5_content = (
        "id,item_id,dept_id,cat_id,store_id,state_id,d_1,d_2\n"
        "HOBBIES_1_001_CA_1_validation,HOBBIES_1_001,HOBBIES_1,HOBBIES,CA_1,CA,0,3\n"
    )

    with tempfile.NamedTemporaryFile(suffix=".csv", delete=False, mode="w", encoding="utf-8") as f:
        f.write(sample_m5_content)
        temp_csv = Path(f.name)

    try:
        cal_map = {"d_1": date(2011, 1, 29), "d_2": date(2011, 1, 30)}
        records = StructuredDataProcessor.normalize_m5_sales_sample(
            raw_csv_path=temp_csv,
            source_id="M5-KAGGLE-DATASET",
            calendar_map=cal_map,
        )

        assert len(records) == 2
        rec1, rec2 = records[0], records[1]

        # Check rec1
        assert rec1.sale_date == date(2011, 1, 29)
        assert rec1.unit_sales == 0
        assert rec1.is_historical_m5 is True
        assert rec1.is_current_internal_data is False
        assert rec1.provenance_class == "REAL_PUBLIC_DATA"
        assert "M5, 2011-2016, competition dataset" in rec1.historical_scope_label

        # Check rec2
        assert rec2.sale_date == date(2011, 1, 30)
        assert rec2.unit_sales == 3
        assert rec2.is_historical_m5 is True
        assert rec2.is_current_internal_data is False
    finally:
        temp_csv.unlink(missing_ok=True)


def test_document_processor_extract_and_chunk() -> None:
    doc = ExtractedDocument(
        document_id="DOC-WMT-10K",
        source_id="WMT-SEC-10K-FY2024",
        title="Walmart Form 10-K FY2024",
        file_format="TXT",
        page_count=2,
        pages=[
            ExtractedPage(page_number=1, text="Walmart Inc. is an American multinational retail corporation."),
            ExtractedPage(page_number=2, text="In fiscal 2024, consolidated net sales were $642.6 billion, up 5.5%."),
        ],
        provenance_class="REAL_PUBLIC_DATA",
        domain="company",
    )

    chunks = DocumentProcessor.chunk_document(doc, chunk_size=100, chunk_overlap=20)
    assert len(chunks) >= 2

    first_chunk = chunks[0]
    assert first_chunk.document_id == "DOC-WMT-10K"
    assert first_chunk.source_id == "WMT-SEC-10K-FY2024"
    assert first_chunk.page_number == 1
    assert first_chunk.provenance_class == "REAL_PUBLIC_DATA"
    assert first_chunk.domain == "company"
    assert "Walmart Inc." in first_chunk.text_content
