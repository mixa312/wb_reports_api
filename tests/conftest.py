"""
Общие фикстуры для тестов.

- in-memory SQLite на каждый тест (быстро, чисто, не трогаем prod-БД).
- TestClient FastAPI.
- готовый авторизованный клиент с зарегистрированным юзером.
"""

import os
import sys
import pytest

# Подкручиваем путь, чтобы import app.* работал в тестах.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Перед импортом приложения подменяем DATABASE_URL — на in-memory SQLite,
# чтобы каждая сессия тестов работала с чистой базой.
os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["SECRET_KEY"] = "test-secret-key"

from fastapi.testclient import TestClient            # noqa: E402
from sqlalchemy import create_engine                 # noqa: E402
from sqlalchemy.orm import sessionmaker              # noqa: E402

from app.database import Base, get_db                # noqa: E402
from app.main import app                             # noqa: E402


# Один engine на всю сессию тестов: in-memory SQLite, общий для всех соединений.
TEST_DB_URL = "sqlite:///./tests/test.db"
test_engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


def override_get_db():
    db = TestSessionLocal()
    try:
        yield db
    finally:
        db.close()


# Подменяем зависимость в FastAPI: эндпоинты будут получать тестовую сессию.
app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def reset_db():
    """Перед каждым тестом — сносим таблицы и создаём заново. Полная изоляция."""
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)


@pytest.fixture
def client():
    """Простой клиент без авторизации."""
    return TestClient(app)


@pytest.fixture
def auth_client(client):
    """
    Клиент с зарегистрированным и залогиненным пользователем.
    В заголовке Authorization уже стоит Bearer <jwt>.
    """
    # Регистрация.
    r = client.post("/auth/register", json={"email": "test@example.com", "password": "secret123"})
    assert r.status_code == 201

    # Логин.
    r = client.post(
        "/auth/login",
        data={"username": "test@example.com", "password": "secret123"},
    )
    assert r.status_code == 200
    token = r.json()["access_token"]

    client.headers.update({"Authorization": f"Bearer {token}"})
    return client
