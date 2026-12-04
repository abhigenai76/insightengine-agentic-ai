# Data Sources and Provenance Policy

## Source policy

InsightEngine will use public, permitted Walmart/company sources and reputable public datasets/reports wherever possible. Acquisition is out of scope for the current documentation phase. Before ingestion, each source must be approved and catalogued with publisher, URL, access/licence terms, retrieval date, reporting period, geography, data owner, and limitations.

## Planned source categories

| Domain | Planned public sources | Intended use | Key limitation |
| --- | --- | --- | --- |
| Company | Walmart annual reports, investor/company information, strategy/business disclosures | Business context, operating model, disclosed strategy | Public disclosures are periodic and incomplete |
| Finance | Walmart annual reports; SEC filings; SEC/XBRL data | Revenue, expense, profitability, disclosed financial metrics | Filings are historical public reports, not real-time internal accounting |
| Sales | Walmart M5 and other clearly licensed historical Walmart sales sources | Historical sales/category/store analysis and demonstrations | M5 is historical; never current internal sales data |
| Products | Public Walmart product datasets and public product information | Product/category attributes and availability analysis | Coverage and freshness can vary |
| Customers | Public product/customer review datasets | Rating, review, sentiment, concern analysis | Reviews may be sampled, biased, anonymized, or dated |
| Market | Public retail/market reports; government statistics; Walmart reports | Demand, industry, macro/region indicators | Methodology and release cadence vary |
| Competitors | Public competitor reports, public product/price information, and Walmart filings' competitive discussion | Positioning, disclosed competition, public price/product comparisons | Public prices change; collection time must be recorded |
| Simulation | User parameters, declared rules, assumptions | What-if comparisons only | Hypothetical; not observed enterprise facts |

## Required classification

### 1. REAL_PUBLIC_DATA

Data published by a public source, including a filing, report, public dataset, government statistic, or permitted public product/review information. Required metadata: source ID, publisher, URL, publication/filing date, retrieved-at date, covered period, licence/terms where known, and immutable raw reference.

### 2. DERIVED_DATA

Values transformed or calculated from real public data, for example growth rates, margins, aggregated review sentiment counts, normalized categories, or ratios. Required metadata: formula/transformation version, exact input IDs, execution time, and source lineage. A derived metric must retain its limitations; it is not a primary source fact.

### 3. SYNTHETIC_DATA

Artificial examples used only in tests, UI development, demonstrations, or controlled evaluation. Required label in storage and UI: **Synthetic — not Walmart data**. It may not be mixed into production evidence retrieval by default.

### 4. SIMULATION_ASSUMPTION

An explicitly declared hypothetical input, such as a proposed price adjustment, marketing budget, elasticity range, expansion cost, or business rule. Required metadata: scenario ID, owner, rationale, value/unit, effective horizon, rule/calculation version, and uncertainty. It must always be displayed as an assumption.

## Data lifecycle and staging layers

```text
Approved Public Source (data/source_catalog.csv)
  → Verified download or manual acquisition
  → Immutable raw capture (data/raw/<domain>/) + SHA-256 calculation
  → Validation & normalization pipeline
  → Canonical processed storage (data/processed/<domain>/)
  → Relational records in PostgreSQL + Semantic vectors in Qdrant
  → Shared role-oriented retrieval with citations
```

### Staging layers

1. **`data/raw/<domain>/`** — Preserves byte-for-byte immutable copies of source documents and datasets. Never modified or overwritten after initial capture. SHA-256 hashes are computed and recorded during staging.
2. **`data/processed/<domain>/`** — Normalized, cleaned tabular CSV files and structured intermediate records conforming to `data/processed/data_dictionary.md`.
3. **`PostgreSQL + Qdrant (Knowledge Base)`** — Authoritative runtime knowledge base. PostgreSQL stores structured business records, document metadata, chunks, provenance records, and audit runs. Qdrant stores semantic vector embeddings for document chunks.

## File acquisition and placement instructions

Public Walmart sources must be verified against `data/source_catalog.csv` before placement:

| Source ID | Expected raw path | Acquisition method | Notes |
|---|---|---|---|
| `WMT-SEC-10K-FY2024` | `data/raw/company/wmt-20240131.txt` or `.pdf` | Public SEC EDGAR download | Form 10-K for FY2024 (period ending Jan 2024). Historical public filing. |
| `WMT-IR-PRESS-Q4FY2024` | `data/raw/company/wmt-q4-fy24-earnings.txt` | Public Walmart IR download | Earnings press release from corporate.walmart.com. |
| `M5-KAGGLE-DATASET` | `data/raw/sales/sales_train_evaluation.csv` | **MANUAL DOWNLOAD ONLY** | Requires Kaggle login and acceptance of M5 competition terms. Must NEVER be described as current Walmart internal data. |
| `US-CENSUS-MRTS` | `data/raw/market/mrts-monthly.csv` | Public U.S. Census Bureau | Monthly retail trade survey context data. |
| `BLS-CPI-ALL-ITEMS` | `data/raw/market/cpi-u-all-items.csv` | Public BLS download | Inflation context benchmark. |

## Handling key limitations

- Never call public data "Walmart internal data."
- Display source coverage dates alongside time-sensitive conclusions.
- Do not infer unavailable competitor prices or customer demographics.
- Treat reviews as feedback evidence, not a representative census unless documented sampling supports that claim.
- Attribute claims to sources; distinguish disclosed fact from analyst interpretation.
- Historical datasets, especially M5, must be labelled with their historical scope every time they inform a report or simulation baseline: `"Walmart historical sales data (M5, 2011-2016, competition dataset)"`.

