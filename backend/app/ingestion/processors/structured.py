"""Structured data processors for InsightEngine.

Handles CSV normalization, column validation, type coercion, and specific
transformations such as M5 historical sales dataset normalization.
Outputs cleaned canonical datasets to data/processed/<domain>/.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Callable, Dict, Generator, List, Optional, Set

_HISTORICAL_M5_LABEL = "Walmart historical sales data (M5, 2011-2016, competition dataset)"


@dataclass
class ProcessedSaleRecord:
    """Normalized historical sales record."""

    sale_id: str
    source_id: str
    item_id: str
    store_id: str
    sale_date: date
    unit_sales: int
    sell_price: Optional[Decimal]
    is_historical_m5: bool
    is_current_internal_data: bool
    historical_scope_label: str
    provenance_class: str


@dataclass
class ProcessedProductRecord:
    """Normalized product catalog record."""

    product_id: str
    source_id: str
    product_name: str
    category_l1: str
    category_l2: Optional[str]
    department: Optional[str]
    brand: Optional[str]
    captured_at: Optional[date]
    provenance_class: str


@dataclass
class ProcessedStoreRecord:
    """Normalized retail store record."""

    store_id: str
    source_id: str
    store_name: Optional[str]
    state: str
    city: Optional[str]
    provenance_class: str


@dataclass
class ProcessedFinancialMetricRecord:
    """Normalized financial disclosure metric record."""

    metric_id: str
    source_id: str
    fiscal_year: int
    fiscal_quarter: Optional[int]
    period_end_date: Optional[date]
    segment: str
    metric_name: str
    metric_value: Decimal
    currency: str
    unit: str
    is_derived: bool
    derivation_formula: Optional[str]
    provenance_class: str


class StructuredDataProcessor:
    """Validates and processes structured tabular sources."""

    @staticmethod
    def parse_date(value: str) -> Optional[date]:
        """Parse ISO date strings or return None."""
        if not value or value.strip() in ("", "NULL", "None"):
            return None
        val = value.strip()
        for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%m/%d/%Y", "%d-%m-%Y"):
            try:
                return datetime.strptime(val, fmt).date()
            except ValueError:
                continue
        raise ValueError(f"Unrecognized date format: '{val}'")

    @staticmethod
    def parse_decimal(value: str) -> Optional[Decimal]:
        """Parse numeric value into Decimal or return None."""
        if not value or value.strip() in ("", "NULL", "None", "n/a", "N/A"):
            return None
        cleaned = value.strip().replace("$", "").replace(",", "")
        try:
            return Decimal(cleaned)
        except InvalidOperation:
            raise ValueError(f"Cannot parse decimal from: '{value}'")

    @classmethod
    def normalize_m5_sales_sample(
        cls,
        raw_csv_path: Path,
        source_id: str,
        calendar_map: Optional[Dict[str, date]] = None,
        prices_map: Optional[Dict[tuple[str, str, int], Decimal]] = None,
        max_rows: Optional[int] = None,
    ) -> List[ProcessedSaleRecord]:
        """Normalize wide M5 sales data (d_1, d_2, ...) into long records.

        Guarantees:
        - Must be labeled as REAL_PUBLIC_DATA
        - Must have is_current_internal_data = False
        - Must have is_historical_m5 = True
        - Must carry explicit historical_scope_label
        """
        if not raw_csv_path.exists():
            raise FileNotFoundError(f"M5 sales file not found at {raw_csv_path}")

        records: List[ProcessedSaleRecord] = []
        calendar_map = calendar_map or {}

        with raw_csv_path.open(newline="", encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            fieldnames = reader.fieldnames or []
            d_cols = [c for c in fieldnames if c.startswith("d_")]

            row_count = 0
            for row in reader:
                item_id = row["item_id"].strip()
                store_id = row["store_id"].strip()

                for d_col in d_cols:
                    unit_val = int(row[d_col].strip())
                    sale_date = calendar_map.get(d_col, date(2011, 1, 29))

                    sale_id = f"M5-{store_id}-{item_id}-{d_col}"
                    records.append(
                        ProcessedSaleRecord(
                            sale_id=sale_id,
                            source_id=source_id,
                            item_id=item_id,
                            store_id=store_id,
                            sale_date=sale_date,
                            unit_sales=unit_val,
                            sell_price=None,
                            is_historical_m5=True,
                            is_current_internal_data=False,
                            historical_scope_label=_HISTORICAL_M5_LABEL,
                            provenance_class="REAL_PUBLIC_DATA",
                        )
                    )

                row_count += 1
                if max_rows and row_count >= max_rows:
                    break

        return records

    @classmethod
    def save_processed_csv(
        cls,
        records: List[Any],
        output_path: Path,
        fieldnames: List[str],
    ) -> Path:
        """Write processed dataclass records to CSV under data/processed/."""
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with output_path.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=fieldnames)
            writer.writeheader()
            for rec in records:
                if hasattr(rec, "__dict__"):
                    writer.writerow({k: getattr(rec, k) for k in fieldnames})
                elif isinstance(rec, dict):
                    writer.writerow({k: rec.get(k) for k in fieldnames})
        return output_path
