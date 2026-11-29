
import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database.base import Base
from app.database.session import get_db

# Import models so SQLAlchemy registers their tables.
from app.models.user import User
from app.models.document import Document


# Temporary in-memory SQLite database for tests.
TEST_DATABASE_URL = "sqlite://"

test_engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=test_engine,
)


@pytest.fixture()
def db_session():
    """Create a fresh database for each test."""
    Base.metadata.create_all(bind=test_engine)

    db = TestingSessionLocal()

    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=test_engine)


@pytest.fixture()
def client(db_session):
    """Create a test client using the temporary database."""

    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


@pytest.fixture()
def user_credentials():
    return {
        "email": "user1@example.com",
        "password": "TestPassword123",
    }


@pytest.fixture()
def auth_headers(client, user_credentials):
    """Register and log in the first user."""

    register_response = client.post(
        "/auth/register",
        json=user_credentials,
    )
    assert register_response.status_code == 201

    login_response = client.post(
        "/auth/login",
        json=user_credentials,
    )
    assert login_response.status_code == 200

    token = login_response.json()["access_token"]

    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def second_user_headers(client):
    """Register and log in a second, independent user."""

    credentials = {
        "email": "user2@example.com",
        "password": "AnotherPassword123",
    }

    register_response = client.post(
        "/auth/register",
        json=credentials,
    )
    assert register_response.status_code == 201

    login_response = client.post(
        "/auth/login",
        json=credentials,
    )
    assert login_response.status_code == 200

    token = login_response.json()["access_token"]

    return {"Authorization": f"Bearer {token}"}
