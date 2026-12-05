
import pytest

from app.api import documents as documents_api


PDF_CONTENT = b"%PDF-1.4\nTest PDF content\n%%EOF"


@pytest.fixture(autouse=True)
def mock_process_document(monkeypatch):
    """
    Prevent real Celery tasks from being sent to Redis during tests.
    Keep track of document IDs sent for processing.
    """

    calls = []

    monkeypatch.setattr(
        documents_api.process_document,
        "delay",
        lambda document_id: calls.append(document_id),
    )

    return calls


def upload_pdf(
    client,
    headers,
    filename="contract.pdf",
    content=PDF_CONTENT,
):
    return client.post(
        "/documents/upload",
        headers=headers,
        data={
            "title": "Uploaded Contract",
            "document_type": "contract",
            "document_date": "2026-11-27",
            "description": "Test uploaded document",
        },
        files={
            "file": (
                filename,
                content,
                "application/pdf",
            )
        },
    )


def test_upload_valid_pdf(
    client,
    auth_headers,
    tmp_path,
    monkeypatch,
    mock_process_document,
):
    upload_dir = tmp_path / "uploads"

    monkeypatch.setattr(
        documents_api,
        "UPLOAD_DIR",
        upload_dir,
    )

    response = upload_pdf(client, auth_headers)

    assert response.status_code == 201

    data = response.json()

    assert data["original_filename"] == "contract.pdf"
    assert data["file_path"] is not None

    saved_file = upload_dir / data["file_path"].split("/")[-1]

    assert saved_file.exists()
    assert saved_file.read_bytes() == PDF_CONTENT

    # Verify that the PDF was sent to Celery
    assert mock_process_document == [data["id"]]


def test_upload_rejects_invalid_extension(
    client,
    auth_headers,
    tmp_path,
    monkeypatch,
):
    monkeypatch.setattr(
        documents_api,
        "UPLOAD_DIR",
        tmp_path / "uploads",
    )

    response = upload_pdf(
        client,
        auth_headers,
        filename="document.txt",
    )

    assert response.status_code == 400


def test_upload_rejects_invalid_mime_type(
    client,
    auth_headers,
    tmp_path,
    monkeypatch,
):
    monkeypatch.setattr(
        documents_api,
        "UPLOAD_DIR",
        tmp_path / "uploads",
    )

    response = client.post(
        "/documents/upload",
        headers=auth_headers,
        data={
            "title": "Uploaded Contract",
            "document_type": "contract",
            "document_date": "2026-11-27",
        },
        files={
            "file": (
                "contract.pdf",
                PDF_CONTENT,
                "text/plain",
            )
        },
    )

    assert response.status_code == 400


def test_upload_rejects_invalid_file_signature(
    client,
    auth_headers,
    tmp_path,
    monkeypatch,
):
    monkeypatch.setattr(
        documents_api,
        "UPLOAD_DIR",
        tmp_path / "uploads",
    )

    response = upload_pdf(
        client,
        auth_headers,
        content=b"This is not a real PDF",
    )

    assert response.status_code == 400


def test_upload_rejects_empty_file(
    client,
    auth_headers,
    tmp_path,
    monkeypatch,
):
    monkeypatch.setattr(
        documents_api,
        "UPLOAD_DIR",
        tmp_path / "uploads",
    )

    response = upload_pdf(
        client,
        auth_headers,
        content=b"",
    )

    assert response.status_code == 400


def test_upload_rejects_file_over_10mb(
    client,
    auth_headers,
    tmp_path,
    monkeypatch,
):
    monkeypatch.setattr(
        documents_api,
        "UPLOAD_DIR",
        tmp_path / "uploads",
    )

    large_content = b"%PDF-1.4\n" + (
        b"A" * (10 * 1024 * 1024)
    )

    response = upload_pdf(
        client,
        auth_headers,
        content=large_content,
    )

    assert response.status_code == 400


def test_download_uploaded_file(
    client,
    auth_headers,
    tmp_path,
    monkeypatch,
):
    upload_dir = tmp_path / "uploads"

    monkeypatch.setattr(
        documents_api,
        "UPLOAD_DIR",
        upload_dir,
    )

    upload_response = upload_pdf(client, auth_headers)

    assert upload_response.status_code == 201

    document_id = upload_response.json()["id"]

    response = client.get(
        f"/documents/{document_id}/download",
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert response.content == PDF_CONTENT


def test_another_user_cannot_download_file(
    client,
    auth_headers,
    second_user_headers,
    tmp_path,
    monkeypatch,
):
    upload_dir = tmp_path / "uploads"

    monkeypatch.setattr(
        documents_api,
        "UPLOAD_DIR",
        upload_dir,
    )

    upload_response = upload_pdf(
        client,
        auth_headers,
    )

    assert upload_response.status_code == 201

    document_id = upload_response.json()["id"]

    response = client.get(
        f"/documents/{document_id}/download",
        headers=second_user_headers,
    )

    assert response.status_code == 404


def test_download_document_without_file(client, auth_headers):
    response = client.post(
        "/documents/",
        headers=auth_headers,
        json={
            "title": "Document Without File",
            "document_type": "contract",
            "document_date": "2026-11-27",
            "description": "Test document",
        },
    )

    assert response.status_code == 201

    document_id = response.json()["id"]

    download_response = client.get(
        f"/documents/{document_id}/download",
        headers=auth_headers,
    )

    assert download_response.status_code == 404


def test_delete_document_also_deletes_file(
    client,
    auth_headers,
    tmp_path,
    monkeypatch,
):
    upload_dir = tmp_path / "uploads"

    monkeypatch.setattr(
        documents_api,
        "UPLOAD_DIR",
        upload_dir,
    )

    upload_response = upload_pdf(client, auth_headers)

    assert upload_response.status_code == 201

    data = upload_response.json()
    document_id = data["id"]

    saved_file = upload_dir / data["file_path"].split("/")[-1]

    assert saved_file.exists()

    delete_response = client.delete(
        f"/documents/{document_id}",
        headers=auth_headers,
    )

    assert delete_response.status_code == 200
    assert delete_response.json()["file_deleted"] is True
    assert not saved_file.exists()
