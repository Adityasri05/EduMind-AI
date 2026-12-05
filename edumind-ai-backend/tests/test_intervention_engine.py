"""
Automated tests for the Next Best Action Engine, Cognitive-Aware AI Tutor,
and Cognitive Study Planner integration.

Uses an isolated in-memory SQLite database so tests never modify edumind.db.
"""

import json

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models.schemas_db import Student, StudyPlan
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


def _create_student(
    db_session, name: str = "ActionStudent", language: str = "spanish", client=None
) -> Student:
    student = Student(name=name, preferred_language=language, learning_goal="engineering")
    db_session.add(student)
    db_session.commit()
    db_session.refresh(student)
    if client is not None:
        client.headers.update({"Authorization": f"Bearer {create_access_token(student.id)}"})
    return student


def test_next_best_action_covers_decision_rules_and_priority_ordering(
    client, db_session, monkeypatch
):
    monkeypatch.setattr(agent_service, "client", None)
    student = _create_student(db_session, "MultiSignalStudent", client=client)

    # 1. Repeated high-confidence incorrect on Wave Optics -> misconception_correction,
    #    prerequisite_learning, conceptual_clarification, immediate_revision, foundational_teaching
    for _ in range(2):
        client.post(
            "/api/v1/cognitive/attempt",
            json={
                "student_id": student.id,
                "subject": "Physics",
                "concept": "Wave Optics",
                "is_correct": False,
                "confidence": 0.90,
                "misconception_tag": "inverted_slit_ratio",
            },
        )

    # 2. Strong mastery on Algorithms (3 high-confidence correct) -> advance_difficulty
    for _ in range(3):
        client.post(
            "/api/v1/cognitive/attempt",
            json={
                "student_id": student.id,
                "subject": "CS",
                "concept": "Algorithms",
                "is_correct": True,
                "confidence": 0.90,
            },
        )

    # 3. Low-confidence correct on Binary Trees -> confidence_reinforcement
    client.post(
        "/api/v1/cognitive/attempt",
        json={
            "student_id": student.id,
            "subject": "CS",
            "concept": "Binary Trees",
            "is_correct": True,
            "confidence": 0.25,
        },
    )

    resp = client.get(f"/api/v1/cognitive/next-action/{student.id}")
    assert resp.status_code == 200
    data = resp.json()

    assert data["student_id"] == student.id
    assert data["response_source"] == "RULE_BASED"
    assert data["primary_action"]["priority"] == 1

    action_types = {r["action_type"] for r in data["recommendations"]}
    assert "misconception_correction" in action_types
    assert "prerequisite_learning" in action_types
    assert "conceptual_clarification" in action_types
    assert "immediate_revision" in action_types
    assert "foundational_teaching" in action_types
    assert "confidence_reinforcement" in action_types
    assert "advance_difficulty" in action_types

    # Verify required fields on every recommendation and non-decreasing priority order
    priorities = [r["priority"] for r in data["recommendations"]]
    assert priorities == sorted(priorities)
    for rec in data["recommendations"]:
        for key in [
            "action_type",
            "concept",
            "priority",
            "reason",
            "recommended_activity",
            "expected_learning_outcome",
            "verification_required",
        ]:
            assert key in rec


def test_next_best_action_baseline_for_new_student_and_live_ai(
    client, db_session, monkeypatch
):
    student = _create_student(db_session, "FreshStudent", client=client)

    monkeypatch.setattr(agent_service, "client", None)
    resp = client.get(f"/api/v1/cognitive/next-action/{student.id}")
    assert resp.status_code == 200
    data = resp.json()
    assert data["primary_action"]["action_type"] == "diagnostic_baseline"
    assert data["response_source"] == "RULE_BASED"

    # With LIVE_AI framing
    monkeypatch.setattr(agent_service, "client", object())
    monkeypatch.setattr(
        agent_service,
        "_call_gemini",
        lambda *args, **kwargs: json.dumps(
            {"summary": "Start with a 3-question diagnostic quiz to map your baseline."}
        ),
    )
    live_data = client.get(f"/api/v1/cognitive/next-action/{student.id}").json()
    assert live_data["response_source"] == "LIVE_AI"
    assert "diagnostic quiz" in live_data["ai_summary"]

    assert client.get("/api/v1/cognitive/next-action/99999").status_code == 403


def test_cognitive_aware_tutor_integration_rule_based_and_live_ai(
    client, db_session, monkeypatch
):
    student = _create_student(db_session, "TutorStudent", language="spanish", client=client)

    # Seed repeated error on Wave Optics
    for _ in range(2):
        client.post(
            "/api/v1/cognitive/attempt",
            json={
                "student_id": student.id,
                "subject": "Physics",
                "concept": "Wave Optics",
                "is_correct": False,
                "confidence": 0.85,
                "misconception_tag": "fringe_width_inversion",
            },
        )

    # 1. Rule-based cognitive-aware fallback when Gemini is unavailable
    monkeypatch.setattr(agent_service, "client", None)
    resp = client.post(
        "/api/v1/tutor/chat",
        data={"student_id": str(student.id), "message_text": "Explain double slit interference"},
    )
    assert resp.status_code == 200
    chat = resp.json()
    assert chat["response_source"] == "RULE_BASED"
    assert "Wave Optics" in chat["message_text"]
    assert "Spanish" in chat["message_text"]
    assert chat["verification_question"]

    # 2. LIVE_AI receives cognitive context + avoids previous explanation
    captured = []

    def fake_tutor_gemini(prompt, response_json=False):
        captured.append(prompt)
        if "Misconception Detective" in prompt:
            return json.dumps(
                {
                    "likely_misconception": "fringe_width_inversion",
                    "simple_explanation": "D and d were swapped in the fringe width formula.",
                    "step_by_step_correction": ["1. Check numerator D*lambda", "2. Check denominator d"],
                    "prerequisite_concept": "Wave Superposition & Path Difference",
                    "verification_question": "What happens to fringe width when D doubles?",
                }
            )
        return json.dumps(
            {
                "message_text": "### Explicación de Óptica Ondulatoria\nAquí tienes un ejemplo claro.",
                "steps": ["1. Paso uno", "2. Paso dos", "3. Paso tres"],
                "formulas": ["\\beta = \\frac{D\\lambda}{d}"],
                "examples": ["Experimento de Young"],
                "verification_question": "¿Qué ocurre con el ancho de franja si duplicas D?",
                "conceptMap": None,
            }
        )

    monkeypatch.setattr(agent_service, "client", object())
    monkeypatch.setattr(agent_service, "_call_gemini", fake_tutor_gemini)

    live_resp = client.post(
        "/api/v1/tutor/chat",
        data={"student_id": str(student.id), "message_text": "Explain double slit interference"},
    )
    assert live_resp.status_code == 200
    live_chat = live_resp.json()
    assert live_chat["response_source"] == "LIVE_AI"
    assert live_chat["verification_question"] == "¿Qué ocurre con el ancho de franja si duplicas D?"
    # Ensure cognitive context (weakness/misconception & previous explanation) was passed to TutorAgent
    tutor_prompt = captured[-1]
    assert "Wave Optics" in tutor_prompt
    assert "fringe_width_inversion" in tutor_prompt
    assert "spanish" in tutor_prompt.lower()
    assert "Previous explanations to AVOID repeating" in tutor_prompt


def test_study_planner_uses_cognitive_evidence_and_preserves_user_tasks(
    client, db_session, monkeypatch
):
    monkeypatch.setattr(agent_service, "client", None)
    student = _create_student(db_session, "PlannerStudent", client=client)

    # User creates a custom study task first
    create_resp = client.post(
        f"/api/v1/planner/tasks?student_id={student.id}",
        json={"title": "My Custom Calculus Review", "subject": "Mathematics", "priority": "high"},
    )
    assert create_resp.status_code == 200

    # Student records a repeated misconception on Wave Optics
    for _ in range(2):
        client.post(
            "/api/v1/cognitive/attempt",
            json={
                "student_id": student.id,
                "subject": "Physics",
                "concept": "Wave Optics",
                "is_correct": False,
                "confidence": 0.8,
            },
        )

    # Strategy endpoint integrates cognitive evidence
    strat = client.get(f"/api/v1/planner/strategy/10?student_id={student.id}")
    assert strat.status_code == 200
    strat_data = strat.json()
    assert strat_data["days_remaining"] == 10
    assert strat_data["is_emergency_mode"] is True
    assert strat_data["response_source"] == "RULE_BASED"
    assert any("Wave Optics" in b["task"] for b in strat_data["recommended_timeline"])

    # Recommendations endpoint returns cognitive actions without touching user tasks
    rec_resp = client.get(f"/api/v1/planner/recommendations/{student.id}")
    assert rec_resp.status_code == 200
    assert rec_resp.json()["existing_tasks_preserved"] == 1

    # Verify user-created task is still intact
    tasks = client.get(f"/api/v1/planner/tasks/{student.id}").json()
    assert len(tasks) == 1
    assert tasks[0]["title"] == "My Custom Calculus Review"
    assert db_session.query(StudyPlan).filter_by(student_id=student.id).count() == 1
