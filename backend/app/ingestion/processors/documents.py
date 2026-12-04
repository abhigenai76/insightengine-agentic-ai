"""Document text extraction and semantic chunking processor for InsightEngine.

Supports PDF and TXT documents.
Preserves page boundaries, source identifiers, and provenance metadata on every chunk.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

from pypdf import PdfReader


def compute_content_hash(text: str) -> str:
    """Compute deterministic SHA-256 hash of normalized chunk text for deduplication."""
    normalized = re.sub(r"\s+", " ", text).strip().encode("utf-8")
    return hashlib.sha256(normalized).hexdigest()


@dataclass
class ExtractedPage:
    """Represents text extracted from a single document page."""

    page_number: int
    text: str


@dataclass
class ExtractedDocument:
    """Represents a fully extracted document."""

    document_id: str
    source_id: str
    title: str
    file_format: str
    page_count: int
    pages: List[ExtractedPage]
    provenance_class: str
    domain: str
    industry: str = "retail"


@dataclass
class ProcessedChunk:
    """A semantic text chunk prepared for vector indexing and database storage."""

    chunk_id: str
    document_id: str
    source_id: str
    chunk_index: int
    page_number: Optional[int]
    text_content: str
    token_count: int
    provenance_class: str
    domain: str
    industry: str = "retail"
    content_hash: str = ""


class DocumentProcessor:
    """Extracts text and generates provenance-aware chunks from PDF/TXT/HTML files."""

    @classmethod
    def extract_from_pdf(
        cls,
        file_path: Path,
        document_id: str,
        source_id: str,
        title: str,
        provenance_class: str,
        domain: str,
        industry: str = "retail",
    ) -> ExtractedDocument:
        """Extract text page-by-page from a PDF file."""
        if not file_path.exists():
            raise FileNotFoundError(f"PDF file not found: {file_path}")

        reader = PdfReader(str(file_path))
        pages: List[ExtractedPage] = []

        for idx, page in enumerate(reader.pages, start=1):
            page_text = page.extract_text() or ""
            # Clean excessive whitespace
            cleaned = re.sub(r"[ \t]+", " ", page_text).strip()
            pages.append(ExtractedPage(page_number=idx, text=cleaned))

        return ExtractedDocument(
            document_id=document_id,
            source_id=source_id,
            title=title,
            file_format="PDF",
            page_count=len(pages),
            pages=pages,
            provenance_class=provenance_class,
            domain=domain,
            industry=industry,
        )

    @classmethod
    def extract_from_text(
        cls,
        file_path: Path,
        document_id: str,
        source_id: str,
        title: str,
        provenance_class: str,
        domain: str,
        industry: str = "retail",
    ) -> ExtractedDocument:
        """Extract text from a plain text file."""
        if not file_path.exists():
            raise FileNotFoundError(f"Text file not found: {file_path}")

        text = file_path.read_text(encoding="utf-8")
        cleaned = re.sub(r"[ \t]+", " ", text).strip()

        return ExtractedDocument(
            document_id=document_id,
            source_id=source_id,
            title=title,
            file_format="TXT",
            page_count=1,
            pages=[ExtractedPage(page_number=1, text=cleaned)],
            provenance_class=provenance_class,
            domain=domain,
            industry=industry,
        )

    @classmethod
    def extract_from_html(
        cls,
        file_path: Path,
        document_id: str,
        source_id: str,
        title: str,
        provenance_class: str,
        domain: str,
        industry: str = "retail",
    ) -> ExtractedDocument:
        """Extract text page-by-page from an HTML document preserving page-breaks."""
        if not file_path.exists():
            raise FileNotFoundError(f"HTML file not found: {file_path}")

        content = file_path.read_text(encoding="utf-8", errors="ignore")
        # Split by hr page-break if present
        if re.search(r'<hr\s+style="page-break-after:always"', content, re.IGNORECASE):
            raw_pages = re.split(r'<hr\s+style="page-break-after:always"[^>]*>', content, flags=re.IGNORECASE)
        else:
            raw_pages = [content]

        from html.parser import HTMLParser

        class HtmlPageParser(HTMLParser):
            def __init__(self):
                super().__init__()
                self.text_parts = []
                self.skip_tags = {"script", "style", "head", "title", "ix:header", "ix:hidden"}
                self.in_skip = 0
                self.block_tags = {"p", "div", "tr", "table", "h1", "h2", "h3", "h4", "h5", "h6", "li", "br"}

            def handle_starttag(self, tag, attrs):
                if tag.lower() in self.skip_tags:
                    self.in_skip += 1
                if tag.lower() in self.block_tags:
                    self.text_parts.append("\n")

            def handle_endtag(self, tag):
                if tag.lower() in self.skip_tags:
                    self.in_skip = max(0, self.in_skip - 1)
                if tag.lower() in self.block_tags:
                    self.text_parts.append("\n")

            def handle_data(self, data):
                if self.in_skip == 0:
                    cleaned = data.strip()
                    if cleaned:
                        self.text_parts.append(data)

        pages: List[ExtractedPage] = []
        for idx, raw_page in enumerate(raw_pages, start=1):
            parser = HtmlPageParser()
            parser.feed(raw_page)
            raw_text = "".join(parser.text_parts)
            lines = [re.sub(r"[ \t]+", " ", line.strip()) for line in raw_text.splitlines()]
            cleaned_page = "\n".join(line for line in lines if line).strip()
            pages.append(ExtractedPage(page_number=idx, text=cleaned_page))

        return ExtractedDocument(
            document_id=document_id,
            source_id=source_id,
            title=title,
            file_format="HTM",
            page_count=len(pages),
            pages=pages,
            provenance_class=provenance_class,
            domain=domain,
            industry=industry,
        )

    @classmethod
    def chunk_document(
        cls,
        doc: ExtractedDocument,
        chunk_size: int = 600,
        chunk_overlap: int = 100,
    ) -> List[ProcessedChunk]:
        """Split document pages into deterministic chunks retaining page numbers and metadata."""
        chunks: List[ProcessedChunk] = []
        global_chunk_idx = 0
        doc_industry = getattr(doc, "industry", "retail")

        for page in doc.pages:
            text = page.text
            if not text:
                continue

            # Paragraph-aware or sliding character chunking
            start = 0
            text_len = len(text)

            while start < text_len:
                end = start + chunk_size

                # If we're not at the very end, try to snap to the nearest sentence or word boundary
                if end < text_len:
                    # Look for sentence boundary (. ! ?) within last 80 chars
                    search_zone = text[max(start, end - 80) : end + 20]
                    sentence_end = re.search(r"[.!?]\s", search_zone)
                    if sentence_end:
                        end = max(start, end - 80) + sentence_end.end()
                    else:
                        # Snap to space
                        last_space = text.rfind(" ", start, end)
                        if last_space > start:
                            end = last_space

                chunk_text = text[start:end].strip()
                if chunk_text:
                    token_estimate = max(1, len(chunk_text.split()))
                    chunk_id = f"{doc.document_id}-chk-{global_chunk_idx:04d}"
                    c_hash = compute_content_hash(chunk_text)
                    chunks.append(
                        ProcessedChunk(
                            chunk_id=chunk_id,
                            document_id=doc.document_id,
                            source_id=doc.source_id,
                            chunk_index=global_chunk_idx,
                            page_number=page.page_number,
                            text_content=chunk_text,
                            token_count=token_estimate,
                            provenance_class=doc.provenance_class,
                            domain=doc.domain,
                            industry=doc_industry,
                            content_hash=c_hash,
                        )
                    )
                    global_chunk_idx += 1

                if end >= text_len:
                    break
                start = max(start + 1, end - chunk_overlap)

        return chunks
