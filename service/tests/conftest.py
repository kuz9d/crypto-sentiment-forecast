import json
import os
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

SERVICE_DIR = Path(__file__).resolve().parents[1]

# настройки для тестов задаем до импорта приложения, настоящая база и секреты тут не нужны
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["JWT_SECRET"] = "test-secret-only-for-pytest-0123456789"
os.environ["JWT_EXPIRE_MINUTES"] = "5"
os.environ["ADMIN_USERNAME"] = "tester"
os.environ["ADMIN_PASSWORD"] = "tester-password"
os.environ["WEIGHTS_PATH"] = str(SERVICE_DIR / "weights" / "range_model.joblib")

from app import crud  # noqa: E402
from app.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.security import hash_password  # noqa: E402

# отдельная база в памяти, она живет только пока идут тесты
test_engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
TestSession = sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False)


@pytest.fixture
def db():
    # перед каждым тестом пустые таблицы и один пользователь
    Base.metadata.create_all(test_engine)
    session = TestSession()
    crud.create_user(session, "tester", hash_password("tester-password"))
    yield session
    session.close()
    Base.metadata.drop_all(test_engine)


@pytest.fixture
def client(db):
    def get_test_db():
        session = TestSession()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = get_test_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def candles():
    # неделя часовых свечей с 1 по 7 июня 2026, лежит отдельно от примера из README
    with open(SERVICE_DIR / "tests" / "data" / "candles.json") as file:
        return json.load(file)["candles"]


@pytest.fixture
def auth_headers(client):
    response = client.post("/auth/token", data={"username": "tester", "password": "tester-password"})
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def five_predictions(db):
    # пять записей в истории, три от одной версии модели и две от другой
    start = datetime(2026, 6, 1)
    for i in range(5):
        crud.create_prediction(
            db,
            target_time=start + timedelta(hours=i),
            last_close=70000.0 + i,
            predicted_range_pct=0.5 + i / 10,
            model_version="model-a" if i < 3 else "model-b",
            candles_count=168,
        )
