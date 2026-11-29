
def document_payload(
    title="Employment Contract",
    document_type="contract",
    description="Employee agreement",
    document_date="2026-11-27",
):
    return {
        "title": title,
        "document_type": document_type,
        "description": description,
        "document_date": document_date,
    }


def create_document(client, headers, **overrides):
    payload = document_payload(**overrides)

    return client.post(
        "/documents/",
        json=payload,
        headers=headers,
    )


def test_create_document(client, auth_headers):
    response = create_document(client, auth_headers)

    assert response.status_code == 201

    data = response.json()

    assert data["title"] == "Employment Contract"
    assert data["document_type"] == "contract"
    assert data["description"] == "Employee agreement"
    assert data["document_date"] == "2026-11-27"
    assert data["status"] == "uploaded"
    assert "id" in data


def test_list_documents(client, auth_headers):
    create_document(client, auth_headers)

    create_document(
        client,
        auth_headers,
        title="Project Report",
        document_type="report",
    )

    response = client.get(
        "/documents/",
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_get_single_document(client, auth_headers):
    create_response = create_document(client, auth_headers)
    document_id = create_response.json()["id"]

    response = client.get(
        f"/documents/{document_id}",
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert response.json()["id"] == document_id


def test_update_document(client, auth_headers):
    create_response = create_document(client, auth_headers)
    document_id = create_response.json()["id"]

    updated_payload = document_payload(
        title="Updated Employment Contract",
        description="Updated agreement",
    )

    response = client.put(
        f"/documents/{document_id}",
        json=updated_payload,
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert response.json()["title"] == "Updated Employment Contract"
    assert response.json()["description"] == "Updated agreement"


def test_delete_document(client, auth_headers):
    create_response = create_document(client, auth_headers)
    document_id = create_response.json()["id"]

    response = client.delete(
        f"/documents/{document_id}",
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert response.json()["message"] == "Document deleted successfully"

    get_response = client.get(
        f"/documents/{document_id}",
        headers=auth_headers,
    )

    assert get_response.status_code == 404


def test_document_not_found(client, auth_headers):
    response = client.get(
        "/documents/99999",
        headers=auth_headers,
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Document not found"


def test_documents_are_private_between_users(
    client,
    auth_headers,
    second_user_headers,
):
    create_response = create_document(client, auth_headers)
    document_id = create_response.json()["id"]

    response = client.get(
        f"/documents/{document_id}",
        headers=second_user_headers,
    )

    assert response.status_code == 404


def test_user_cannot_update_another_users_document(
    client,
    auth_headers,
    second_user_headers,
):
    create_response = create_document(client, auth_headers)
    document_id = create_response.json()["id"]

    response = client.put(
        f"/documents/{document_id}",
        json=document_payload(title="Unauthorized update"),
        headers=second_user_headers,
    )

    assert response.status_code == 404


def test_user_cannot_delete_another_users_document(
    client,
    auth_headers,
    second_user_headers,
):
    create_response = create_document(client, auth_headers)
    document_id = create_response.json()["id"]

    response = client.delete(
        f"/documents/{document_id}",
        headers=second_user_headers,
    )

    assert response.status_code == 404


def test_user_sees_only_own_documents(
    client,
    auth_headers,
    second_user_headers,
):
    create_document(client, auth_headers)

    create_document(
        client,
        second_user_headers,
        title="Private Second User Document",
    )

    first_response = client.get(
        "/documents/",
        headers=auth_headers,
    )

    second_response = client.get(
        "/documents/",
        headers=second_user_headers,
    )

    assert first_response.status_code == 200
    assert second_response.status_code == 200

    assert len(first_response.json()) == 1
    assert len(second_response.json()) == 1

    assert (
        first_response.json()[0]["title"]
        != second_response.json()[0]["title"]
    )


def test_search_documents_by_title(client, auth_headers):
    create_document(
        client,
        auth_headers,
        title="Employment Contract",
    )

    create_document(
        client,
        auth_headers,
        title="Annual Financial Report",
        document_type="report",
    )

    response = client.get(
        "/documents/?search=Employment",
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["title"] == "Employment Contract"


def test_filter_documents_by_type(client, auth_headers):
    create_document(
        client,
        auth_headers,
        title="Employment Contract",
        document_type="contract",
    )

    create_document(
        client,
        auth_headers,
        title="Annual Report",
        document_type="report",
    )

    response = client.get(
        "/documents/?document_type=contract",
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["document_type"] == "contract"


def test_filter_documents_by_title_and_type(client, auth_headers):
    create_document(
        client,
        auth_headers,
        title="Employment Contract",
        document_type="contract",
    )

    create_document(
        client,
        auth_headers,
        title="Employment Report",
        document_type="report",
    )

    response = client.get(
        "/documents/?search=Employment&document_type=contract",
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["title"] == "Employment Contract"
    assert response.json()[0]["document_type"] == "contract"


def test_sort_documents_by_date_ascending(client, auth_headers):
    create_document(
        client,
        auth_headers,
        title="New Document",
        document_date="2026-11-28",
    )

    create_document(
        client,
        auth_headers,
        title="Old Document",
        document_date="2026-11-20",
    )

    response = client.get(
        "/documents/?sort_by=date_asc",
        headers=auth_headers,
    )

    assert response.status_code == 200

    documents = response.json()

    assert documents[0]["document_date"] == "2026-11-20"
    assert documents[1]["document_date"] == "2026-11-28"


def test_sort_documents_by_date_descending(client, auth_headers):
    create_document(
        client,
        auth_headers,
        title="Old Document",
        document_date="2026-11-20",
    )

    create_document(
        client,
        auth_headers,
        title="New Document",
        document_date="2026-11-28",
    )

    response = client.get(
        "/documents/?sort_by=date_desc",
        headers=auth_headers,
    )

    assert response.status_code == 200

    documents = response.json()

    assert documents[0]["document_date"] == "2026-11-28"
    assert documents[1]["document_date"] == "2026-11-20"


def test_sort_documents_by_title_ascending(client, auth_headers):
    create_document(client, auth_headers, title="Zebra Document")
    create_document(client, auth_headers, title="Apple Document")

    response = client.get(
        "/documents/?sort_by=title_asc",
        headers=auth_headers,
    )

    assert response.status_code == 200

    documents = response.json()

    assert documents[0]["title"] == "Apple Document"
    assert documents[1]["title"] == "Zebra Document"


def test_sort_documents_by_title_descending(client, auth_headers):
    create_document(client, auth_headers, title="Apple Document")
    create_document(client, auth_headers, title="Zebra Document")

    response = client.get(
        "/documents/?sort_by=title_desc",
        headers=auth_headers,
    )

    assert response.status_code == 200

    documents = response.json()

    assert documents[0]["title"] == "Zebra Document"
    assert documents[1]["title"] == "Apple Document"


def test_document_pagination(client, auth_headers):
    for number in range(5):
        create_document(
            client,
            auth_headers,
            title=f"Document Number {number}",
        )

    response = client.get(
        "/documents/?page=1&limit=2",
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert len(response.json()) == 2

    second_page = client.get(
        "/documents/?page=2&limit=2",
        headers=auth_headers,
    )

    assert second_page.status_code == 200
    assert len(second_page.json()) == 2


def test_invalid_document_title(client, auth_headers):
    response = client.post(
        "/documents/",
        json=document_payload(title="AB"),
        headers=auth_headers,
    )

    assert response.status_code == 422


def test_invalid_document_date(client, auth_headers):
    response = client.post(
        "/documents/",
        json=document_payload(document_date="not-a-date"),
        headers=auth_headers,
    )

    assert response.status_code == 422


def test_documents_require_authentication(client):
    response = client.get("/documents/")

    assert response.status_code in (401, 403)
