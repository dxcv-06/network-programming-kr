import base64

import pytest

import database
from app import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    """Тестовий клієнт Flask з окремою тимчасовою базою даних."""
    monkeypatch.setattr(database, "DB_PATH", str(tmp_path / "test.db"))
    database.init_db()
    return app.test_client()


def basic_auth(username, password):
    """Заголовок Authorization: Basic ... для тестових запитів."""
    token = base64.b64encode(f"{username}:{password}".encode()).decode()
    return {"Authorization": f"Basic {token}"}


@pytest.fixture
def auth():
    return basic_auth("admin", "admin123")
