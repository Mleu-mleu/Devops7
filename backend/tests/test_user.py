import os
import sys
from pathlib import Path

os.environ.setdefault("DB_ADDR", "localhost")
os.environ.setdefault("DB_USER", "test")
os.environ.setdefault("DB_PASSWORD", "test")
os.environ.setdefault("DB_NAME", "test")

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import pytest
import sqlalchemy
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

test_engine = sqlalchemy.create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

# Подменяем create_engine до импорта модулей приложения, чтобы не требовался драйвер PostgreSQL
_orig_create_engine = sqlalchemy.create_engine
sqlalchemy.create_engine = lambda *args, **kwargs: test_engine

from user_backend.__main__ import app
from user_backend.models.base import Base

sqlalchemy.create_engine = _orig_create_engine

client = TestClient(app)

@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)

def test_create_user():
    payload = {"name": "Ivan Ivanov", "age": 25, "male": True}
    response = client.post("/api/v1/users/", json=payload)
    assert response.status_code == 201
    assert response.json() == 1

def test_get_users_empty():
    response = client.get("/api/v1/users/")
    assert response.status_code == 200
    assert response.json() == []

def test_get_unexisted_user():
    response = client.get("/api/v1/users/999")
    assert response.status_code == 404
    assert response.json() == {"detail": "User not found"}

def test_update_unexisted_user():
    response = client.put("/api/v1/users/999", json={"name": "Petr"})
    assert response.status_code == 404
    assert response.json() == {"detail": "User not found"}

def test_delete_unexisted_user():
    response = client.delete("/api/v1/users", params={"user_id": 999})
    assert response.status_code == 404
    assert response.json() == {"detail": "User not found"}
