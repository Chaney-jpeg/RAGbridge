"""Document extraction and provenance-preserving token chunking."""

import io
import zipfile
from dataclasses import dataclass
from typing import Any

import pymupdf
import tiktoken
from docx import Document as DocxDocument

PARSER_VERSION = "ragbridge-parser-v1"
CHUNKING_VERSION = "token-700-overlap-100-v2"


class IngestionFailure(Exception):
    """Expected, safe-to-report ingestion failure."""

    def __init__(self, code: str, *, retryable: bool = False) -> None:
        super().__init__(code)
        self.code = code
        self.retryable = retryable


@dataclass(frozen=True, slots=True)
class ExtractedSegment:
    text: str
    provenance: dict[str, Any]


@dataclass(frozen=True, slots=True)
class TextChunk:
    index: int
    text: str
    provenance: list[dict[str, Any]]


def extract_pdf(payload: bytes) -> list[ExtractedSegment]:
    try:
        with pymupdf.open(stream=payload, filetype="pdf") as document:  # type: ignore[no-untyped-call]
            if document.is_encrypted:
                raise IngestionFailure("encrypted_document")
            if document.page_count > 500:
                raise IngestionFailure("document_page_limit_exceeded")
            segments = [
                ExtractedSegment(text=page.get_text(), provenance={"type": "page", "page": number})
                for number, page in enumerate(document, start=1)
            ]
    except IngestionFailure:
        raise
    except Exception as error:
        raise IngestionFailure("document_parse_failed") from error
    return segments


def extract_docx(payload: bytes) -> list[ExtractedSegment]:
    try:
        with zipfile.ZipFile(io.BytesIO(payload)) as archive:
            members = archive.infolist()
            if (
                len(members) > 1000
                or sum(member.file_size for member in members) > 50 * 1024 * 1024
                or "word/document.xml" not in archive.namelist()
            ):
                raise IngestionFailure("invalid_document")
        document = DocxDocument(io.BytesIO(payload))
    except IngestionFailure:
        raise
    except Exception as error:
        raise IngestionFailure("document_parse_failed") from error

    segments: list[ExtractedSegment] = []
    section = "Document"
    for number, paragraph in enumerate(document.paragraphs, start=1):
        text = " ".join(paragraph.text.split())
        if not text:
            continue
        style_name = paragraph.style.name if paragraph.style else ""
        if style_name.startswith("Heading"):
            section = text[:255]
        segments.append(
            ExtractedSegment(
                text=text,
                provenance={"type": "section", "title": section, "paragraph": number},
            )
        )
    return segments


def extract_document(payload: bytes, mime_type: str) -> list[ExtractedSegment]:
    if mime_type == "application/pdf":
        segments = extract_pdf(payload)
    elif mime_type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
        segments = extract_docx(payload)
    else:
        raise IngestionFailure("unsupported_document_type")
    if not any(segment.text.strip() for segment in segments):
        raise IngestionFailure("no_extractable_text")
    return segments


def chunk_segments(
    segments: list[ExtractedSegment], *, max_tokens: int = 700, overlap_tokens: int = 100
) -> list[TextChunk]:
    if max_tokens <= 0 or overlap_tokens < 0 or overlap_tokens >= max_tokens:
        raise ValueError("Chunk limits must be positive and overlap smaller than chunk size.")

    encoding = tiktoken.get_encoding("cl100k_base")
    tokens: list[int] = []
    token_provenance: list[dict[str, Any]] = []
    for segment in segments:
        text = " ".join(segment.text.split())
        if not text:
            continue
        # Keep a break between segments so words at their edges are not joined.
        segment_tokens = encoding.encode(f"\n{text}" if tokens else text)
        tokens.extend(segment_tokens)
        token_provenance.extend([segment.provenance] * len(segment_tokens))

    chunks: list[TextChunk] = []
    start = 0
    while start < len(tokens):
        end = min(start + max_tokens, len(tokens))
        provenance: list[dict[str, Any]] = []
        seen: set[tuple[tuple[str, Any], ...]] = set()
        for item in token_provenance[start:end]:
            key = tuple(sorted(item.items()))
            if key not in seen:
                seen.add(key)
                provenance.append(item)
        text = encoding.decode(tokens[start:end]).strip()
        if text:
            chunks.append(TextChunk(index=len(chunks), text=text, provenance=provenance))
        if end == len(tokens):
            break
        start = end - overlap_tokens
    return chunks
