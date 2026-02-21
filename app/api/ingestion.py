
import io
import PyPDF2
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.database import get_db
from app.models.db_models import DocumentRecord
from app.models.response_models import DocumentDetailResponse, DocumentListItem, IngestionResponse
from app.services.chunking_service import ChunkingService
from app.services.embedding_service import EmbeddingService
from app.services.vector_service import VectorService

router = APIRouter(prefix="/documents", tags=["Document Ingestion"])

ALLOWED_EXTENSIONS = {".pdf", ".txt"}
MAX_FILE_SIZE      = 10 * 1024 * 1024   # 10 MB
EMBED_BATCH_SIZE   = 8                   


@router.post("/upload", response_model=IngestionResponse, status_code=201)
async def upload_document(
    file: UploadFile    = File(..., description="PDF or TXT file"),
    strategy: str       = Form(default="fixed", description="'fixed' or 'semantic'"),
    db: AsyncSession    = Depends(get_db),
):
   
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(400, f"Only .pdf and .txt files allowed. Got: '{suffix}'")
    if strategy not in ("fixed", "semantic"):
        raise HTTPException(400, "strategy must be 'fixed' or 'semantic'")

    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(400, "Uploaded file is empty.")
    if len(file_bytes) > MAX_FILE_SIZE:
        raise HTTPException(413, "File too large. Max 10 MB.")

    doc = DocumentRecord(
        filename       = file.filename,
        file_type      = suffix.lstrip("."),
        chunk_strategy = strategy,
        status         = "processing",
    )
    db.add(doc)
    await db.commit()
    await db.refresh(doc)

    try:
        text = _extract_text(file.filename, file_bytes)
        if not text.strip():
            raise ValueError("No text could be extracted from this file.")

        chunks = ChunkingService.chunk(text, strategy)
        if not chunks:
            raise ValueError("Chunking produced no results.")

        all_vectors = []
        chunk_texts = [c.text for c in chunks]

        for i in range(0, len(chunk_texts), EMBED_BATCH_SIZE):
            batch   = chunk_texts[i : i + EMBED_BATCH_SIZE]
            vectors = await EmbeddingService.embed_many(batch)
            all_vectors.extend(vectors)

        payloads = [
            {
                "document_id": doc.id,
                "filename":    file.filename,
                "chunk_index": chunk.index,
                "text":        chunk.text,
                "token_count": chunk.token_count,
            }
            for chunk in chunks
        ]

        await VectorService.save(all_vectors, payloads)

        doc.total_chunks = len(chunks)
        doc.status       = "ready"
        await db.commit()

    except Exception as e:
        doc.status = "failed"
        await db.commit()
        raise HTTPException(500, f"Ingestion failed: {str(e)}")

    return IngestionResponse(
        document_id  = doc.id,
        filename     = doc.filename,
        strategy     = strategy,
        total_chunks = doc.total_chunks,
        status       = doc.status,
        message      = f"Successfully ingested {doc.total_chunks} chunks.",
    )


@router.get("/", response_model=list[DocumentListItem])
async def list_documents(db: AsyncSession = Depends(get_db)):
    """Return all ingested documents, newest first."""
    result = await db.execute(select(DocumentRecord).order_by(DocumentRecord.created_at.desc()))
    return [DocumentListItem.model_validate(d) for d in result.scalars().all()]


@router.get("/{document_id}", response_model=DocumentDetailResponse)
async def get_document(document_id: str, db: AsyncSession = Depends(get_db)):
    """Get details for one document."""
    result = await db.execute(select(DocumentRecord).where(DocumentRecord.id == document_id))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(404, f"Document '{document_id}' not found.")
    return DocumentDetailResponse.model_validate(doc)


@router.delete("/{document_id}", status_code=204)
async def delete_document(document_id: str, db: AsyncSession = Depends(get_db)):
    """Delete document from SQLite and remove its vectors from Qdrant."""
    result = await db.execute(select(DocumentRecord).where(DocumentRecord.id == document_id))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(404, f"Document '{document_id}' not found.")

    await VectorService.delete_by_document(document_id)
    await db.delete(doc)
    await db.commit()


def _extract_text(filename: str, file_bytes: bytes) -> str:
    suffix = Path(filename or "").suffix.lower()

    if suffix == ".txt":
        return file_bytes.decode("utf-8", errors="replace").strip()

    elif suffix == ".pdf":
        reader = PyPDF2.PdfReader(io.BytesIO(file_bytes))
        pages  = [page.extract_text() for page in reader.pages]
        pages  = [p.strip() for p in pages if p and p.strip()]
        if not pages:
            raise ValueError("PDF contained no extractable text.")
        return "\n\n".join(pages)

    raise ValueError(f"Unsupported file type: '{suffix}'")