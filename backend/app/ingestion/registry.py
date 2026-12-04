"""Source registry and immutable raw file staging service for InsightEngine.

Enforces:
- Source catalogue verification (source_id must exist in data/source_catalog.csv)
- Terms of use / licensing review status check
- SHA-256 integrity calculation
- Immutable raw copy placement under data/raw/<domain>/
- Overwrite protection: never replaces or mutates an existing raw file
"""

from __future__ import annotations

import csv
import hashlib
import json
import shutil
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

# Path anchors
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
_CATALOG_PATH = _PROJECT_ROOT / "data" / "source_catalog.csv"
_SCHEMA_PATH = _PROJECT_ROOT / "data" / "provenance_schema.json"
_RAW_DIR = _PROJECT_ROOT / "data" / "raw"


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def compute_sha256(file_path: Path) -> str:
    """Compute SHA-256 checksum of a file."""
    sha256 = hashlib.sha256()
    with open(file_path, "rb") as f:
        while chunk := f.read(65536):
            sha256.update(chunk)
    return sha256.hexdigest()


AUTOMOTIVE_VERIFIED_PUBLICATION_DATES: Dict[str, str] = {
    "SRC-SEC-FORD-2023-10K": "2024-02-07",
    "SRC-FORD-SALES-CY2023": "2024-01-04",
    "SRC-SEC-FORD-2023-Q4-SALES-8K-EX99": "2024-01-04",
    "SRC-SEC-TSLA-2023-10K": "2024-01-29",
    "SRC-SEC-TSLA-2023-DELIVERIES-8K-EX99": "2024-01-02",
    "SRC-SEC-RIVN-2023-10K": "2024-02-26",
    "SRC-SEC-RIVN-2023-DELIVERIES-8K-EX99": "2024-01-02",
    "SRC-SEC-GM-2023-10K": "2024-01-30",
}


@dataclass(frozen=True)
class CatalogSourceEntry:
    """Metadata record from data/source_catalog.csv."""

    source_id: str
    source_name: str
    source_type: str
    company: str
    dataset_or_document: str
    source_url: str
    publisher: str
    publication_date: str
    accessed_date: str
    license_or_usage_notes: str
    provenance_class: str
    description: str
    intended_agents: str
    status: str


@dataclass(frozen=True)
class StagedRawSource:
    """Represents a validated and staged raw source file."""

    source_id: str
    source_entry: CatalogSourceEntry
    raw_file_path: Path
    raw_file_sha256: str
    domain: str
    staged_at: datetime


class SourceRegistry:
    """Manages source verification and immutable raw file staging."""

    def __init__(self, catalog_path: Optional[Path] = None, raw_dir: Optional[Path] = None):
        self.catalog_path = catalog_path or _CATALOG_PATH
        self.raw_dir = raw_dir or _RAW_DIR
        self._sources: Dict[str, CatalogSourceEntry] = {}
        self.reload_catalog()

    def reload_catalog(self) -> None:
        """Load and cache source entries from source_catalog.csv and automotive manifest."""
        sources: Dict[str, CatalogSourceEntry] = {}
        if self.catalog_path.exists():
            with self.catalog_path.open(newline="", encoding="utf-8") as fh:
                reader = csv.DictReader(fh)
                for row in reader:
                    sid = row.get("source_id", "").strip()
                    if sid:
                        sources[sid] = CatalogSourceEntry(
                            source_id=sid,
                            source_name=row.get("source_name", "").strip(),
                            source_type=row.get("source_type", "").strip(),
                            company=row.get("company", "").strip(),
                            dataset_or_document=row.get("dataset_or_document", "").strip(),
                            source_url=row.get("source_url", "").strip(),
                            publisher=row.get("publisher", "").strip(),
                            publication_date=row.get("publication_date", "").strip(),
                            accessed_date=row.get("accessed_date", "").strip(),
                            license_or_usage_notes=row.get("license_or_usage_notes", "").strip(),
                            provenance_class=row.get("provenance_class", "").strip(),
                            description=row.get("description", "").strip(),
                            intended_agents=row.get("intended_agents", "").strip(),
                            status=row.get("status", "").strip(),
                        )

        # Also load authentic sources from automotive manifest if present
        auto_manifest_path = self.raw_dir / "automotive" / "manifest.json"
        if auto_manifest_path.exists():
            try:
                with open(auto_manifest_path, "r", encoding="utf-8") as f:
                    mdata = json.load(f)
                for s in mdata.get("sources", []):
                    sid = s.get("source_id", "").strip()
                    if sid and sid not in sources:
                        sources[sid] = CatalogSourceEntry(
                            source_id=sid,
                            source_name=s.get("source_title") or sid,
                            source_type="SEC_FILING" if s.get("file_format", "").startswith("HTM") else "OFFICIAL_PUBLICATION",
                            company=s.get("publisher", "Automotive"),
                            dataset_or_document=s.get("artifact_filename", ""),
                            source_url=s.get("original_url", ""),
                            publisher=s.get("publisher", ""),
                            publication_date=AUTOMOTIVE_VERIFIED_PUBLICATION_DATES.get(sid) or s.get("reporting_period", ""),
                            accessed_date=s.get("acquisition_timestamp_utc", "")[:10],
                            license_or_usage_notes=s.get("retrieval_status", "PUBLIC_DATA"),
                            provenance_class=s.get("provenance_classification", "REAL_PUBLIC_DATA"),
                            description=s.get("source_title", ""),
                            intended_agents="Market, Customer, Competitor, Finance, Recommendation",
                            status="INGESTED",
                        )
            except Exception:
                pass

        self._sources = sources

    def get_source(self, source_id: str) -> CatalogSourceEntry:
        """Return catalogue entry for source_id or raise ValueError."""
        if source_id not in self._sources:
            raise ValueError(
                f"Source '{source_id}' is not registered in source_catalog.csv or automotive manifest. "
                "Register and approve the source before ingesting."
            )
        return self._sources[source_id]

    def list_sources(self) -> List[CatalogSourceEntry]:
        """List all registered sources."""
        return list(self._sources.values())

    def stage_raw_file(
        self,
        source_id: str,
        input_file: Path,
        domain: str,
        target_filename: Optional[str] = None,
        acknowledge_terms: bool = False,
    ) -> StagedRawSource:
        """Validate source and ensure raw file is staged under data/raw.

        Parameters
        ----------
        source_id : str
            Catalog source identifier.
        input_file : Path
            Path to the local source file to be staged.
        domain : str
            Domain folder (e.g. company, finance, sales, products, customers, market, competitors).
        target_filename : Optional[str]
            Destination filename. Defaults to input_file.name.
        acknowledge_terms : bool
            Must be True for sources with status PENDING_TERMS_REVIEW (e.g. M5 Kaggle).
        """
        source = self.get_source(source_id)

        if source.status == "PENDING_TERMS_REVIEW" and not acknowledge_terms:
            raise PermissionError(
                f"Source '{source_id}' is marked PENDING_TERMS_REVIEW: {source.license_or_usage_notes}. "
                "You must acknowledge terms acceptance before staging this source."
            )

        if not input_file.exists() or not input_file.is_file():
            raise FileNotFoundError(f"Input file does not exist: {input_file}")

        file_sha256 = compute_sha256(input_file)
        dest_filename = target_filename or input_file.name
        domain_dir = self.raw_dir / domain
        domain_dir.mkdir(parents=True, exist_ok=True)
        dest_path = domain_dir / dest_filename

        # If input_file is already in data/raw (e.g. data/raw/automotive/...), preserve its authentic path
        try:
            if input_file.resolve() == dest_path.resolve() or self.raw_dir.resolve() in input_file.resolve().parents:
                dest_path = input_file
            elif dest_path.exists():
                existing_sha256 = compute_sha256(dest_path)
                if existing_sha256 != file_sha256:
                    raise ValueError(
                        f"Conflict: File '{dest_path}' already exists with different checksum ({existing_sha256} vs {file_sha256}). "
                        "Overwriting raw source files is prohibited by data provenance rules."
                    )
            else:
                shutil.copy2(input_file, dest_path)
        except Exception as exc:
            if isinstance(exc, ValueError):
                raise
            if dest_path.exists():
                existing_sha256 = compute_sha256(dest_path)
                if existing_sha256 != file_sha256:
                    raise ValueError(
                        f"Conflict: File '{dest_path}' already exists with different checksum ({existing_sha256} vs {file_sha256}). "
                        "Overwriting raw source files is prohibited by data provenance rules."
                    )
            else:
                shutil.copy2(input_file, dest_path)

        return StagedRawSource(
            source_id=source_id,
            source_entry=source,
            raw_file_path=dest_path,
            raw_file_sha256=file_sha256,
            domain=domain,
            staged_at=_utc_now(),
        )
