
from pathlib import Path

import redis
from pypdf import PdfReader

from app.core.celery_app import celery_app
from app.core.config import settings
from app.database.session import SessionLocal
from app.models.document import Document
from app.models.user import User
from app.services.ai_service import summarize_text


# Project and upload directories
PROJECT_DIR = Path(__file__).resolve().parents[2]
UPLOAD_DIR = PROJECT_DIR / "uploads"


# Shared synchronous Redis client for Celery tasks
sync_redis = redis.Redis.from_url(
    settings.REDIS_URL,
    decode_responses=True
)


@celery_app.task(name="app.services.tasks.test_task")
def test_task(name: str):
    """
    A simple background task for testing Celery.
    """

    message = f"Hello {name}! Celery is working."

    print(message)

    return message


def clear_document_cache(user_id: int):
    """
    Clear cached document lists for one user.
    Redis errors must not affect document processing.
    """

    try:
        cache_pattern = f"documents:list:user:{user_id}:*"

        keys = list(
            sync_redis.scan_iter(match=cache_pattern)
        )

        if keys:
            sync_redis.delete(*keys)

    except redis.RedisError:
        # Cache failure must not interrupt document processing.
        pass


@celery_app.task(
    name="app.services.tasks.process_document"
)
def process_document(document_id: int):
    """
    Extract text from an uploaded PDF and generate
    an AI summary using Groq.
    """

    db = SessionLocal()

    try:
        # Find the document in PostgreSQL
        document = (
            db.query(Document)
            .filter(Document.id == document_id)
            .first()
        )

        if document is None:
            return {
                "document_id": document_id,
                "status": "not_found"
            }

        # Check that a file is attached
        if not document.file_path:
            raise ValueError("Document has no attached file")

        # Mark document as processing
        document.processing_status = "processing"
        document.processing_error = None
        document.ai_summary = None
        db.commit()

        # Validate the stored relative path
        relative_path = Path(document.file_path)

        if relative_path.is_absolute():
            raise ValueError("Invalid document file path")

        if not relative_path.parts or relative_path.parts[0] != "uploads":
            raise ValueError("Invalid document file path")

        # Only PDF files can be processed by this task
        if relative_path.suffix.lower() != ".pdf":
            raise ValueError("Only PDF files can be processed")

        # Resolve the file inside the uploads directory
        uploads_dir = UPLOAD_DIR.resolve()

        file_path = (
            uploads_dir / relative_path.relative_to("uploads")
        ).resolve()

        # Prevent access outside the uploads directory
        if not file_path.is_relative_to(uploads_dir):
            raise ValueError("Invalid document file path")

        if not file_path.is_file():
            raise FileNotFoundError("Document file not found")

        # Extract text from PDF
        reader = PdfReader(str(file_path))

        extracted_text = "\n".join(
            page.extract_text() or ""
            for page in reader.pages
        )

        # Save extracted text
        document.extracted_text = extracted_text
        document.processing_status = "completed"
        document.processing_error = None
        db.commit()

        # Generate AI summary using Groq
        if extracted_text.strip():
            try:
                ai_summary = summarize_text(extracted_text)

                document.ai_summary = ai_summary
                document.processing_error = None

                db.commit()

            except Exception as ai_exc:
                # Keep extracted text even if AI summarization fails.
                db.rollback()

                document = (
                    db.query(Document)
                    .filter(Document.id == document_id)
                    .first()
                )

                if document is not None:
                    document.processing_status = "completed"
                    document.processing_error = (
                        f"AI summary generation failed: {ai_exc}"
                    )
                    db.commit()

        # Invalidate this user's cached document lists
        clear_document_cache(document.owner_id)

        return {
            "document_id": document_id,
            "status": "completed",
            "ai_summary_generated": bool(
                document.ai_summary
            )
        }

    except Exception as exc:
        db.rollback()

        document = (
            db.query(Document)
            .filter(Document.id == document_id)
            .first()
        )

        if document is not None:
            document.processing_status = "failed"
            document.processing_error = str(exc)
            db.commit()
            clear_document_cache(document.owner_id)

        return {
            "document_id": document_id,
            "status": "failed",
            "error": str(exc)
        }

    finally:
        db.close()
