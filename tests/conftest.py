"""Окружение тестов выставляется ДО импорта приложения: отдельная SQLite-БД, не боевая."""
import os
import tempfile

_tmp = tempfile.mkdtemp(prefix="vault_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["JWT_SECRET"] = "test-secret-test-secret-test-secret-123456"
os.environ["PASSWORD_PEPPER"] = "test-pepper-test-pepper-test-pepper-123456"
os.environ["PASSWORD_MIN_LENGTH"] = "12"
os.environ["ENVIRONMENT"] = "test"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.core.jwt import create_access_token  # noqa: E402
from app.core.passwords import hash_password  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db.session import SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import User  # noqa: E402

STRONG_PASSWORD = "violet-giraffe-tractor-lantern-42"


@pytest.fixture(autouse=True)
def clean_db():
    """Чистая схема перед каждым тестом."""
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def db():
    with SessionLocal() as session:
        yield session


def make_user(db, email: str, *, admin: bool = False) -> str:
    """Создаёт пользователя напрямую и возвращает его access-токен."""
    user = User(email=email, hashed_password=hash_password(STRONG_PASSWORD), is_admin=admin)
    db.add(user)
    db.commit()
    return create_access_token(str(user.id))


@pytest.fixture
def admin_token(db):
    return make_user(db, "admin@example.org", admin=True)


@pytest.fixture
def user_token(db):
    return make_user(db, "user@example.org")
