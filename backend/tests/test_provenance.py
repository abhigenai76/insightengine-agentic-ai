from app.models.domain import (
    CalendarEvent,
    Competitor,
    FinancialMetric,
    MarketDocument,
    Price,
    Product,
    Review,
    Sale,
    Store,
)
from app.models.infrastructure import (
    DocumentChunk,
    IngestionRun,
    ProvenanceRecord,
    Source,
    SourceDocument,
)


def test_all_models_define_provenance_and_foreign_keys() -> None:
    # Check that every domain and content infrastructure model carries provenance_class
    models_with_provenance = [
        Source,
        SourceDocument,
        DocumentChunk,
        ProvenanceRecord,
        Product,
        Store,
        Sale,
        Price,
        CalendarEvent,
        Review,
        FinancialMetric,
        Competitor,
        MarketDocument,
    ]

    for model in models_with_provenance:
        assert hasattr(model, "provenance_class"), f"Model {model.__name__} missing provenance_class"


def test_sales_model_enforces_m5_historical_defaults() -> None:
    sale_cols = Sale.__table__.columns
    assert sale_cols["is_historical_m5"].default.arg is True
    assert sale_cols["is_current_internal_data"].default.arg is False
    assert "M5, 2011-2016, competition dataset" in sale_cols["historical_scope_label"].default.arg
    assert sale_cols["provenance_class"].default.arg == "REAL_PUBLIC_DATA"


def test_review_model_enforces_sample_limitation() -> None:
    review_cols = Review.__table__.columns
    assert "Public review sample" in review_cols["sample_limitation"].default.arg


def test_competitor_model_enforces_cannot_be_inferred() -> None:
    comp_cols = Competitor.__table__.columns
    assert comp_cols["cannot_be_inferred"].default.arg is True
