import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", str(tmp_path / "test.db"))
    with TestClient(create_app()) as api:
        yield api


@pytest.fixture
def group(client):
    data = {"name": "Dinner", "participants": ["Dev", "Rhea", "Asha"]}
    response = client.post("/groups", json=data)
    assert response.status_code == 201
    return f"/groups/{response.json()['id']}"


@pytest.fixture
def bill():
    return {"payer": "Asha", "amount": "100.00", "description": "Dinner"}
