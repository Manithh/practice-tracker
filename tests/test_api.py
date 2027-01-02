import os

os.environ.setdefault("DATABASE_URL", "sqlite:///./test.db")
os.environ.setdefault("SECRET_KEY", "test-secret-key-at-least-32-bytes-long")

import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine
from app.main import app


@pytest.fixture
def client():
    # Wipes all tables: only ever run tests against a throwaway database
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    return TestClient(app)


def login(client, email):
    creds = {"email": email, "password": "password123"}
    assert client.post("/users", json=creds).status_code == 201
    r = client.post("/login", data={"username": email, "password": "password123"})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


PROBLEM = {"title": "Two Sum", "topic": "arrays", "difficulty": "easy", "status": "stuck"}


def test_crud_filters_and_stats(client):
    h = login(client, "a@example.com")
    pid = client.post("/problems", json=PROBLEM, headers=h).json()["id"]
    assert len(client.get("/problems?search=two", headers=h).json()) == 1
    assert client.get("/problems?status=solved", headers=h).json() == []
    assert client.get("/stats", headers=h).json() == [{"topic": "arrays", "total": 1, "unsolved": 1}]
    updated = client.put(f"/problems/{pid}", json={**PROBLEM, "status": "solved"}, headers=h)
    assert updated.json()["status"] == "solved"
    assert client.delete(f"/problems/{pid}", headers=h).status_code == 204


def test_users_cannot_touch_others_problems(client):
    a, b = login(client, "a@example.com"), login(client, "b@example.com")
    pid = client.post("/problems", json=PROBLEM, headers=a).json()["id"]
    assert client.get(f"/problems/{pid}", headers=b).status_code == 404
    assert client.delete(f"/problems/{pid}", headers=b).status_code == 404


def test_auth_required_and_duplicate_email(client):
    assert client.get("/problems").status_code == 401
    login(client, "a@example.com")
    again = client.post("/users", json={"email": "a@example.com", "password": "password123"})
    assert again.status_code == 409


def test_review_schedule(client):
    from datetime import timedelta

    from app.main import today

    h = login(client, "a@example.com")
    r = client.post("/problems", json=PROBLEM, headers=h).json()
    assert r["review_on"] == str(today() + timedelta(days=1))
    assert client.get("/problems/due", headers=h).json() == []
    r = client.put(f"/problems/{r['id']}", json={**PROBLEM, "status": "solved"}, headers=h)
    assert r.json()["review_on"] == str(today() + timedelta(days=14))
