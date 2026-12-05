"""
Full 11-step End-to-End Integration Audit Test for EduMind AI.

Uses an isolated in-memory SQLite database so it never pollutes edumind.db.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models.schemas_db import LearningAttempt
from app.services import agents as agent_service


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


def test_complete_end_to_end_learning_scenario(client, db_session, monkeypatch):
    monkeypatch.setattr(agent_service, "client", None)

    # 1. Complete student onboarding
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Audit Demo Student",
            "learning_goal": "engineering",
            "preferred_language": "english",
            "learning_style": "visual",
        },
    )
    assert reg.status_code == 200
    student_id = reg.json()["id"]
    client.headers.update({"Authorization": f"Bearer {reg.json()['access_token']}"})

    # 2-4. Attempt multiple questions on one concept (correct & incorrect, varying confidence)
    q1 = client.get(f"/api/v1/quiz/generate?chapter=Wave%20Optics&difficulty=medium&student_id={student_id}")
    assert q1.status_code == 200
    q1_data = q1.json()

    attempts_payloads = [
        {"is_correct": False, "confidence": 0.90, "tag": "inverted_slit_ratio"},
        {"is_correct": False, "confidence": 0.85, "tag": "inverted_slit_ratio"},
        {"is_correct": True, "confidence": 0.35, "tag": None},
    ]
    for item in attempts_payloads:
        res = client.post(
            "/api/v1/cognitive/attempt",
            json={
                "student_id": student_id,
                "question_id": q1_data["id"],
                "subject": "Physics",
                "concept": "Wave Optics",
                "is_correct": item["is_correct"],
                "confidence": item["confidence"],
                "response_time_seconds": 11.2,
                "difficulty": "medium",
                "misconception_tag": item["tag"],
            },
        )
        assert res.status_code == 201

    # 5. Verify attempts persist in DB
    persisted_count = db_session.query(LearningAttempt).filter_by(student_id=student_id).count()
    assert persisted_count == 3

    # 6. Verify mastery calculation
    mastery_before = client.get(f"/api/v1/cognitive/mastery/{student_id}").json()
    assert len(mastery_before) == 1
    assert mastery_before[0]["concept"] == "Wave Optics"
    assert 0.0 < mastery_before[0]["mastery_score"] < 100.0
    score_before = mastery_before[0]["mastery_score"]

    # 7. Verify misconception detection
    misc = client.get(f"/api/v1/cognitive/misconceptions/{student_id}").json()
    assert misc["overall_status"] == "misconceptions_detected"
    assert misc["misconceptions"][0]["concept"] == "Wave Optics"
    assert misc["misconceptions"][0]["evidence_count"] == 2

    # 8. Verify retention estimates
    ret = client.get(f"/api/v1/cognitive/retention/{student_id}").json()
    assert ret["overall_status"] == "active"
    assert ret["concepts"][0]["concept"] == "Wave Optics"
    assert ret["concepts"][0]["retention_estimate"] is not None

    # 9. Verify next-best-action recommendations
    action = client.get(f"/api/v1/cognitive/next-action/{student_id}").json()
    assert action["primary_action"]["priority"] == 1
    assert action["primary_action"]["action_type"] in {
        "misconception_correction",
        "prerequisite_learning",
    }

    # 10. Subsequent correct answer updates the profile (higher mastery)
    client.post(
        "/api/v1/cognitive/attempt",
        json={
            "student_id": student_id,
            "subject": "Physics",
            "concept": "Wave Optics",
            "is_correct": True,
            "confidence": 0.85,
            "response_time_seconds": 7.5,
            "difficulty": "medium",
        },
    )
    profile_after = client.get(f"/api/v1/cognitive/profile/{student_id}").json()
    assert profile_after["total_attempts"] == 4
    assert profile_after["concepts"][0]["mastery_score"] > score_before
