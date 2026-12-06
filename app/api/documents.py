
from datetime import date
from pathlib import Path
from uuid import uuid4
import mimetypes
import json

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    UploadFile,
    File,
    Form,
    Query,
    status
)
from fastapi.responses import FileResponse
from sqlalchemy import func
from sqlalchemy.orm import Session
from redis.exceptions import RedisError

from app.database.session import get_db
from app.models.document import Document
from app.models.user import User
from app.schemas.document import DocumentCreate, DocumentResponse
from app.core.dependencies import get_current_user
from app.core.redis import redis_client
from app.services.tasks import process_document


router = APIRouter(
    prefix="/documents",
    tags=["Documents"]
)


# Upload configuration
UPLOAD_DIR = Path(__file__).resolve().parents[2] / "uploads"

MAX_FILE_SIZE = 10 * 1024 * 1024

# Redis cache expiration: 5 minutes
CACHE_TTL = 300


ALLOWED_FILES = {
    ".pdf": ("application/pdf",),
    ".jpg": ("image/jpeg",),
    ".jpeg": ("image/jpeg",),
    ".png": ("image/png",),
    ".webp": ("image/webp",)
}


# Invalidate cached document lists for one user
async def clear_user_document_cache(user_id: int):

    cache_pattern = f"documents:list:user:{user_id}:*"

    try:
        keys = [
            key
            async for key in redis_client.scan_iter(
                match=cache_pattern
            )
        ]

        if keys:
            await redis_client.delete(*keys)

    except RedisError:
        # Database changes should not fail because of cache errors
        pass


# Validate file signature
def validate_file(content: bytes, extension: str) -> bool:

    if extension == ".pdf":
        return content.startswith(b"%PDF-")

    if extension in (".jpg", ".jpeg"):
        return content.startswith(b"\xff\xd8\xff")

    if extension == ".png":
        return content.startswith(b"\x89PNG\r\n\x1a\n")

    if extension == ".webp":
        return (
            len(content) >= 12
            and content.startswith(b"RIFF")
            and content[8:12] == b"WEBP"
        )

    return False


# CREATE: Create a document
@router.post(
    "/",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED
)
async def create_document(
    document_data: DocumentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    new_document = Document(
        title=document_data.title,
        document_type=document_data.document_type,
        description=document_data.description,
        document_date=document_data.document_date,
        owner_id=current_user.id
    )

    db.add(new_document)
    db.commit()
    db.refresh(new_document)

    await clear_user_document_cache(current_user.id)

    return new_document


# READ: Search, filter, sort and paginate current user's documents
@router.get(
    "/",
    response_model=list[DocumentResponse]
)
async def get_documents(
    search: str | None = Query(default=None),
    document_type: str | None = Query(default=None),
    sort_by: str = Query(
        default="date_desc",
        pattern="^(date_desc|date_asc|title_asc|title_desc)$"
    ),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    # Create a separate cache key for each user and query
    cache_key = (
        f"documents:list:user:{current_user.id}:"
        f"search:{search or ''}:"
        f"type:{document_type or ''}:"
        f"sort:{sort_by}:"
        f"page:{page}:"
        f"limit:{limit}"
    )

    # Try to get documents from Redis
    try:
        cached_data = await redis_client.get(cache_key)

        if cached_data is not None:
            try:
                cached_documents = json.loads(cached_data)

                print("Documents loaded from Redis cache")

                return [
                    DocumentResponse.model_validate(item)
                    for item in cached_documents
                ]

            except (json.JSONDecodeError, ValueError, TypeError):
                # Ignore invalid cached data
                await redis_client.delete(cache_key)

    except RedisError:
        # If Redis is unavailable, continue using PostgreSQL
        pass

    # Cache miss: Get documents from PostgreSQL
    print("Documents loaded from PostgreSQL")

    query = db.query(Document).filter(
        Document.owner_id == current_user.id
    )

    # Search by document title
    if search and search.strip():
        query = query.filter(
            Document.title.ilike(f"%{search.strip()}%")
        )

    # Filter by document type
    if document_type and document_type.strip():
        query = query.filter(
            Document.document_type.ilike(document_type.strip())
        )

    # Sorting
    if sort_by == "date_desc":
        query = query.order_by(
            Document.document_date.desc(),
            Document.id.desc()
        )

    elif sort_by == "date_asc":
        query = query.order_by(
            Document.document_date.asc(),
            Document.id.asc()
        )

    elif sort_by == "title_asc":
        query = query.order_by(
            Document.title.asc(),
            Document.id.asc()
        )

    elif sort_by == "title_desc":
        query = query.order_by(
            Document.title.desc(),
            Document.id.desc()
        )

    # Pagination
    offset = (page - 1) * limit

    documents = query.offset(
        offset
    ).limit(
        limit
    ).all()

    # Convert SQLAlchemy objects to JSON-compatible data
    serialized_documents = [
        DocumentResponse.model_validate(document).model_dump(
            mode="json"
        )
        for document in documents
    ]

    # Save documents in Redis for 5 minutes
    try:
        await redis_client.set(
            cache_key,
            json.dumps(
                serialized_documents,
                ensure_ascii=False
            ),
            ex=CACHE_TTL
        )

    except RedisError:
        # Return database results even if caching fails
        pass

    return documents



# READ: Get document statistics for current user
@router.get("/stats")
def get_document_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Get all documents belonging to the current user
    user_documents = db.query(Document).filter(
        Document.owner_id == current_user.id
    )

    # Count all documents
    total_documents = user_documents.count()

    # Count successfully processed documents
    processed_documents = user_documents.filter(
        Document.processing_status == "completed"
    ).count()

    # Count pending and currently processing documents
    processing_documents = user_documents.filter(
        Document.processing_status.in_(["pending", "processing"])
    ).count()

    # Count documents that have an AI summary
    ai_summaries = user_documents.filter(
        Document.ai_summary.isnot(None),
        Document.ai_summary != ""
    ).count()

    # Return statistics as JSON
    return {
        "total_documents": total_documents,
        "processed_documents": processed_documents,
        "processing_documents": processing_documents,
        "ai_summaries": ai_summaries
    }

# READ: Get one document belonging to current user
@router.get(
    "/{document_id}",
    response_model=DocumentResponse
)
def get_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    document = db.query(Document).filter(
        Document.id == document_id,
        Document.owner_id == current_user.id
    ).first()

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    return document


# UPLOAD: Upload a document file
@router.post(
    "/upload",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED
)
async def upload_document(
    title: str = Form(...),
    document_type: str = Form(...),
    document_date: date = Form(...),
    description: str | None = Form(None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    original_filename = Path(file.filename or "").name
    extension = Path(original_filename).suffix.lower()

    if extension not in ALLOWED_FILES:
        raise HTTPException(
            status_code=400,
            detail="File type not allowed"
        )

    if file.content_type not in ALLOWED_FILES[extension]:
        raise HTTPException(
            status_code=400,
            detail="Invalid content type"
        )

    content = await file.read(MAX_FILE_SIZE + 1)

    if not content:
        raise HTTPException(
            status_code=400,
            detail="Empty file"
        )

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail="File size exceeds 10 MB"
        )

    if not validate_file(content, extension):
        raise HTTPException(
            status_code=400,
            detail="Invalid file content"
        )

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    stored_filename = f"{uuid4().hex}{extension}"
    file_path = UPLOAD_DIR / stored_filename
    relative_file_path = f"uploads/{stored_filename}"

    # PDFs need background processing.
    # Images do not need text extraction.
    processing_status = (
        "pending"
        if extension == ".pdf"
        else "not_applicable"
    )

    try:
        # Save the uploaded file
        file_path.write_bytes(content)

        # Create the database record
        new_document = Document(
            title=title,
            document_type=document_type,
            description=description,
            document_date=document_date,
            status="uploaded",
            owner_id=current_user.id,
            file_path=relative_file_path,
            original_filename=original_filename,
            processing_status=processing_status
        )

        db.add(new_document)

        # Commit before sending the task to Celery.
        # The worker must be able to find this document.
        db.commit()
        db.refresh(new_document)

    except Exception:
        db.rollback()

        if file_path.exists():
            file_path.unlink()

        raise

    finally:
        await file.close()

    # Send PDF processing task to Celery
    if extension == ".pdf":
        try:
            process_document.delay(new_document.id)

        except Exception:
            # Keep the uploaded file and database record.
            # Only mark background processing as failed.
            new_document.processing_status = "failed"
            new_document.processing_error = (
                "Failed to queue document processing."
            )

            db.commit()
            db.refresh(new_document)

    # Invalidate this user's cached document lists
    await clear_user_document_cache(current_user.id)

    return new_document


# DOWNLOAD: Download a document owned by current user
@router.get("/{document_id}/download")
def download_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    document = db.query(Document).filter(
        Document.id == document_id,
        Document.owner_id == current_user.id
    ).first()

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    if not document.file_path:
        raise HTTPException(
            status_code=404,
            detail="This document has no attached file"
        )

    file_path = (
        UPLOAD_DIR.parent / document.file_path
    ).resolve()

    if not file_path.is_relative_to(UPLOAD_DIR.resolve()):
        raise HTTPException(
            status_code=404,
            detail="File not found"
        )

    if not file_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="File not found on server"
        )

    media_type, _ = mimetypes.guess_type(
        document.original_filename or ""
    )

    return FileResponse(
        path=file_path,
        filename=document.original_filename,
        media_type=media_type or "application/octet-stream"
    )


# UPDATE: Update a document
@router.put(
    "/{document_id}",
    response_model=DocumentResponse
)
async def update_document(
    document_id: int,
    document_data: DocumentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    document = db.query(Document).filter(
        Document.id == document_id,
        Document.owner_id == current_user.id
    ).first()

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    document.title = document_data.title
    document.document_type = document_data.document_type
    document.description = document_data.description
    document.document_date = document_data.document_date

    db.commit()
    db.refresh(document)

    await clear_user_document_cache(current_user.id)

    return document


# DELETE: Delete document and its physical file
@router.delete("/{document_id}")
async def delete_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    document = db.query(Document).filter(
        Document.id == document_id,
        Document.owner_id == current_user.id
    ).first()

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    file_deleted = False

    if document.file_path:
        file_path = (
            UPLOAD_DIR.parent / document.file_path
        ).resolve()

        if not file_path.is_relative_to(UPLOAD_DIR.resolve()):
            raise HTTPException(
                status_code=400,
                detail="Invalid file path"
            )

    else:
        file_path = None

    # Delete database record
    db.delete(document)
    db.commit()

    await clear_user_document_cache(current_user.id)

    # Delete physical file after successful database deletion
    if file_path is not None and file_path.is_file():
        try:
            file_path.unlink()
            file_deleted = True
        except OSError:
            file_deleted = False

    return {
        "message": "Document deleted successfully",
        "file_deleted": file_deleted
    }
