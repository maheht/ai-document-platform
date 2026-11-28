
from datetime import date
from pathlib import Path
from uuid import uuid4
import mimetypes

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
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.document import Document
from app.models.user import User
from app.schemas.document import DocumentCreate, DocumentResponse
from app.core.dependencies import get_current_user


router = APIRouter(
    prefix="/documents",
    tags=["Documents"]
)


# Upload configuration
UPLOAD_DIR = Path(__file__).resolve().parents[2] / "uploads"

MAX_FILE_SIZE = 10 * 1024 * 1024

ALLOWED_FILES = {
    ".pdf": ("application/pdf",),
    ".jpg": ("image/jpeg",),
    ".jpeg": ("image/jpeg",),
    ".png": ("image/png",),
    ".webp": ("image/webp",)
}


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
def create_document(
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

    return new_document


# READ: Search, filter, sort and paginate current user's documents
@router.get(
    "/",
    response_model=list[DocumentResponse]
)
def get_documents(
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

    # Get only current user's documents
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

    return documents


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

    try:
        file_path.write_bytes(content)

        new_document = Document(
            title=title,
            document_type=document_type,
            description=description,
            document_date=document_date,
            status="uploaded",
            owner_id=current_user.id,
            file_path=relative_file_path,
            original_filename=original_filename
        )

        db.add(new_document)
        db.commit()
        db.refresh(new_document)

        return new_document

    except Exception:
        db.rollback()

        if file_path.exists():
            file_path.unlink()

        raise

    finally:
        await file.close()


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
def update_document(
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

    return document


# DELETE: Delete document and its physical file
@router.delete("/{document_id}")
def delete_document(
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
