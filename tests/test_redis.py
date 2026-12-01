
import json

import pytest

from unittest.mock import AsyncMock

from redis.exceptions import RedisError

from app.api.documents import clear_user_document_cache


class FakeRedis:

    def __init__(self, keys=None, error=None):
        self.keys = keys or []
        self.error = error
        self.delete = AsyncMock()

    async def scan_iter(self, match=None):

        if self.error:
            raise self.error

        for key in self.keys:
            yield key


@pytest.mark.asyncio
async def test_clear_user_document_cache_deletes_user_keys(monkeypatch):

    mock_redis = FakeRedis(
        keys=[
            "documents:list:user:2:search::type::sort:date_desc:page:1:limit:10",
            "documents:list:user:2:search:python:type::sort:date_desc:page:1:limit:10",
        ]
    )

    monkeypatch.setattr(
        "app.api.documents.redis_client",
        mock_redis
    )

    await clear_user_document_cache(2)

    mock_redis.delete.assert_awaited_once_with(
        "documents:list:user:2:search::type::sort:date_desc:page:1:limit:10",
        "documents:list:user:2:search:python:type::sort:date_desc:page:1:limit:10",
    )


@pytest.mark.asyncio
async def test_clear_user_document_cache_does_nothing_when_empty(monkeypatch):

    mock_redis = FakeRedis(keys=[])

    monkeypatch.setattr(
        "app.api.documents.redis_client",
        mock_redis
    )

    await clear_user_document_cache(2)

    mock_redis.delete.assert_not_awaited()


@pytest.mark.asyncio
async def test_clear_user_document_cache_handles_redis_error(monkeypatch):

    mock_redis = FakeRedis(
        error=RedisError("Redis connection failed")
    )

    monkeypatch.setattr(
        "app.api.documents.redis_client",
        mock_redis
    )

    await clear_user_document_cache(2)

    mock_redis.delete.assert_not_awaited()


def test_get_documents_returns_cached_data(
    client,
    auth_headers,
    monkeypatch
):

    cached_document = {
        "id": 999,
        "title": "Cached Document",
        "document_type": "report",
        "description": "Loaded from Redis",
        "document_date": "2026-11-27",
        "status": "uploaded",
        "file_path": None,
        "original_filename": None
    }

    mock_redis = type("MockRedis", (), {})()

    mock_redis.get = AsyncMock(
        return_value=json.dumps([cached_document])
    )

    mock_redis.set = AsyncMock()

    monkeypatch.setattr(
        "app.api.documents.redis_client",
        mock_redis
    )

    response = client.get(
        "/documents/",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert response.json()[0]["id"] == 999
    assert response.json()[0]["title"] == "Cached Document"

    mock_redis.get.assert_awaited_once()
    mock_redis.set.assert_not_awaited()


def test_get_documents_saves_database_results_in_cache(
    client,
    auth_headers,
    monkeypatch
):

    create_response = client.post(
        "/documents/",
        json={
            "title": "Redis Test Document",
            "document_type": "report",
            "description": "Testing cache miss",
            "document_date": "2026-11-27"
        },
        headers=auth_headers
    )

    assert create_response.status_code == 201

    mock_redis = type("MockRedis", (), {})()

    mock_redis.get = AsyncMock(return_value=None)
    mock_redis.set = AsyncMock()

    monkeypatch.setattr(
        "app.api.documents.redis_client",
        mock_redis
    )

    response = client.get(
        "/documents/",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["title"] == "Redis Test Document"

    mock_redis.get.assert_awaited_once()

    mock_redis.set.assert_awaited_once()

    saved_data = mock_redis.set.await_args

    assert saved_data.kwargs["ex"] == 300

    cached_documents = json.loads(saved_data.args[1])

    assert cached_documents[0]["title"] == "Redis Test Document"


def test_get_documents_works_when_redis_is_unavailable(
    client,
    auth_headers,
    monkeypatch
):

    create_response = client.post(
        "/documents/",
        json={
            "title": "Database Fallback Test",
            "document_type": "report",
            "description": "Testing Redis failure",
            "document_date": "2026-11-27"
        },
        headers=auth_headers
    )

    assert create_response.status_code == 201

    mock_redis = type("MockRedis", (), {})()

    mock_redis.get = AsyncMock(
        side_effect=RedisError("Redis connection failed")
    )

    mock_redis.set = AsyncMock(
        side_effect=RedisError("Redis connection failed")
    )

    monkeypatch.setattr(
        "app.api.documents.redis_client",
        mock_redis
    )

    response = client.get(
        "/documents/",
        headers=auth_headers
    )

    assert response.status_code == 200

    assert response.json()[0]["title"] == "Database Fallback Test"

    mock_redis.get.assert_awaited_once()
    mock_redis.set.assert_awaited_once()
