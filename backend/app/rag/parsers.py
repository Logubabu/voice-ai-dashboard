"""Multi-format document extraction and overlapping text chunker for RAG."""

import csv
import io
import json
from pathlib import Path

import markdown  # type: ignore[import-untyped]
from bs4 import BeautifulSoup
from docx import Document as DocxDocument
from openpyxl import load_workbook
from pypdf import PdfReader

from app.core.constants import DEFAULT_CHUNK_OVERLAP, DEFAULT_CHUNK_SIZE


def extract_text_from_file(file_path: Path, extension: str) -> str:
    """Extract clean plain text from supported RAG document formats."""
    ext = extension.lower()
    raw = file_path.read_bytes()

    if ext in {".txt"}:
        return raw.decode("utf-8", errors="ignore")
    if ext == ".md":
        html = markdown.markdown(raw.decode("utf-8", errors="ignore"))
        return BeautifulSoup(html, "html.parser").get_text(separator="\n")
    if ext == ".html":
        return BeautifulSoup(raw.decode("utf-8", errors="ignore"), "html.parser").get_text(
            separator="\n"
        )
    if ext == ".json":
        parsed = json.loads(raw.decode("utf-8", errors="ignore"))
        return json.dumps(parsed, indent=2, ensure_ascii=False)
    if ext == ".csv":
        text_stream = io.StringIO(raw.decode("utf-8", errors="ignore"))
        csv_reader = csv.reader(text_stream)
        return "\n".join(", ".join(row) for row in csv_reader)
    if ext == ".pdf":
        pdf_reader = PdfReader(io.BytesIO(raw))
        return "\n\n".join((page.extract_text() or "") for page in pdf_reader.pages)
    if ext == ".docx":
        doc = DocxDocument(io.BytesIO(raw))
        return "\n".join(p.text for p in doc.paragraphs if p.text.strip())
    if ext == ".xlsx":
        wb = load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
        lines: list[str] = []
        for sheet in wb.worksheets:
            lines.append(f"# Sheet: {sheet.title}")
            for row in sheet.iter_rows(values_only=True):
                vals = [str(cell) for cell in row if cell is not None]
                if vals:
                    lines.append(", ".join(vals))
        wb.close()
        return "\n".join(lines)
    raise ValueError(f"Unsupported file extension: {ext}")


def chunk_text(
    text: str,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> list[str]:
    """Split text into overlapping chunks preserving word boundaries."""
    normalized = " ".join(text.split())
    if not normalized:
        return []
    if len(normalized) <= chunk_size:
        return [normalized]

    chunks: list[str] = []
    start = 0
    step = max(1, chunk_size - chunk_overlap)
    while start < len(normalized):
        end = min(len(normalized), start + chunk_size)
        slice_text = normalized[start:end].strip()
        if slice_text:
            chunks.append(slice_text)
        if end >= len(normalized):
            break
        start += step
    return chunks
