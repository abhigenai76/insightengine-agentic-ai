# InsightEngine — Processed Data Dictionary

Planned column-level schemas for all processed domain tables.
These are design schemas for the ingestion pipeline; no records are populated yet.
All values must carry a provenance class before being loaded into PostgreSQL.

Relationships use `source_id` from `source_catalog.csv` and `provenance_class` from `provenance_schema.json`.

---

## 1. `company` — Walmart Company Profile and Disclosures

**Purpose:** Core Walmart business context from public disclosures — operating model, segments, strategy, and stated commitments.
**Provenance:** REAL_PUBLIC_DATA (from 10-K, annual reports, proxy statements).

| Column | Type | Meaning | Provenance | Source | Required | Relationships |
|---|---|---|---|---|---|---|
| `record_id` | UUID | Unique identifier for this record | n/a (system) | Generated | Yes | PK |
| `source_id` | VARCHAR(100) | Reference to source_catalog.csv | Inherited from source | source_catalog | Yes | FK → source_catalog |
| `fiscal_year` | INTEGER | Fiscal year the disclosure covers | REAL_PUBLIC_DATA | 10-K / Annual Report | Yes | — |
| `segment_name` | VARCHAR(200) | Walmart operating segment (e.g. Walmart US, Sam's Club, International) | REAL_PUBLIC_DATA | 10-K | Yes | — |
| `total_stores` | INTEGER | Total store count disclosed | REAL_PUBLIC_DATA | 10-K | No | — |
| `countries_operated` | INTEGER | Number of countries Walmart operates in | REAL_PUBLIC_DATA | 10-K | No | — |
| `employees_worldwide` | INTEGER | Approximate disclosed worldwide associate count | REAL_PUBLIC_DATA | 10-K | No | — |
| `description_text` | TEXT | Verbatim or summarised business description passage | REAL_PUBLIC_DATA | 10-K / Annual Report | No | — |
| `provenance_class` | VARCHAR(30) | Must be REAL_PUBLIC_DATA | — | — | Yes | Enum |
| `publication_date` | DATE | Publication / filing date of source document | REAL_PUBLIC_DATA | source_catalog | Yes | — |
| `covered_period_start` | DATE | Start of the period described by this record | REAL_PUBLIC_DATA | source_catalog | No | — |
| `covered_period_end` | DATE | End of the period described by this record | REAL_PUBLIC_DATA | source_catalog | Yes | — |
| `ingested_at` | TIMESTAMPTZ | UTC timestamp of ingestion into the knowledge base | System | Pipeline | Yes | — |
| `raw_file_path` | TEXT | Path to the immutable raw source file in data/raw/ | System | Pipeline | Yes | — |

---

## 2. `finance` — Walmart Financial Results

**Purpose:** Revenue, expenses, segment profitability, and other financial metrics from public SEC filings.
**Provenance:** REAL_PUBLIC_DATA (10-K, 10-Q) or DERIVED_DATA (computed metrics).

| Column | Type | Meaning | Provenance | Source | Required | Relationships |
|---|---|---|---|---|---|---|
| `record_id` | UUID | Unique identifier | n/a | Generated | Yes | PK |
| `source_id` | VARCHAR(100) | Source catalogue reference | Inherited | source_catalog | Yes | FK → source_catalog |
| `fiscal_year` | INTEGER | Fiscal year | REAL_PUBLIC_DATA | 10-K | Yes | — |
| `fiscal_quarter` | INTEGER (1–4) | Fiscal quarter (NULL for full-year records) | REAL_PUBLIC_DATA | 10-Q | No | — |
| `period_end_date` | DATE | Period end date as filed | REAL_PUBLIC_DATA | 10-K / 10-Q | Yes | — |
| `segment` | VARCHAR(100) | Segment (Walmart US / Sam's Club / International / Consolidated) | REAL_PUBLIC_DATA | Filing | Yes | — |
| `metric_name` | VARCHAR(200) | Financial metric name (e.g. net_revenue, operating_income, gross_profit) | — | — | Yes | — |
| `metric_value` | NUMERIC(20,2) | Metric value in millions USD unless otherwise stated | REAL_PUBLIC_DATA / DERIVED_DATA | Filing | Yes | — |
| `currency` | VARCHAR(10) | Currency code (USD) | REAL_PUBLIC_DATA | Filing | Yes | — |
| `unit` | VARCHAR(50) | Unit of measure (e.g. millions_usd, percentage, count) | — | — | Yes | — |
| `is_derived` | BOOLEAN | True if this is a computed metric (growth rate, margin, etc.) | — | — | Yes | — |
| `derivation_formula` | TEXT | Human-readable formula description (populated when is_derived=true) | DERIVED_DATA | Pipeline | Conditional | — |
| `input_source_ids` | TEXT[] | Array of source_ids used as inputs (populated when is_derived=true) | DERIVED_DATA | Pipeline | Conditional | FK[] → source_catalog |
| `provenance_class` | VARCHAR(30) | REAL_PUBLIC_DATA or DERIVED_DATA | — | — | Yes | Enum |
| `publication_date` | DATE | Filing/publication date | REAL_PUBLIC_DATA | source_catalog | Yes | — |
| `ingested_at` | TIMESTAMPTZ | UTC ingestion timestamp | System | Pipeline | Yes | — |
| `raw_file_path` | TEXT | Reference to raw source file | System | Pipeline | Yes | — |

---

## 3. `sales` — Historical Walmart Sales Data

**Purpose:** Historical category/store/item sales from approved public datasets (primarily M5).
**Provenance:** REAL_PUBLIC_DATA. Must carry historical period label at all times.

> ⚠️ **M5 dataset warning:** The M5 Forecasting dataset is historical (2011–2016, competition data). It must **never** be described as current Walmart internal sales data. The `is_current_internal_data` column must always be FALSE for M5-derived records.

| Column | Type | Meaning | Provenance | Source | Required | Relationships |
|---|---|---|---|---|---|---|
| `record_id` | UUID | Unique identifier | n/a | Generated | Yes | PK |
| `source_id` | VARCHAR(100) | Source catalogue reference | Inherited | source_catalog | Yes | FK → source_catalog |
| `dataset_name` | VARCHAR(100) | Name of the source dataset (e.g. M5_Forecasting_Competition) | REAL_PUBLIC_DATA | source_catalog | Yes | — |
| `store_id` | VARCHAR(50) | Store identifier as provided in source dataset | REAL_PUBLIC_DATA | Dataset | Yes | — |
| `item_id` | VARCHAR(100) | Item/SKU identifier as provided in source dataset | REAL_PUBLIC_DATA | Dataset | Yes | — |
| `category` | VARCHAR(100) | Product category | REAL_PUBLIC_DATA | Dataset | No | — |
| `department` | VARCHAR(100) | Product department | REAL_PUBLIC_DATA | Dataset | No | — |
| `state` | VARCHAR(10) | US state abbreviation | REAL_PUBLIC_DATA | Dataset | No | — |
| `sale_date` | DATE | Date of the sales record | REAL_PUBLIC_DATA | Dataset | Yes | — |
| `unit_sales` | INTEGER | Unit sales count on this date | REAL_PUBLIC_DATA | Dataset | Yes | — |
| `sell_price` | NUMERIC(10,4) | Sell price in USD | REAL_PUBLIC_DATA | Dataset | No | — |
| `data_period_start` | DATE | Start of dataset coverage period (e.g. 2011-01-29 for M5) | REAL_PUBLIC_DATA | source_catalog | Yes | — |
| `data_period_end` | DATE | End of dataset coverage period (e.g. 2016-06-19 for M5) | REAL_PUBLIC_DATA | source_catalog | Yes | — |
| `is_current_internal_data` | BOOLEAN | Always FALSE for publicly sourced historical data | — | Policy | Yes | — |
| `historical_scope_label` | TEXT | Required label shown alongside every use of this record | Policy | — | Yes | — |
| `provenance_class` | VARCHAR(30) | REAL_PUBLIC_DATA | — | — | Yes | Enum |
| `ingested_at` | TIMESTAMPTZ | UTC ingestion timestamp | System | Pipeline | Yes | — |

---

## 4. `products` — Walmart Product Catalogue

**Purpose:** Product category, attribute, and availability information from approved public sources.
**Provenance:** REAL_PUBLIC_DATA. Capture timestamp required; product data changes frequently.

| Column | Type | Meaning | Provenance | Source | Required | Relationships |
|---|---|---|---|---|---|---|
| `record_id` | UUID | Unique identifier | n/a | Generated | Yes | PK |
| `source_id` | VARCHAR(100) | Source catalogue reference | Inherited | source_catalog | Yes | FK → source_catalog |
| `product_id` | VARCHAR(100) | Product identifier as provided by source | REAL_PUBLIC_DATA | Dataset | Yes | — |
| `product_name` | TEXT | Product name | REAL_PUBLIC_DATA | Dataset | Yes | — |
| `category_l1` | VARCHAR(200) | Top-level product category | REAL_PUBLIC_DATA | Dataset | Yes | — |
| `category_l2` | VARCHAR(200) | Second-level product category | REAL_PUBLIC_DATA | Dataset | No | — |
| `brand` | VARCHAR(200) | Brand name | REAL_PUBLIC_DATA | Dataset | No | — |
| `listed_price_usd` | NUMERIC(10,4) | Publicly listed price at time of capture (USD) | REAL_PUBLIC_DATA | Dataset | No | — |
| `availability` | VARCHAR(50) | In stock / out of stock / limited (as publicly stated) | REAL_PUBLIC_DATA | Dataset | No | — |
| `captured_at` | DATE | Date this product information was captured | REAL_PUBLIC_DATA | Pipeline | Yes | — |
| `provenance_class` | VARCHAR(30) | REAL_PUBLIC_DATA | — | — | Yes | Enum |
| `ingested_at` | TIMESTAMPTZ | UTC ingestion timestamp | System | Pipeline | Yes | — |

**Note:** Product prices captured at a specific time must be displayed with the `captured_at` timestamp. Price information may be stale; time-sensitive analysis must note collection date.

---

## 5. `customers` — Public Reviews and Ratings

**Purpose:** Aggregated public product reviews, ratings, and sentiment indicators from approved public datasets.
**Provenance:** REAL_PUBLIC_DATA. Reviews represent a non-random, non-exhaustive sample; must not be presented as a representative census of Walmart customers.

| Column | Type | Meaning | Provenance | Source | Required | Relationships |
|---|---|---|---|---|---|---|
| `record_id` | UUID | Unique identifier | n/a | Generated | Yes | PK |
| `source_id` | VARCHAR(100) | Source catalogue reference | Inherited | source_catalog | Yes | FK → source_catalog |
| `product_id` | VARCHAR(100) | Product identifier (if available) | REAL_PUBLIC_DATA | Dataset | No | FK → products |
| `review_id` | VARCHAR(200) | Original review identifier from source | REAL_PUBLIC_DATA | Dataset | No | — |
| `rating` | NUMERIC(3,1) | Numeric rating (e.g. 1.0–5.0) | REAL_PUBLIC_DATA | Dataset | No | — |
| `review_text` | TEXT | Review text (verbatim or anonymised per source terms) | REAL_PUBLIC_DATA | Dataset | No | — |
| `review_date` | DATE | Date of the review as published in source | REAL_PUBLIC_DATA | Dataset | No | — |
| `verified_purchase` | BOOLEAN | Whether source indicates verified purchase | REAL_PUBLIC_DATA | Dataset | No | — |
| `category` | VARCHAR(200) | Product category of the reviewed item | REAL_PUBLIC_DATA | Dataset | No | FK → products |
| `sentiment_label` | VARCHAR(20) | Positive / Neutral / Negative (derived from rating or text analysis) | DERIVED_DATA | Pipeline | No | — |
| `sentiment_source` | VARCHAR(100) | How sentiment was determined (e.g. rating_threshold, LLM_classification) | DERIVED_DATA | Pipeline | Conditional | — |
| `sample_limitation` | TEXT | Required note on non-representative nature of review sample | Policy | — | Yes | — |
| `provenance_class` | VARCHAR(30) | REAL_PUBLIC_DATA (raw) or DERIVED_DATA (sentiment) | — | — | Yes | Enum |
| `ingested_at` | TIMESTAMPTZ | UTC ingestion timestamp | System | Pipeline | Yes | — |

---

## 6. `reviews` — Aggregated Review Summaries (Derived)

**Purpose:** Pre-aggregated review statistics per product/category for efficient agent retrieval.
**Provenance:** DERIVED_DATA (aggregated from `customers` records).

| Column | Type | Meaning | Provenance | Source | Required | Relationships |
|---|---|---|---|---|---|---|
| `summary_id` | UUID | Unique identifier | n/a | Generated | Yes | PK |
| `input_source_ids` | TEXT[] | source_ids of the review records used | DERIVED_DATA | Pipeline | Yes | FK[] → source_catalog |
| `product_id` | VARCHAR(100) | Product or category aggregated | DERIVED_DATA | Pipeline | No | FK → products |
| `category` | VARCHAR(200) | Category aggregated over | DERIVED_DATA | Pipeline | No | — |
| `review_count` | INTEGER | Number of reviews included in aggregation | DERIVED_DATA | Pipeline | Yes | — |
| `average_rating` | NUMERIC(4,2) | Mean rating across included reviews | DERIVED_DATA | Pipeline | No | — |
| `positive_count` | INTEGER | Count of positive sentiment reviews | DERIVED_DATA | Pipeline | No | — |
| `negative_count` | INTEGER | Count of negative sentiment reviews | DERIVED_DATA | Pipeline | No | — |
| `top_concerns` | TEXT[] | Most frequent complaint themes (derived from review text) | DERIVED_DATA | Pipeline | No | — |
| `aggregation_period_start` | DATE | Earliest review date in aggregate | DERIVED_DATA | Pipeline | Yes | — |
| `aggregation_period_end` | DATE | Latest review date in aggregate | DERIVED_DATA | Pipeline | Yes | — |
| `formula_version` | VARCHAR(50) | Version of the aggregation pipeline | DERIVED_DATA | Pipeline | Yes | — |
| `calculated_at` | TIMESTAMPTZ | When this aggregate was computed | DERIVED_DATA | Pipeline | Yes | — |
| `provenance_class` | VARCHAR(30) | DERIVED_DATA | — | — | Yes | Enum |

---

## 7. `market` — Market and Industry Context

**Purpose:** Retail market size, sector growth rates, macro indicators, and industry benchmarks from government statistics and public reports.
**Provenance:** REAL_PUBLIC_DATA (government surveys, census data) or DERIVED_DATA (calculated indicators).

| Column | Type | Meaning | Provenance | Source | Required | Relationships |
|---|---|---|---|---|---|---|
| `record_id` | UUID | Unique identifier | n/a | Generated | Yes | PK |
| `source_id` | VARCHAR(100) | Source catalogue reference | Inherited | source_catalog | Yes | FK → source_catalog |
| `indicator_name` | VARCHAR(200) | Indicator (e.g. US_monthly_retail_sales, CPI_all_items) | REAL_PUBLIC_DATA | source_catalog | Yes | — |
| `indicator_value` | NUMERIC(20,4) | Value of the indicator | REAL_PUBLIC_DATA / DERIVED_DATA | Filing | Yes | — |
| `unit` | VARCHAR(50) | Unit (e.g. millions_usd, index_1982_84_eq_100, percentage) | — | — | Yes | — |
| `period_date` | DATE | Date or period the indicator describes | REAL_PUBLIC_DATA | Source | Yes | — |
| `geography` | VARCHAR(100) | Geography covered (e.g. United States, National) | REAL_PUBLIC_DATA | Source | Yes | — |
| `sector` | VARCHAR(200) | Sector or category (e.g. General Merchandise Stores, Total Retail) | REAL_PUBLIC_DATA | Source | No | — |
| `seasonally_adjusted` | BOOLEAN | Whether figure is seasonally adjusted (as stated by source) | REAL_PUBLIC_DATA | Source | No | — |
| `provenance_class` | VARCHAR(30) | REAL_PUBLIC_DATA or DERIVED_DATA | — | — | Yes | Enum |
| `publication_date` | DATE | When the source published this figure | REAL_PUBLIC_DATA | source_catalog | Yes | — |
| `ingested_at` | TIMESTAMPTZ | UTC ingestion timestamp | System | Pipeline | Yes | — |

---

## 8. `competitors` — Competitor Intelligence

**Purpose:** Publicly disclosed competitor financial results, product and pricing information, and competitive discussion from Walmart's own filings.
**Provenance:** REAL_PUBLIC_DATA only. Never infer or estimate unavailable competitor figures.

| Column | Type | Meaning | Provenance | Source | Required | Relationships |
|---|---|---|---|---|---|---|
| `record_id` | UUID | Unique identifier | n/a | Generated | Yes | PK |
| `source_id` | VARCHAR(100) | Source catalogue reference | Inherited | source_catalog | Yes | FK → source_catalog |
| `competitor_name` | VARCHAR(200) | Competitor company name | REAL_PUBLIC_DATA | Filing | Yes | — |
| `data_type` | VARCHAR(50) | Type of competitive data (financial / product / price / market_share) | — | — | Yes | — |
| `metric_name` | VARCHAR(200) | Specific metric name (e.g. annual_revenue, market_share_pct) | REAL_PUBLIC_DATA | Source | Yes | — |
| `metric_value` | TEXT | Metric value (as text to allow ranges, qualitative, and numeric) | REAL_PUBLIC_DATA | Source | No | — |
| `currency` | VARCHAR(10) | Currency if financial (USD) | REAL_PUBLIC_DATA | Source | No | — |
| `period_covered` | DATE | Fiscal period the metric describes | REAL_PUBLIC_DATA | Source | Yes | — |
| `data_source_description` | TEXT | Where the data point was found (page/section of source) | REAL_PUBLIC_DATA | Source | Yes | — |
| `cannot_be_inferred` | BOOLEAN | True — competitive data must never be inferred if not publicly disclosed | Policy | — | Yes | — |
| `captured_at` | DATE | Date captured (for price/product data that changes frequently) | REAL_PUBLIC_DATA | Pipeline | Conditional | — |
| `provenance_class` | VARCHAR(30) | REAL_PUBLIC_DATA | — | — | Yes | Enum |
| `ingested_at` | TIMESTAMPTZ | UTC ingestion timestamp | System | Pipeline | Yes | — |

**Policy note:** Never infer competitor prices, market share, or financial results that are not publicly disclosed. If a data point is not available from an approved public source, the record must not exist. Agent findings must note unavailability as a limitation rather than estimating.

---

## Cross-Table Relationships

```
source_catalog  ←──── FK:source_id ─────────────────────────────┐
                                                                  │
company ──────────── source_id → source_catalog                  │
finance ──────────── source_id → source_catalog                  │
                     input_source_ids[] → source_catalog          │
sales ────────────── source_id → source_catalog                  │
products ─────────── source_id → source_catalog                  │
customers ────────── source_id → source_catalog                  │
                     product_id → products                        │
reviews ──────────── input_source_ids[] → source_catalog         │
                     product_id → products                        │
market ───────────── source_id → source_catalog                  │
competitors ──────── source_id → source_catalog                  └── All FK → source_catalog
```

---

## Schema Version

| Version | Date | Notes |
|---|---|---|
| 0.1.0 | 2026-09-07 | Initial template — column definitions only, no records populated |
