import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.models import User
from app.routers.auth import require_manager

from app.database import Base, get_database
from app.main import app


@pytest.fixture
def client():
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestSession = sessionmaker(
        bind=test_engine,
        autoflush=False,
        autocommit=False,
    )

    Base.metadata.create_all(bind=test_engine)

    def override_database():
        database = TestSession()
        try:
            yield database
        finally:
            database.close()

    app.dependency_overrides[get_database] = override_database

    def override_manager():
        return User(
            id=1,
            email="test-manager@example.com",
            password_hash="test-only",
            role="manager",
            is_active=True,
            email_verified=True,
        )

    app.dependency_overrides[require_manager] = override_manager

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()