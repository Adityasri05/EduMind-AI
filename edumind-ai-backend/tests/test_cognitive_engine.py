"""
Automated tests for the EduMind AI Cognitive Learning Engine and API.

Uses an isolated in-memory SQLite database so tests never modify edumind.db.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models.schemas_db import ConceptMastery, LearningAttempt, Student
from app.services.auth_utils import create_access_token
from app.services.cognitive_engine import MIN_EVIDENCE_THRESHOLD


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


def _create_student(db_session, name: str = "Test Student") -> tuple[Student, dict]:
    student = Student(name=name)
    db_session.add(student)
    db_session.commit()
    db_session.refresh(student)
    return student, {"Authorization": f"Bearer {create_access_token(student.id)}"}


def test_correct_answer_recording_and_never_100_on_single_attempt(client, db_session):
    student, headers = _create_student(db_session, "Alice")

    resp = client.post(
        "/api/v1/cognitive/attempt",
        headers=headers,
        json={
            "student_id": student.id,
            "subject": "Mathematics",
            "concept": "Taylor Series",
            "is_correct": True,
            "confidence": 0.9,
            "response_time_seconds": 12.5,
            "difficulty": "medium",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["status"] == "recorded"
    assert data["attempt"]["is_correct"] is True
    assert data["attempt"]["concept"] == "Taylor Series"
    assert data["concept_mastery"]["attempt_count"] == 1
    assert data["concept_mastery"]["correct_count"] == 1
    # Never report 100% mastery based on a single correct answer
    assert data["concept_mastery"]["mastery_score"] < 100.0
    assert data["evidence_sufficiency"]["sufficient"] is False
    assert data["evidence_sufficiency"]["status"] == "insufficient"

    # Verify persisted in DB
    assert db_session.query(LearningAttempt).filter_by(student_id=student.id).count() == 1
    assert db_session.query(ConceptMastery).filter_by(student_id=student.id).count() == 1


def test_incorrect_answer_recording_and_misconception_tracking(client, db_session):
    student, headers = _create_student(db_session, "Bob")

    resp = client.post(
        "/api/v1/cognitive/attempt",
        headers=headers,
        json={
            "student_id": student.id,
            "subject": "Physics",
            "concept": "Wave Optics",
            "is_correct": False,
            "confidence": 0.85,
            "response_time_seconds": 18.0,
            "difficulty": "hard",
            "misconception_tag": "inverted_slit_spacing_ratio",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["attempt"]["is_correct"] is False
    assert data["attempt"]["misconception_tag"] == "inverted_slit_spacing_ratio"
    assert data["concept_mastery"]["mastery_score"] == 0.0
    assert data["concept_mastery"]["correct_count"] == 0

    profile = client.get(f"/api/v1/cognitive/profile/{student.id}", headers=headers).json()
    assert profile["top_misconceptions"] == [
        {"tag": "inverted_slit_spacing_ratio", "count": 1}
    ]


def test_mastery_calculation_recency_and_difficulty_weighting(client, db_session):
    s_recent_fail, h_fail = _create_student(db_session, "RecentFail")
    s_recent_pass, h_pass = _create_student(db_session, "RecentPass")

    # Student 1: 2 correct then 1 wrong (recent mistake)
    for is_correct in [True, True, False]:
        client.post(
            "/api/v1/cognitive/attempt",
            headers=h_fail,
            json={
                "student_id": s_recent_fail.id,
                "subject": "CS",
                "concept": "Binary Trees",
                "is_correct": is_correct,
                "confidence": 0.7,
                "difficulty": "medium",
            },
        )

    # Student 2: 1 wrong then 2 correct (recent improvement)
    for is_correct in [False, True, True]:
        client.post(
            "/api/v1/cognitive/attempt",
            headers=h_pass,
            json={
                "student_id": s_recent_pass.id,
                "subject": "CS",
                "concept": "Binary Trees",
                "is_correct": is_correct,
                "confidence": 0.7,
                "difficulty": "medium",
            },
        )

    m_fail = client.get(f"/api/v1/cognitive/mastery/{s_recent_fail.id}", headers=h_fail).json()[0]
    m_pass = client.get(f"/api/v1/cognitive/mastery/{s_recent_pass.id}", headers=h_pass).json()[0]

    # Same 2/3 accuracy, but recency weighting rewards recent improvement
    assert m_pass["mastery_score"] > m_fail["mastery_score"]

    # Difficulty weighting: hard correct + easy wrong > easy correct + hard wrong
    s_hard_win, h_hard = _create_student(db_session, "HardWin")
    s_easy_win, h_easy = _create_student(db_session, "EasyWin")

    for diff, ok in [("easy", False), ("medium", True), ("hard", True)]:
        client.post(
            "/api/v1/cognitive/attempt",
            headers=h_hard,
            json={
                "student_id": s_hard_win.id,
                "subject": "Math",
                "concept": "Integrals",
                "is_correct": ok,
                "confidence": 0.6,
                "difficulty": diff,
            },
        )

    for diff, ok in [("hard", False), ("medium", True), ("easy", True)]:
        client.post(
            "/api/v1/cognitive/attempt",
            headers=h_easy,
            json={
                "student_id": s_easy_win.id,
                "subject": "Math",
                "concept": "Integrals",
                "is_correct": ok,
                "confidence": 0.6,
                "difficulty": diff,
            },
        )

    hard_score = client.get(f"/api/v1/cognitive/mastery/{s_hard_win.id}", headers=h_hard).json()[0]["mastery_score"]
    easy_score = client.get(f"/api/v1/cognitive/mastery/{s_easy_win.id}", headers=h_easy).json()[0]["mastery_score"]
    assert hard_score > easy_score


def test_confidence_calibration_tracking(client, db_session):
    overconf, h_over = _create_student(db_session, "Overconfident")
    underconf, h_under = _create_student(db_session, "Underconfident")

    # High confidence (0.95) but 0% accuracy -> overconfident
    for _ in range(MIN_EVIDENCE_THRESHOLD):
        client.post(
            "/api/v1/cognitive/attempt",
            headers=h_over,
            json={
                "student_id": overconf.id,
                "subject": "Physics",
                "concept": "Thermodynamics",
                "is_correct": False,
                "confidence": 0.95,
                "difficulty": "medium",
            },
        )

    # Low confidence (0.2) but 100% accuracy -> underconfident
    for _ in range(MIN_EVIDENCE_THRESHOLD):
        client.post(
            "/api/v1/cognitive/attempt",
            headers=h_under,
            json={
                "student_id": underconf.id,
                "subject": "Physics",
                "concept": "Thermodynamics",
                "is_correct": True,
                "confidence": 0.2,
                "difficulty": "medium",
            },
        )

    p_over = client.get(f"/api/v1/cognitive/profile/{overconf.id}", headers=h_over).json()
    p_under = client.get(f"/api/v1/cognitive/profile/{underconf.id}", headers=h_under).json()

    assert p_over["calibration_status"] == "overconfident"
    assert p_over["calibration_error"] == pytest.approx(0.95, abs=1e-3)
    assert p_under["calibration_status"] == "underconfident"
    assert p_under["calibration_error"] == pytest.approx(0.8, abs=1e-3)


def test_insufficient_evidence_handling(client, db_session):
    student, headers = _create_student(db_session, "NewLearner")

    # Zero attempts
    empty_profile = client.get(f"/api/v1/cognitive/profile/{student.id}", headers=headers).json()
    assert empty_profile["total_attempts"] == 0
    assert empty_profile["overall_mastery"] == 0.0
    assert empty_profile["evidence_sufficiency"]["sufficient"] is False
    assert empty_profile["evidence_sufficiency"]["status"] == "none"

    # Below MIN_EVIDENCE_THRESHOLD (e.g. 2 correct attempts)
    for _ in range(MIN_EVIDENCE_THRESHOLD - 1):
        client.post(
            "/api/v1/cognitive/attempt",
            headers=headers,
            json={
                "student_id": student.id,
                "subject": "Math",
                "concept": "Eigenvalues",
                "is_correct": True,
                "confidence": 0.8,
                "difficulty": "medium",
            },
        )

    profile = client.get(f"/api/v1/cognitive/profile/{student.id}", headers=headers).json()
    assert profile["evidence_sufficiency"]["sufficient"] is False
    assert profile["evidence_sufficiency"]["status"] == "insufficient"
    assert "Eigenvalues" in profile["insufficient_evidence_concepts"]
    assert "Eigenvalues" not in profile["strengths"]
    assert "Eigenvalues" not in profile["weaknesses"]


def test_student_isolation_and_validation(client, db_session):
    student_a, h_a = _create_student(db_session, "StudentA")
    student_b, h_b = _create_student(db_session, "StudentB")

    for _ in range(MIN_EVIDENCE_THRESHOLD):
        client.post(
            "/api/v1/cognitive/attempt",
            headers=h_a,
            json={
                "student_id": student_a.id,
                "subject": "Biology",
                "concept": "Cellular Respiration",
                "is_correct": True,
                "confidence": 0.85,
                "difficulty": "medium",
            },
        )

    # Student B must have zero attempts and zero mastery
    b_mastery = client.get(f"/api/v1/cognitive/mastery/{student_b.id}", headers=h_b).json()
    b_profile = client.get(f"/api/v1/cognitive/profile/{student_b.id}", headers=h_b).json()
    assert b_mastery == []
    assert b_profile["total_attempts"] == 0
    assert b_profile["strengths"] == []

    # Validation error for out-of-range confidence
    bad_resp = client.post(
        "/api/v1/cognitive/attempt",
        headers=h_a,
        json={
            "student_id": student_a.id,
            "subject": "Biology",
            "concept": "Cellular Respiration",
            "is_correct": True,
            "confidence": 1.5,
            "difficulty": "medium",
        },
    )
    assert bad_resp.status_code == 422

    # Cross-student access returns 403
    assert client.get("/api/v1/cognitive/profile/99999", headers=h_a).status_code == 403
    assert client.get("/api/v1/cognitive/mastery/99999", headers=h_a).status_code == 403

    # Existing root endpoint still works
    assert client.get("/").status_code == 200
