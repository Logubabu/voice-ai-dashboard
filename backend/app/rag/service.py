"""RAG ingestion, Qdrant optional adapter, and tenant-scoped semantic retrieval."""

import hashlib
import math
from pathlib import Path
from typing import Any

import httpx
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.constants import DocumentStatus
from app.models.knowledge import Document, DocumentChunk
from app.providers.embeddings.providers import build_embedding_provider
from app.rag.parsers import chunk_text, extract_text_from_file


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """Compute safe cosine similarity between two equal-length vectors."""
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b, strict=False))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


async def _upsert_qdrant(chunks: list[DocumentChunk], org_id: str, kb_id: str) -> None:
    settings = get_settings()
    if not settings.qdrant_enabled:
        return
    collection = f"mithra_org_{org_id.replace('-', '_')}"
    headers: dict[str, str] = {"Content-Type": "application/json"}
    if settings.qdrant_api_key:
        headers["api-key"] = settings.qdrant_api_key
    points = [
        {
            "id": chunk.id,
            "vector": chunk.embedding,
            "payload": {
                "organization_id": org_id,
                "knowledge_base_id": kb_id,
                "document_id": chunk.document_id,
                "content": chunk.content,
            },
        }
        for chunk in chunks
        if chunk.embedding
    ]
    if not points:
        return
    dim = len(points[0]["vector"])  # type: ignore[arg-type]
    async with httpx.AsyncClient(timeout=15.0) as client:
        await client.put(
            f"{settings.qdrant_url.rstrip('/')}/collections/{collection}",
            headers=headers,
            json={"vectors": {"size": dim, "distance": "Cosine"}},
        )
        resp = await client.put(
            f"{settings.qdrant_url.rstrip('/')}/collections/{collection}/points",
            headers=headers,
            json={"points": points},
        )
        resp.raise_for_status()


def compute_sha256(content: bytes) -> str:
    """Return SHA-256 hex digest for duplicate upload detection."""
    return hashlib.sha256(content).hexdigest()


async def ingest_document(session: AsyncSession, document: Document) -> Document:
    """Extract, chunk, embed, and store a document's chunks without random fake vectors."""
    document.status = DocumentStatus.PROCESSING
    document.error_message = None
    await session.flush()

    try:
        text = extract_text_from_file(Path(document.storage_path), document.file_type)
        slices = chunk_text(text)
        if not slices:
            document.status = DocumentStatus.FAILED
            document.error_message = "No readable text could be extracted from document."
            await session.commit()
            return document

        embedder = build_embedding_provider()
        vectors = await embedder.embed(slices)

        await session.execute(delete(DocumentChunk).where(DocumentChunk.document_id == document.id))
        created_chunks: list[DocumentChunk] = []
        for idx, (slice_text, vector) in enumerate(zip(slices, vectors, strict=True)):
            chunk = DocumentChunk(
                organization_id=document.organization_id,
                knowledge_base_id=document.knowledge_base_id,
                document_id=document.id,
                chunk_index=idx,
                content=slice_text,
                embedding=vector,
                metadata_json={"filename": document.filename, "chunk_index": idx},
            )
            session.add(chunk)
            created_chunks.append(chunk)

        await session.flush()
        try:
            await _upsert_qdrant(
                created_chunks, document.organization_id, document.knowledge_base_id
            )
        except Exception as qdrant_exc:
            document.error_message = f"Stored in PostgreSQL; Qdrant sync warning: {qdrant_exc}"

        document.chunk_count = len(created_chunks)
        document.status = DocumentStatus.READY
        await session.commit()
        return document
    except Exception as exc:
        document.status = DocumentStatus.FAILED
        document.error_message = str(exc)[:500]
        await session.commit()
        return document


async def search_knowledge_bases(
    session: AsyncSession,
    *,
    organization_id: str,
    knowledge_base_ids: list[str],
    query: str,
    top_k: int = 5,
) -> list[dict[str, Any]]:
    """Retrieve top-k tenant-scoped knowledge base chunks with source citations."""
    if not knowledge_base_ids or not query.strip():
        return []
    embedder = build_embedding_provider()
    query_vec = (await embedder.embed([query]))[0]

    stmt = (
        select(DocumentChunk, Document.filename)
        .join(Document, Document.id == DocumentChunk.document_id)
        .where(
            DocumentChunk.organization_id == organization_id,
            DocumentChunk.knowledge_base_id.in_(knowledge_base_ids),
            Document.status == DocumentStatus.READY,
        )
    )
    rows = (await session.execute(stmt)).all()
    scored: list[tuple[float, DocumentChunk, str]] = []
    for chunk, filename in rows:
        if chunk.embedding:
            score = cosine_similarity(query_vec, list(chunk.embedding))
            scored.append((score, chunk, filename))
    scored.sort(key=lambda item: item[0], reverse=True)
    return [
        {
            "chunk_id": chunk.id,
            "document_id": chunk.document_id,
            "filename": filename,
            "score": round(score, 4),
            "content": chunk.content,
        }
        for score, chunk, filename in scored[:top_k]
    ]
