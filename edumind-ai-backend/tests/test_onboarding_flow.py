"""
End-to-end tests for the complete Student Authentication & Onboarding Journey.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app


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


def test_complete_student_onboarding_and_returning_user_flow(client):
    # 1. New student signs up
    signup = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Aditi Sharma",
            "email": "aditi@example.com",
            "password": "password123",
        },
    )
    assert signup.status_code == 200
    s_data = signup.json()
    assert s_data["onboarding_completed"] is False
    token = s_data["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Onboarding status is incomplete -> triggers Get Started / Setup
    status_before = client.get("/api/v1/auth/onboarding/status", headers=headers).json()
    assert status_before["onboarding_completed"] is False
    assert "education_level" in status_before["missing_fields"]

    # 3. Student completes multi-step profile setup
    complete_resp = client.post(
        "/api/v1/auth/onboarding/complete",
        headers=headers,
        json={
            "full_name": "Aditi Sharma",
            "profile_picture": None,
            "age_range": "16-18",
            "education_level": "High School",
            "institution_name": "National Public School",
            "class_level": "Grade 12",
            "academic_year": "2026",
            "primary_subjects": ["Mathematics", "Physics", "Computer Science"],
            "learning_style": "visual",
            "preferred_language": "english",
            "daily_study_availability": "2-4 hours/day",
            "session_duration": "45 mins",
            "learning_goals": ["Exam preparation", "Conceptual understanding"],
        },
    )
    assert complete_resp.status_code == 200
    completed = complete_resp.json()
    assert completed["onboarding_completed"] is True
    assert completed["education_level"] == "High School"
    assert completed["primary_subjects"] == ["Mathematics", "Physics", "Computer Science"]
    assert completed["learning_goals"] == ["Exam preparation", "Conceptual understanding"]

    # 4-6. Page refresh (/auth/me) preserves authenticated state & onboarding_completed
    me_resp = client.get("/api/v1/auth/me", headers=headers)
    assert me_resp.status_code == 200
    assert me_resp.json()["onboarding_completed"] is True

    # 7-9. Student logs out and signs in again -> goes directly to dashboard
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"identifier": "aditi@example.com", "password": "password123"},
    )
    assert login_resp.status_code == 200
    login_data = login_resp.json()
    assert login_data["onboarding_completed"] is True
    assert login_data["institution_name"] == "National Public School"


def test_incomplete_profile_returning_user_validation_and_isolation(client):
    # 10. Student with incomplete profile signs out and signs back in
    reg_incomplete = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Incomplete User",
            "email": "incomplete@example.com",
            "password": "password123",
        },
    )
    assert reg_incomplete.status_code == 200
    h_inc = {"Authorization": f"Bearer {reg_incomplete.json()['access_token']}"}

    # Partial update via PUT /auth/profile does NOT mark onboarding_completed=True
    put_resp = client.put(
        "/api/v1/auth/profile",
        headers=h_inc,
        json={"education_level": "High School"},
    )
    assert put_resp.status_code == 200
    assert put_resp.json()["onboarding_completed"] is False

    relogin = client.post(
        "/api/v1/auth/login",
        json={"identifier": "incomplete@example.com", "password": "password123"},
    ).json()
    assert relogin["onboarding_completed"] is False

    # 11. Invalid profile submission (empty subjects/goals) rejected with 422
    bad_complete = client.post(
        "/api/v1/auth/onboarding/complete",
        headers=h_inc,
        json={
            "full_name": "Incomplete User",
            "education_level": "High School",
            "class_level": "12",
            "academic_year": "2026",
            "primary_subjects": [],
            "learning_style": "visual",
            "preferred_language": "english",
            "daily_study_availability": "1-2 hours/day",
            "session_duration": "30 mins",
            "learning_goals": ["Exam preparation"],
        },
    )
    assert bad_complete.status_code == 422

    # Unauthenticated access rejected with 401
    assert client.get("/api/v1/auth/profile").status_code == 401
    assert client.get("/api/v1/auth/onboarding/status").status_code == 401

    # 12. One student cannot access another student's profile
    other = client.post(
        "/api/v1/auth/register",
        json={"name": "Other Student", "email": "other@example.com", "password": "password123"},
    ).json()
    assert client.get(f"/api/v1/auth/student/{other['id']}", headers=h_inc).status_code == 403
