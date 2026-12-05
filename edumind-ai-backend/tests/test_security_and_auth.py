"""
Security, JWT Authentication, Student Isolation, and Zero-Fake-Data Tests.
"""

import datetime
import json

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models.schemas_db import QuestionBank
from app.services.auth_utils import create_access_token


@pytest.fixture()
def db_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_registration_login_and_zero_fake_data(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Real Student",
            "email": "real@example.com",
            "password": "secure-password-123",
            "learning_goal": "engineering",
        },
    )
    assert reg.status_code == 200
    data = reg.json()
    assert data["xp"] == 0
    assert data["streak"] == 0
    assert data["level"] == 1
    assert data["retention_score"] == 0.0
    assert data["readiness_score"] == 0.0
    assert data["access_token"]

    headers = {"Authorization": f"Bearer {data['access_token']}"}
    sid = data["id"]

    # Analytics & heatmap must be empty (no fabricated 42/75/92 records)
    assert client.get(f"/api/v1/analytics/student/{sid}", headers=headers).json() == []
    assert client.get(f"/api/v1/analytics/heatmap/{sid}", headers=headers).json()["heatmap"] == []

    # Leaderboard must only contain the 1 real student (no Marcus Aurelius, etc.)
    lb = client.get("/api/v1/analytics/leaderboard").json()
    assert len(lb) == 1
    assert lb[0]["name"] == "Real Student"

    # Login with wrong password fails (401); right password succeeds (200)
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"identifier": "real@example.com", "password": "wrong"},
    )
    assert bad_login.status_code == 401

    good_login = client.post(
        "/api/v1/auth/login",
        json={"identifier": "real@example.com", "password": "secure-password-123"},
    )
    assert good_login.status_code == 200
    assert good_login.json()["access_token"]


def test_expired_invalid_missing_tokens_and_cross_student_forbidden(client):
    s1 = client.post("/api/v1/auth/register", json={"name": "Student One"}).json()
    s2 = client.post("/api/v1/auth/register", json={"name": "Student Two"}).json()

    h1 = {"Authorization": f"Bearer {s1['access_token']}"}

    # Missing token -> 401
    assert client.get(f"/api/v1/cognitive/profile/{s1['id']}").status_code == 401
    assert client.get("/api/v1/auth/me").status_code == 401

    # Invalid token -> 401
    assert (
        client.get(
            f"/api/v1/cognitive/profile/{s1['id']}",
            headers={"Authorization": "Bearer invalid.jwt.token"},
        ).status_code
        == 401
    )

    # Expired token -> 401
    expired = create_access_token(
        s1["id"], expires_delta=datetime.timedelta(minutes=-5)
    )
    assert (
        client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {expired}"},
        ).status_code
        == 401
    )

    # Cross-student access -> 403 Forbidden
    assert client.get(f"/api/v1/cognitive/profile/{s2['id']}", headers=h1).status_code == 403
    assert client.get(f"/api/v1/cognitive/mastery/{s2['id']}", headers=h1).status_code == 403
    assert client.get(f"/api/v1/cognitive/misconceptions/{s2['id']}", headers=h1).status_code == 403
    assert client.get(f"/api/v1/cognitive/retention/{s2['id']}", headers=h1).status_code == 403
    assert client.get(f"/api/v1/cognitive/next-action/{s2['id']}", headers=h1).status_code == 403
    assert client.get(f"/api/v1/planner/tasks/{s2['id']}", headers=h1).status_code == 403
    assert (
        client.post(
            "/api/v1/cognitive/attempt",
            headers=h1,
            json={
                "student_id": s2["id"],
                "subject": "Math",
                "concept": "Algebra",
                "is_correct": True,
                "confidence": 0.9,
            },
        ).status_code
        == 403
    )


def test_backend_authoritative_question_answer_validation(client, db_session):
    s = client.post("/api/v1/auth/register", json={"name": "AuthoritativeStudent"}).json()
    headers = {"Authorization": f"Bearer {s['access_token']}"}

    q = QuestionBank(
        subject="Math",
        chapter="Algebra",
        question_text="What is 2 + 2?",
        options=json.dumps(["3", "4", "5", "6"]),
        correct_option=1,
        explanation_text="2 + 2 = 4",
        importance_tag="high",
        difficulty_level="easy",
    )
    db_session.add(q)
    db_session.commit()
    db_session.refresh(q)

    # Client sends is_correct=True, but selected_option=0 (wrong) -> backend must mark is_correct=False
    resp = client.post(
        "/api/v1/cognitive/attempt",
        headers=headers,
        json={
            "student_id": s["id"],
            "question_id": q.id,
            "selected_option": 0,
            "subject": "Math",
            "concept": "Algebra",
            "is_correct": True,
            "confidence": 0.8,
            "difficulty": "easy",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["attempt"]["is_correct"] is False
    assert data["attempt"]["student_answer"] == "3"
    assert data["attempt"]["expected_answer"] == "4"
