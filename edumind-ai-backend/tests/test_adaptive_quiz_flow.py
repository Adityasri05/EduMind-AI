"""
End-to-end tests for the upgraded Adaptive Quiz flow:
- Persistent QuestionBank records (no random IDs)
- Individual answer + confidence + response time recording via /cognitive/attempt
- Legacy /quiz/submit compatibility
- Adaptive difficulty & concept progression rules
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models.schemas_db import QuestionBank, Student
from app.services import agents as agent_service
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


def _create_student(db_session, name: str = "QuizStudent") -> tuple[Student, dict]:
    student = Student(name=name)
    db_session.add(student)
    db_session.commit()
    db_session.refresh(student)
    return student, {"Authorization": f"Bearer {create_access_token(student.id)}"}


def test_question_bank_persistence_and_full_quiz_submission_flow(
    client, db_session, monkeypatch
):
    monkeypatch.setattr(agent_service, "client", None)
    student, headers = _create_student(db_session, "FullFlowStudent")

    # 1. Generate question -> persisted in QuestionBank (not random ID)
    q_resp = client.get(
        f"/api/v1/quiz/generate?chapter=Taylor%20Series&difficulty=medium&student_id={student.id}"
    )
    assert q_resp.status_code == 200
    q_data = q_resp.json()
    db_q = db_session.query(QuestionBank).filter_by(id=q_data["id"]).first()
    assert db_q is not None
    assert db_q.chapter == "Taylor Series"

    # 2. Submit individual attempt to cognitive API + legacy /quiz/submit
    attempt_resp = client.post(
        "/api/v1/cognitive/attempt",
        headers=headers,
        json={
            "student_id": student.id,
            "question_id": q_data["id"],
            "subject": q_data["subject"],
            "concept": q_data["chapter"],
            "is_correct": True,
            "confidence": 1.0,
            "response_time_seconds": 8.4,
            "difficulty": q_data["difficulty_level"],
            "question_text": q_data["question_text"],
            "expected_answer": q_data["options"][q_data["correct_option"]],
            "student_answer": q_data["options"][q_data["correct_option"]],
        },
    )
    assert attempt_resp.status_code == 201
    assert attempt_resp.json()["attempt"]["question_id"] == q_data["id"]

    legacy_resp = client.post(
        f"/api/v1/quiz/submit?student_id={student.id}&subject={q_data['subject']}&chapter={q_data['chapter']}&score=100",
        headers=headers,
    )
    assert legacy_resp.status_code == 200

    # 3. Fetch misconceptions & next-action
    assert client.get(f"/api/v1/cognitive/misconceptions/{student.id}", headers=headers).status_code == 200
    assert client.get(f"/api/v1/cognitive/next-action/{student.id}", headers=headers).status_code == 200

    # 4. High confidence correct -> next question increases difficulty to hard
    next_q = client.get(
        f"/api/v1/quiz/generate?chapter=Taylor%20Series&difficulty=medium&student_id={student.id}"
    ).json()
    assert next_q["difficulty_level"] == "hard"


def test_adaptive_rules_repeated_errors_low_conf_and_mastery_progression(
    client, db_session, monkeypatch
):
    monkeypatch.setattr(agent_service, "client", None)

    # Rule 1: Repeated incorrect -> reduce difficulty & teach prerequisite
    s_err, h_err = _create_student(db_session, "ErrStudent")
    for _ in range(2):
        client.post(
            "/api/v1/cognitive/attempt",
            headers=h_err,
            json={
                "student_id": s_err.id,
                "subject": "Mathematics",
                "concept": "Taylor Series",
                "is_correct": False,
                "confidence": 0.75,
                "difficulty": "medium",
            },
        )
    q_err = client.get(
        f"/api/v1/quiz/generate?chapter=Taylor%20Series&difficulty=medium&student_id={s_err.id}"
    ).json()
    assert q_err["difficulty_level"] == "easy"
    assert q_err["chapter"] == "Derivatives & Power Series"

    # Rule 2: Correct with low confidence -> reinforce same concept & difficulty
    s_low, h_low = _create_student(db_session, "LowConfStudent")
    client.post(
        "/api/v1/cognitive/attempt",
        headers=h_low,
        json={
            "student_id": s_low.id,
            "subject": "Physics",
            "concept": "Wave Optics",
            "is_correct": True,
            "confidence": 0.25,
            "difficulty": "medium",
        },
    )
    q_low = client.get(
        f"/api/v1/quiz/generate?chapter=Wave%20Optics&difficulty=medium&student_id={s_low.id}"
    ).json()
    assert q_low["chapter"] == "Wave Optics"
    assert q_low["difficulty_level"] == "medium"

    # Rule 4: Repeated successful performance (>=3 attempts, >=75% mastery) -> more challenging concept
    s_master, h_master = _create_student(db_session, "MasterStudent")
    for _ in range(3):
        client.post(
            "/api/v1/cognitive/attempt",
            headers=h_master,
            json={
                "student_id": s_master.id,
                "subject": "Mathematics",
                "concept": "Taylor Series",
                "is_correct": True,
                "confidence": 0.9,
                "difficulty": "medium",
            },
        )
    q_master = client.get(
        f"/api/v1/quiz/generate?chapter=Taylor%20Series&difficulty=medium&student_id={s_master.id}"
    ).json()
    assert q_master["chapter"] == "Maclaurin Expansion"
