"""
Automated tests for the EduMind AI Predictive Retention Engine.

Uses an isolated in-memory SQLite database so tests never modify edumind.db.
"""

import datetime
import math

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models.schemas_db import RetentionReview, SpacedRepetitionCard, Student
from app.services.auth_utils import create_access_token
from app.services.retention_engine import PredictiveRetentionEngine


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


def _create_student(db_session, name: str = "Retention Student", client=None) -> Student:
    student = Student(name=name)
    db_session.add(student)
    db_session.commit()
    db_session.refresh(student)
    if client is not None:
        client.headers.update({"Authorization": f"Bearer {create_access_token(student.id)}"})
    return student


def test_successful_recall_intervals_and_spaced_card_sync(client, db_session):
    student = _create_student(db_session, "SuccessRecallStudent", client=client)

    # Add an existing spaced repetition card to verify reuse/sync
    card = SpacedRepetitionCard(
        student_id=student.id,
        concept="Taylor Series",
        subject="Mathematics",
        memory_strength=40,
        next_review_due="Now",
    )
    db_session.add(card)
    db_session.commit()
    db_session.refresh(card)

    # 1. Low confidence correct -> 1 day
    client.post(
        "/api/v1/cognitive/attempt",
        json={
            "student_id": student.id,
            "subject": "Mathematics",
            "concept": "LowConfConcept",
            "is_correct": True,
            "confidence": 0.30,
        },
    )
    # 2. Medium confidence correct -> 2 days
    client.post(
        "/api/v1/cognitive/attempt",
        json={
            "student_id": student.id,
            "subject": "Mathematics",
            "concept": "MedConfConcept",
            "is_correct": True,
            "confidence": 0.60,
        },
    )
    # 3. High confidence correct -> 4 days
    client.post(
        "/api/v1/cognitive/attempt",
        json={
            "student_id": student.id,
            "subject": "Mathematics",
            "concept": "Taylor Series",
            "is_correct": True,
            "confidence": 0.90,
        },
    )

    ret = client.get(f"/api/v1/cognitive/retention/{student.id}")
    assert ret.status_code == 200
    data = ret.json()
    assert data["overall_status"] == "active"
    assert "estimate" in data["estimate_disclaimer"].lower()
    assert "not a scientifically validated prediction" in data["estimate_disclaimer"].lower()

    by_concept = {c["concept"]: c for c in data["concepts"]}
    assert by_concept["LowConfConcept"]["recommended_interval_label"] == "1 day"
    assert by_concept["MedConfConcept"]["recommended_interval_label"] == "2 days"
    assert by_concept["Taylor Series"]["recommended_interval_label"] == "4 days"

    # Verify SpacedRepetitionCard was synced
    db_session.refresh(card)
    assert card.next_review_due == "4 days"
    assert card.memory_strength >= 95

    # Repeated successful recall via existing spaced-cards/review endpoint -> interval grows (> 4 days)
    review_resp = client.post(
        f"/api/v1/quiz/spaced-cards/review?card_id={card.id}&know_it=true"
    )
    assert review_resp.status_code == 200
    review_data = review_resp.json()
    assert review_data["next_review_due"] != "4 days"

    ret_after = client.get(f"/api/v1/cognitive/retention/{student.id}").json()
    ts_after = next(c for c in ret_after["concepts"] if c["concept"] == "Taylor Series")
    assert ts_after["evidence_count"] == 2
    assert ts_after["memory_stability"] > by_concept["Taylor Series"]["memory_stability"]


def test_failed_recall_schedules_10_to_30_minutes_and_high_priority(client, db_session):
    student = _create_student(db_session, "FailedRecallStudent", client=client)

    resp = client.post(
        "/api/v1/cognitive/attempt",
        json={
            "student_id": student.id,
            "subject": "Physics",
            "concept": "Wave Optics",
            "is_correct": False,
            "confidence": 0.85,
            "difficulty": "medium",
        },
    )
    assert resp.status_code == 201

    review_row = (
        db_session.query(RetentionReview)
        .filter_by(student_id=student.id, concept="Wave Optics")
        .first()
    )
    assert review_row is not None
    assert 10 <= review_row.recommended_interval_minutes <= 30

    ret = client.get(f"/api/v1/cognitive/retention/{student.id}").json()
    assert "Wave Optics" in ret["high_priority_concepts"]
    item = ret["concepts"][0]
    assert item["concept"] == "Wave Optics"
    assert item["review_priority"] == "high"
    assert item["evidence_count"] == 1


def test_exponential_decay_over_time(db_session):
    student = _create_student(db_session, "DecayStudent")
    t0 = datetime.datetime(2026, 1, 1, 12, 0, 0)

    review = PredictiveRetentionEngine.record_review(
        db_session,
        student_id=student.id,
        subject="CS",
        concept="Binary Trees",
        is_correct=True,
        confidence=0.60,
        difficulty="medium",
        reviewed_at=t0,
    )

    # At t = 0 days: retention == R0
    r_day0 = PredictiveRetentionEngine.get_student_retention(
        db_session, student.id, as_of=t0
    )["concepts"][0]
    assert r_day0["retention_estimate"] == pytest.approx(review.initial_retention, abs=0.05)

    # At t = 1 day: R(1) = R0 * exp(-1 / S)
    t1 = t0 + datetime.timedelta(days=1)
    r_day1 = PredictiveRetentionEngine.get_student_retention(
        db_session, student.id, as_of=t1
    )["concepts"][0]
    expected_r1 = round(
        review.initial_retention * math.exp(-1.0 / review.memory_stability_days), 2
    )
    assert r_day1["retention_estimate"] == pytest.approx(expected_r1, abs=0.05)
    assert r_day1["retention_estimate"] < r_day0["retention_estimate"]

    # At t = 5 days (past 2-day next_review): decayed further and priority becomes high
    t5 = t0 + datetime.timedelta(days=5)
    r_day5 = PredictiveRetentionEngine.get_student_retention(
        db_session, student.id, as_of=t5
    )["concepts"][0]
    assert r_day5["retention_estimate"] < r_day1["retention_estimate"]
    assert r_day5["review_priority"] == "high"


def test_insufficient_history_does_not_invent_predictions(client, db_session):
    student = _create_student(db_session, "NoHistoryStudent", client=client)

    resp = client.get(f"/api/v1/cognitive/retention/{student.id}")
    assert resp.status_code == 200
    data = resp.json()

    assert data["student_id"] == student.id
    assert data["overall_status"] == "insufficient_history"
    assert data["high_priority_concepts"] == []
    assert data["concepts"] == []
    assert "estimate" in data["estimate_disclaimer"].lower()

    # Cross-student access returns 403
    assert client.get("/api/v1/cognitive/retention/99999").status_code == 403
