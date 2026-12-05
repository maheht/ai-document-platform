
from datetime import date

from app.models.document import Document
from app.models.user import User
from app.services import tasks


def test_process_document_success(
    client,
    auth_headers,
    db_session,
    tmp_path,
    monkeypatch,
):
    # Use the test database for the Celery task
    monkeypatch.setattr(
        tasks,
        "SessionLocal",
        lambda: db_session,
    )

    # Use a temporary uploads directory
    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir()

    monkeypatch.setattr(
        tasks,
        "UPLOAD_DIR",
        upload_dir,
    )

    # Get the authenticated user
    user = db_session.query(User).first()
    assert user is not None

    # Create a test PDF file
    pdf_path = upload_dir / "test.pdf"
    pdf_path.write_bytes(b"%PDF-1.4\nTest PDF\n%%EOF")

    # Create a document in the test database
    document = Document(
        title="Test PDF",
        document_type="contract",
        description="Celery processing test",
        document_date=date(2026, 12, 1),
        status="uploaded",
        owner_id=user.id,
        file_path="uploads/test.pdf",
        original_filename="test.pdf",
        processing_status="pending",
    )

    db_session.add(document)
    db_session.commit()
    db_session.refresh(document)

    document_id = document.id

    # Simulate PDF text extraction
    class FakePage:
        def extract_text(self):
            return "This is extracted PDF text."

    class FakePdfReader:
        def __init__(self, file_path):
            self.pages = [FakePage()]

    monkeypatch.setattr(
        tasks,
        "PdfReader",
        FakePdfReader,
    )

    # Prevent the test from accessing real Redis
    monkeypatch.setattr(
        tasks,
        "clear_document_cache",
        lambda user_id: None,
    )

    # Execute the Celery task directly
    result = tasks.process_document(document_id)

    # Refresh the database state
    db_session.expire_all()

    processed_document = (
        db_session.query(Document)
        .filter(Document.id == document_id)
        .first()
    )

    # Verify task result
    assert result["status"] == "completed"
    assert result["document_id"] == document_id

    # Verify database changes
    assert processed_document.processing_status == "completed"
    assert processed_document.extracted_text == (
        "This is extracted PDF text."
    )
    assert processed_document.processing_error is None


def test_process_document_not_found(
    db_session,
    monkeypatch,
):
    # Use the test database for the Celery task
    monkeypatch.setattr(
        tasks,
        "SessionLocal",
        lambda: db_session,
    )

    # Execute task with a nonexistent document ID
    result = tasks.process_document(99999)

    # Verify the task result
    assert result["status"] == "not_found"
    assert result["document_id"] == 99999


def test_process_document_file_not_found(
    client,
    auth_headers,
    db_session,
    tmp_path,
    monkeypatch,
):
    # Use the test database for the Celery task
    monkeypatch.setattr(
        tasks,
        "SessionLocal",
        lambda: db_session,
    )

    # Create an empty uploads directory
    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir()

    monkeypatch.setattr(
        tasks,
        "UPLOAD_DIR",
        upload_dir,
    )

    # Get the authenticated user
    user = db_session.query(User).first()
    assert user is not None

    # Create a document whose file does not exist
    document = Document(
        title="Missing PDF",
        document_type="contract",
        description="Testing missing file",
        document_date=date(2026, 12, 1),
        status="uploaded",
        owner_id=user.id,
        file_path="uploads/missing.pdf",
        original_filename="missing.pdf",
        processing_status="pending",
    )

    db_session.add(document)
    db_session.commit()
    db_session.refresh(document)

    document_id = document.id

    # Execute the Celery task
    result = tasks.process_document(document_id)

    # Refresh the database state
    db_session.expire_all()

    processed_document = (
        db_session.query(Document)
        .filter(Document.id == document_id)
        .first()
    )

    # Verify task result
    assert result["status"] == "failed"
    assert result["document_id"] == document_id

    # Verify document processing status
    assert processed_document.processing_status == "failed"
    assert processed_document.processing_error == (
        "Document file not found"
    )


def test_process_document_invalid_path(
    client,
    auth_headers,
    db_session,
    tmp_path,
    monkeypatch,
):
    # Use the test database for the Celery task
    monkeypatch.setattr(
        tasks,
        "SessionLocal",
        lambda: db_session,
    )

    # Create a temporary uploads directory
    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir()

    monkeypatch.setattr(
        tasks,
        "UPLOAD_DIR",
        upload_dir,
    )

    # Get the authenticated user
    user = db_session.query(User).first()
    assert user is not None

    # Create a document with an invalid file path
    document = Document(
        title="Invalid Path PDF",
        document_type="contract",
        description="Testing path validation",
        document_date=date(2026, 12, 1),
        status="uploaded",
        owner_id=user.id,
        file_path="uploads/../../secret.pdf",
        original_filename="secret.pdf",
        processing_status="pending",
    )

    db_session.add(document)
    db_session.commit()
    db_session.refresh(document)

    document_id = document.id

    # Execute the Celery task
    result = tasks.process_document(document_id)

    # Refresh the database state
    db_session.expire_all()

    processed_document = (
        db_session.query(Document)
        .filter(Document.id == document_id)
        .first()
    )

    # Verify task result
    assert result["status"] == "failed"
    assert result["document_id"] == document_id

    # Verify security validation
    assert processed_document.processing_status == "failed"
    assert processed_document.processing_error == (
        "Invalid document file path"
    )
