"""Knowledge Base & RAG document ingestion, dedupe, reprocessing, and search endpoints."""

import uuid
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, File, UploadFile
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthContext, get_auth_context
from app.core.config import get_settings
from app.core.constants import ALLOWED_DOCUMENT_EXTENSIONS, DocumentStatus
from app.core.errors import AppError, ConflictError, NotFoundError
from app.database.session import get_db, get_session_factory
from app.models.knowledge import Document, KnowledgeBase
from app.rag.service import compute_sha256, ingest_document, search_knowledge_bases
from app.schemas.platform import (
    DocumentResponse,
    KnowledgeBaseCreateRequest,
    KnowledgeBaseResponse,
    KnowledgeBaseUpdateRequest,
    SearchCitation,
    SearchKnowledgeRequest,
)

router = APIRouter(prefix="/knowledge-bases", tags=["knowledge-bases"])


async def _get_org_kb(db: AsyncSession, org_id: str, kb_id: str) -> KnowledgeBase:
    kb = (
        await db.execute(
            select(KnowledgeBase).where(
                KnowledgeBase.id == kb_id, KnowledgeBase.organization_id == org_id
            )
        )
    ).scalar_one_or_none()
    if kb is None:
        raise NotFoundError("Knowledge base")
    return kb


async def _background_ingest(document_id: str) -> None:
    async with get_session_factory()() as session:
        doc = (
            await session.execute(select(Document).where(Document.id == document_id))
        ).scalar_one_or_none()
        if doc is not None:
            await ingest_document(session, doc)


@router.get("/", response_model=list[KnowledgeBaseResponse])
async def list_knowledge_bases(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[KnowledgeBaseResponse]:
    stmt = (
        select(KnowledgeBase, func.count(Document.id))
        .outerjoin(Document, Document.knowledge_base_id == KnowledgeBase.id)
        .where(KnowledgeBase.organization_id == ctx.organization.id)
        .group_by(KnowledgeBase.id)
        .order_by(KnowledgeBase.created_at.desc())
    )
    rows = (await db.execute(stmt)).all()
    results: list[KnowledgeBaseResponse] = []
    for kb, count in rows:
        item = KnowledgeBaseResponse.model_validate(kb)
        item.document_count = int(count or 0)
        results.append(item)
    return results


@router.post("/", response_model=KnowledgeBaseResponse, status_code=201)
async def create_knowledge_base(
    payload: KnowledgeBaseCreateRequest,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> KnowledgeBaseResponse:
    kb = KnowledgeBase(
        organization_id=ctx.organization.id,
        owner_user_id=ctx.user_id,
        agent_id=payload.agent_id,
        name=payload.name.strip(),
        description=payload.description,
        visibility=payload.visibility,
    )
    db.add(kb)
    await db.commit()
    return KnowledgeBaseResponse.model_validate(kb)


@router.patch("/{kb_id}", response_model=KnowledgeBaseResponse)
async def update_knowledge_base(
    kb_id: str,
    payload: KnowledgeBaseUpdateRequest,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> KnowledgeBaseResponse:
    kb = await _get_org_kb(db, ctx.organization.id, kb_id)
    for field in ("name", "description", "visibility", "agent_id"):
        val = getattr(payload, field)
        if val is not None:
            setattr(kb, field, val)
    await db.commit()
    return KnowledgeBaseResponse.model_validate(kb)


@router.delete("/{kb_id}")
async def delete_knowledge_base(
    kb_id: str,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    kb = await _get_org_kb(db, ctx.organization.id, kb_id)
    await db.delete(kb)
    await db.commit()
    return {"message": "Knowledge base deleted."}


@router.get("/{kb_id}/documents", response_model=list[DocumentResponse])
async def list_documents(
    kb_id: str,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[DocumentResponse]:
    await _get_org_kb(db, ctx.organization.id, kb_id)
    rows = (
        (
            await db.execute(
                select(Document)
                .where(
                    Document.knowledge_base_id == kb_id,
                    Document.organization_id == ctx.organization.id,
                )
                .order_by(Document.created_at.desc())
            )
        )
        .scalars()
        .all()
    )
    return [DocumentResponse.model_validate(r) for r in rows]


@router.post("/{kb_id}/documents", response_model=DocumentResponse, status_code=201)
async def upload_document(
    kb_id: str,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> DocumentResponse:
    """Validate, deduplicate (SHA-256), store safely by UUID, and ingest in background."""
    await _get_org_kb(db, ctx.organization.id, kb_id)
    original_name = Path(file.filename or "document.txt").name
    ext = Path(original_name).suffix.lower()
    if ext not in ALLOWED_DOCUMENT_EXTENSIONS:
        allowed_str = ", ".join(sorted(ALLOWED_DOCUMENT_EXTENSIONS))
        raise AppError(
            "INVALID_FILE_TYPE",
            f"Unsupported extension '{ext}'. Allowed: {allowed_str}.",
            400,
        )
    content = await file.read()
    settings = get_settings()
    if not content:
        raise AppError("EMPTY_FILE", "Uploaded file is empty.", 400)
    if len(content) > settings.max_upload_bytes:
        raise AppError(
            "FILE_TOO_LARGE",
            f"File exceeds {settings.max_upload_size_mb} MB limit.",
            413,
        )

    digest = compute_sha256(content)
    dup = (
        await db.execute(
            select(Document.id).where(
                Document.knowledge_base_id == kb_id, Document.content_hash == digest
            )
        )
    ).scalar_one_or_none()
    if dup:
        raise ConflictError("Duplicate document already exists in this knowledge base.")

    storage_dir = Path(settings.local_storage_path) / "documents" / ctx.organization.id
    storage_dir.mkdir(parents=True, exist_ok=True)
    safe_path = storage_dir / f"{uuid.uuid4()}{ext}"
    safe_path.write_bytes(content)

    doc = Document(
        organization_id=ctx.organization.id,
        knowledge_base_id=kb_id,
        filename=original_name,
        file_type=ext,
        file_size_bytes=len(content),
        content_hash=digest,
        storage_path=str(safe_path),
        status=DocumentStatus.PENDING,
    )
    db.add(doc)
    await db.commit()
    background_tasks.add_task(_background_ingest, doc.id)
    return DocumentResponse.model_validate(doc)


@router.post("/{kb_id}/documents/{doc_id}/reprocess", response_model=DocumentResponse)
async def reprocess_document(
    kb_id: str,
    doc_id: str,
    background_tasks: BackgroundTasks,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> DocumentResponse:
    doc = (
        await db.execute(
            select(Document).where(
                Document.id == doc_id,
                Document.knowledge_base_id == kb_id,
                Document.organization_id == ctx.organization.id,
            )
        )
    ).scalar_one_or_none()
    if doc is None:
        raise NotFoundError("Document")
    doc.status = DocumentStatus.PENDING
    await db.commit()
    background_tasks.add_task(_background_ingest, doc.id)
    return DocumentResponse.model_validate(doc)


@router.delete("/{kb_id}/documents/{doc_id}")
async def delete_document(
    kb_id: str,
    doc_id: str,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    doc = (
        await db.execute(
            select(Document).where(
                Document.id == doc_id,
                Document.knowledge_base_id == kb_id,
                Document.organization_id == ctx.organization.id,
            )
        )
    ).scalar_one_or_none()
    if doc is None:
        raise NotFoundError("Document")
    path = Path(doc.storage_path)
    if path.exists():
        path.unlink()
    await db.delete(doc)
    await db.commit()
    return {"message": "Document deleted."}


@router.post("/{kb_id}/search", response_model=list[SearchCitation])
async def search_kb(
    kb_id: str,
    payload: SearchKnowledgeRequest,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[SearchCitation]:
    await _get_org_kb(db, ctx.organization.id, kb_id)
    hits = await search_knowledge_bases(
        db,
        organization_id=ctx.organization.id,
        knowledge_base_ids=[kb_id],
        query=payload.query,
        top_k=payload.top_k,
    )
    return [SearchCitation(**h) for h in hits]
