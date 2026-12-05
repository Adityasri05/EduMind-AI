"""
Automated tests for the EduMind AI Misconception Detective Engine and API.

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
from app.models.schemas_db import Student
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


def _create_student(db_session, name: str = "Test Student", client=None) -> Student:
    student = Student(name=name)
    db_session.add(student)
    db_session.commit()
    db_session.refresh(student)
    if client is not None:
        client.headers.update({"Authorization": f"Bearer {create_access_token(student.id)}"})
    return student


def test_repeated_errors_and_high_confidence_pattern(client, db_session, monkeypatch):
    monkeypatch.setattr(agent_service, "client", None)
    student = _create_student(db_session, "RepeatedErrorStudent", client=client)

    for idx, ans in enumerate(["d*lambda/D", "d/(D*lambda)"]):
        resp = client.post(
            "/api/v1/cognitive/attempt",
            json={
                "student_id": student.id,
                "subject": "Physics",
                "concept": "Wave Optics",
                "is_correct": False,
                "confidence": 0.90,
                "difficulty": "medium",
                "misconception_tag": "inverted_fringe_width_formula",
                "question_text": f"What is the fringe width formula? (Try {idx + 1})",
                "expected_answer": "D*lambda/d",
                "student_answer": ans,
            },
        )
        assert resp.status_code == 201

    report = client.get(f"/api/v1/cognitive/misconceptions/{student.id}")
    assert report.status_code == 200
    data = report.json()

    assert data["student_id"] == student.id
    assert data["overall_status"] == "misconceptions_detected"
    assert data["total_attempts_analyzed"] == 2
    assert data["total_incorrect_attempts"] == 2
    assert data["confidence_patterns_summary"]["high_confidence_incorrect_count"] == 2
    assert data["confidence_patterns_summary"]["concepts_with_repeated_errors"] == ["Wave Optics"]

    item = data["misconceptions"][0]
    assert item["concept"] == "Wave Optics"
    assert item["suspected_misconception"] == "inverted_fringe_width_formula"
    assert item["evidence_count"] == 2
    assert item["evidence_sufficient"] is True
    assert item["example_incorrect_response"] == "d/(D*lambda)"
    assert item["severity"] == "high"
    assert item["priority"] == 1
    assert "high_confidence_incorrect" in item["confidence_patterns"]
    assert "repeated_incorrect_on_concept" in item["confidence_patterns"]
    assert item["prerequisite_gap"] == "Wave Superposition & Path Difference"
    assert item["recommended_corrective_action"]
    assert item["verification_question_requirement"]
    assert item["analysis_source"] == "RULE_BASED"


def test_different_concepts_and_low_confidence_correct(client, db_session, monkeypatch):
    monkeypatch.setattr(agent_service, "client", None)
    student = _create_student(db_session, "MultiConceptStudent", client=client)

    # Concept 1: Wave Optics (3 incorrect -> high severity)
    for _ in range(3):
        client.post(
            "/api/v1/cognitive/attempt",
            json={
                "student_id": student.id,
                "subject": "Physics",
                "concept": "Wave Optics",
                "is_correct": False,
                "confidence": 0.5,
                "misconception_tag": "phase_difference_sign_error",
            },
        )

    # Concept 2: Binary Trees (2 incorrect -> medium severity)
    for _ in range(2):
        client.post(
            "/api/v1/cognitive/attempt",
            json={
                "student_id": student.id,
                "subject": "CS",
                "concept": "Binary Trees",
                "is_correct": False,
                "confidence": 0.5,
                "misconception_tag": "left_right_rotation_swap",
            },
        )

    # Concept 3: Algorithms (all correct, low confidence -> not a misconception, tracked in summary)
    client.post(
        "/api/v1/cognitive/attempt",
        json={
            "student_id": student.id,
            "subject": "CS",
            "concept": "Algorithms",
            "is_correct": True,
            "confidence": 0.25,
        },
    )

    data = client.get(f"/api/v1/cognitive/misconceptions/{student.id}").json()
    assert len(data["misconceptions"]) == 2
    concepts = [m["concept"] for m in data["misconceptions"]]
    assert concepts == ["Wave Optics", "Binary Trees"]
    assert data["confidence_patterns_summary"]["low_confidence_correct_count"] == 1
    assert data["confidence_patterns_summary"]["concepts_with_repeated_errors"] == [
        "Binary Trees",
        "Wave Optics",
    ]


def test_insufficient_evidence_for_single_error(client, db_session, monkeypatch):
    monkeypatch.setattr(agent_service, "client", None)
    student = _create_student(db_session, "SingleErrorStudent", client=client)

    client.post(
        "/api/v1/cognitive/attempt",
        json={
            "student_id": student.id,
            "subject": "Math",
            "concept": "Taylor Series",
            "is_correct": False,
            "confidence": 0.55,
            "student_answer": "x + x^2/2",
        },
    )

    data = client.get(f"/api/v1/cognitive/misconceptions/{student.id}").json()
    assert data["overall_status"] == "insufficient_evidence"
    assert len(data["misconceptions"]) == 1
    item = data["misconceptions"][0]
    assert item["evidence_count"] == 1
    assert item["evidence_sufficient"] is False
    assert item["severity"] == "low"
    assert item["suspected_misconception"].startswith("Tentative (insufficient evidence):")


def test_gemini_unavailable_falls_back_to_rule_based(client, db_session, monkeypatch):
    student = _create_student(db_session, "OfflineAIStudent", client=client)

    for _ in range(2):
        client.post(
            "/api/v1/cognitive/attempt",
            json={
                "student_id": student.id,
                "subject": "Math",
                "concept": "Integrals",
                "is_correct": False,
                "confidence": 0.8,
                "question_text": "Integrate x^2 dx",
                "expected_answer": "x^3/3 + C",
                "student_answer": "2x",
            },
        )

    # Simulate Gemini client present but API call failing/returning None
    monkeypatch.setattr(agent_service, "client", object())
    monkeypatch.setattr(agent_service, "_call_gemini", lambda *args, **kwargs: None)

    data = client.get(f"/api/v1/cognitive/misconceptions/{student.id}").json()
    item = data["misconceptions"][0]
    assert item["analysis_source"] == "RULE_BASED"
    assert item["explanation"]["prerequisite_concept"] == "Antiderivatives & Limits"
    assert len(item["explanation"]["step_by_step_correction"]) >= 1
    assert item["explanation"]["verification_question"]


def test_invalid_ai_responses_rejected_and_valid_ai_accepted(client, db_session, monkeypatch):
    student = _create_student(db_session, "AIValidationStudent", client=client)

    for _ in range(2):
        client.post(
            "/api/v1/cognitive/attempt",
            json={
                "student_id": student.id,
                "subject": "Math",
                "concept": "Integrals",
                "is_correct": False,
                "confidence": 0.8,
                "question_text": "Integrate x^2 dx",
                "expected_answer": "x^3/3 + C",
                "student_answer": "2x",
            },
        )

    monkeypatch.setattr(agent_service, "client", object())

    # 1. Malformed non-JSON string -> falls back to RULE_BASED
    monkeypatch.setattr(agent_service, "_call_gemini", lambda *args, **kwargs: "not valid json {")
    res_bad_json = client.get(f"/api/v1/cognitive/misconceptions/{student.id}").json()
    assert res_bad_json["misconceptions"][0]["analysis_source"] == "RULE_BASED"

    # 2. Valid JSON but missing required fields -> Pydantic validation rejects -> RULE_BASED
    monkeypatch.setattr(
        agent_service,
        "_call_gemini",
        lambda *args, **kwargs: json.dumps({"likely_misconception": "Differentiated instead of integrating"}),
    )
    res_incomplete = client.get(f"/api/v1/cognitive/misconceptions/{student.id}").json()
    assert res_incomplete["misconceptions"][0]["analysis_source"] == "RULE_BASED"

    # 3. Valid structured Gemini JSON -> LIVE_AI and prompt contains actual recorded context
    captured_prompts = []

    def fake_gemini(prompt, response_json=False):
        captured_prompts.append(prompt)
        return json.dumps(
            {
                "likely_misconception": "Applied differentiation power rule instead of antiderivative",
                "simple_explanation": "You differentiated x^2 to 2x instead of increasing the exponent and dividing.",
                "step_by_step_correction": [
                    "1. Recall the power rule for integration: add 1 to the exponent.",
                    "2. Divide by the new exponent (2 + 1 = 3).",
                    "3. Add the constant of integration + C.",
                ],
                "prerequisite_concept": "Power Rule for Antiderivatives",
                "verification_question": "What is the indefinite integral of x^3 dx?",
            }
        )

    monkeypatch.setattr(agent_service, "_call_gemini", fake_gemini)
    res_valid = client.get(f"/api/v1/cognitive/misconceptions/{student.id}").json()
    item = res_valid["misconceptions"][0]
    assert item["analysis_source"] == "LIVE_AI"
    assert item["suspected_misconception"] == "Applied differentiation power rule instead of antiderivative"
    assert item["prerequisite_gap"] == "Power Rule for Antiderivatives"
    assert item["explanation"]["verification_question"] == "What is the indefinite integral of x^3 dx?"
    assert "Integrate x^2 dx" in captured_prompts[0]
    assert "x^3/3 + C" in captured_prompts[0]
    assert "2x" in captured_prompts[0]

    # Cross-student access returns 403
    assert client.get("/api/v1/cognitive/misconceptions/99999").status_code == 403
