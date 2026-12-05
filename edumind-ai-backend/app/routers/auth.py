import json
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.schemas_db import Student
from app.schemas.validation import (
    OnboardingStatusResponse,
    StudentCreate,
    StudentLogin,
    StudentOnboardingComplete,
    StudentProfileUpdate,
    StudentResponse,
)
from app.services.auth_utils import (
    create_access_token,
    get_current_student,
    hash_password,
    verify_password,
    verify_student_ownership,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _parse_json_list(raw: str | None) -> List[str]:
    if not raw:
        return []
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, list):
            return [str(item) for item in parsed if str(item).strip()]
    except (ValueError, TypeError):
        pass
    return []


def _student_to_dict(student: Student, token: str | None = None) -> dict:
    return {
        "id": student.id,
        "name": student.name,
        "email": student.email,
        "class_level": student.class_level,
        "preferred_dialect": student.preferred_dialect,
        "board": student.board,
        "learning_goal": student.learning_goal,
        "preferred_language": student.preferred_language,
        "learning_style": student.learning_style,
        "onboarding_completed": bool(student.onboarding_completed),
        "profile_picture": student.profile_picture,
        "age_range": student.age_range,
        "education_level": student.education_level,
        "institution_name": student.institution_name,
        "academic_year": student.academic_year,
        "primary_subjects": _parse_json_list(student.primary_subjects),
        "daily_study_availability": student.daily_study_availability,
        "session_duration": student.session_duration,
        "learning_goals": _parse_json_list(student.learning_goals),
        "retention_score": student.retention_score,
        "readiness_score": student.readiness_score,
        "xp": student.xp,
        "streak": student.streak,
        "level": student.level,
        "study_hours": student.study_hours,
        "offline_mode": student.offline_mode,
        "created_at": student.created_at,
        "access_token": token,
        "token_type": "bearer" if token else None,
    }


def _missing_onboarding_fields(student: Student) -> List[str]:
    missing: List[str] = []
    if not (student.name and student.name.strip()):
        missing.append("full_name")
    if not (student.education_level and student.education_level.strip()):
        missing.append("education_level")
    if not (student.class_level and student.class_level.strip()):
        missing.append("class_level")
    if not (student.academic_year and student.academic_year.strip()):
        missing.append("academic_year")
    if not _parse_json_list(student.primary_subjects):
        missing.append("primary_subjects")
    if not (student.daily_study_availability and student.daily_study_availability.strip()):
        missing.append("daily_study_availability")
    if not (student.session_duration and student.session_duration.strip()):
        missing.append("session_duration")
    if not _parse_json_list(student.learning_goals):
        missing.append("learning_goals")
    return missing


def _map_primary_goal(goals: List[str]) -> str:
    joined = " ".join(goals).lower()
    if "exam" in joined or "competitive" in joined:
        return "engineering"
    if "skill" in joined or "coding" in joined:
        return "coding"
    return "high_school"


@router.post("/register", response_model=StudentResponse)
def register_student(student_in: StudentCreate, db: Session = Depends(get_db)):
    phone_number = student_in.phone_number.strip() if student_in.phone_number else None
    email = student_in.email.strip().lower() if student_in.email else None

    if phone_number:
        existing = db.query(Student).filter(Student.phone_number == phone_number).first()
        if existing:
            token = create_access_token(existing.id)
            return _student_to_dict(existing, token)

    if email:
        existing_email = db.query(Student).filter(Student.email == email).first()
        if existing_email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="An account with this email already exists. Please sign in.",
            )

    pw_hash = hash_password(student_in.password) if student_in.password else None

    new_student = Student(
        name=student_in.name.strip(),
        phone_number=phone_number,
        email=email,
        password_hash=pw_hash,
        class_level=student_in.class_level,
        preferred_dialect=student_in.preferred_dialect,
        board=student_in.board,
        learning_goal=student_in.learning_goal,
        preferred_language=student_in.preferred_language,
        learning_style=student_in.learning_style,
        onboarding_completed=False,
        retention_score=0.0,
        readiness_score=0.0,
        xp=0,
        streak=0,
        level=1,
        study_hours=0.0,
        offline_mode=False,
    )

    db.add(new_student)
    db.commit()
    db.refresh(new_student)

    token = create_access_token(new_student.id)
    return _student_to_dict(new_student, token)


@router.post("/login", response_model=StudentResponse)
def login_student(credentials: StudentLogin, db: Session = Depends(get_db)):
    ident = credentials.identifier.strip()
    student = (
        db.query(Student)
        .filter(
            or_(
                Student.email == ident.lower(),
                Student.phone_number == ident,
                Student.name == ident,
            )
        )
        .order_by(Student.id.desc())
        .first()
    )
    if not student:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if student.password_hash:
        if not credentials.password or not verify_password(
            credentials.password, student.password_hash
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password.",
            )

    token = create_access_token(student.id)
    return _student_to_dict(student, token)


@router.get("/me", response_model=StudentResponse)
def get_me(current_student: Student = Depends(get_current_student)):
    return _student_to_dict(current_student)


@router.get("/profile", response_model=StudentResponse)
def get_authenticated_profile(current_student: Student = Depends(get_current_student)):
    return _student_to_dict(current_student)


@router.put("/profile", response_model=StudentResponse)
def update_authenticated_profile(
    profile_in: StudentProfileUpdate,
    db: Session = Depends(get_db),
    current_student: Student = Depends(get_current_student),
):
    if profile_in.full_name is not None:
        current_student.name = profile_in.full_name.strip()
    if profile_in.profile_picture is not None:
        current_student.profile_picture = profile_in.profile_picture.strip() or None
    if profile_in.age_range is not None:
        current_student.age_range = profile_in.age_range.strip() or None
    if profile_in.education_level is not None:
        current_student.education_level = profile_in.education_level.strip() or None
    if profile_in.institution_name is not None:
        current_student.institution_name = profile_in.institution_name.strip() or None
    if profile_in.class_level is not None:
        current_student.class_level = profile_in.class_level.strip()
    if profile_in.academic_year is not None:
        current_student.academic_year = profile_in.academic_year.strip() or None
    if profile_in.primary_subjects is not None:
        cleaned = [s.strip() for s in profile_in.primary_subjects if s.strip()]
        current_student.primary_subjects = json.dumps(cleaned)
    if profile_in.learning_style is not None:
        current_student.learning_style = profile_in.learning_style.strip().lower()
    if profile_in.preferred_language is not None:
        current_student.preferred_language = profile_in.preferred_language.strip().lower()
    if profile_in.daily_study_availability is not None:
        current_student.daily_study_availability = profile_in.daily_study_availability.strip()
    if profile_in.session_duration is not None:
        current_student.session_duration = profile_in.session_duration.strip()
    if profile_in.learning_goals is not None:
        cleaned_goals = [g.strip() for g in profile_in.learning_goals if g.strip()]
        current_student.learning_goals = json.dumps(cleaned_goals)
        if cleaned_goals:
            current_student.learning_goal = _map_primary_goal(cleaned_goals)

    db.commit()
    db.refresh(current_student)
    return _student_to_dict(current_student)


@router.get("/onboarding/status", response_model=OnboardingStatusResponse)
def get_onboarding_status(current_student: Student = Depends(get_current_student)):
    return {
        "student_id": current_student.id,
        "onboarding_completed": bool(current_student.onboarding_completed),
        "missing_fields": _missing_onboarding_fields(current_student),
    }


@router.post("/onboarding/complete", response_model=StudentResponse)
def complete_onboarding(
    payload: StudentOnboardingComplete,
    db: Session = Depends(get_db),
    current_student: Student = Depends(get_current_student),
):
    cleaned_subjects = [s.strip() for s in payload.primary_subjects if s.strip()]
    cleaned_goals = [g.strip() for g in payload.learning_goals if g.strip()]
    if not cleaned_subjects:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="At least one primary subject is required.",
        )
    if not cleaned_goals:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="At least one learning goal is required.",
        )

    current_student.name = payload.full_name.strip()
    current_student.profile_picture = payload.profile_picture.strip() if payload.profile_picture else None
    current_student.age_range = payload.age_range.strip() if payload.age_range else None
    current_student.education_level = payload.education_level.strip()
    current_student.institution_name = payload.institution_name.strip() if payload.institution_name else None
    current_student.class_level = payload.class_level.strip()
    current_student.academic_year = payload.academic_year.strip()
    current_student.primary_subjects = json.dumps(cleaned_subjects)
    current_student.learning_style = payload.learning_style.strip().lower()
    current_student.preferred_language = payload.preferred_language.strip().lower()
    current_student.daily_study_availability = payload.daily_study_availability.strip()
    current_student.session_duration = payload.session_duration.strip()
    current_student.learning_goals = json.dumps(cleaned_goals)
    current_student.learning_goal = _map_primary_goal(cleaned_goals)
    current_student.onboarding_completed = True

    db.commit()
    db.refresh(current_student)
    return _student_to_dict(current_student)


@router.get("/student/{student_id}", response_model=StudentResponse)
def get_student_profile(
    student_id: int,
    db: Session = Depends(get_db),
    current_student: Student = Depends(get_current_student),
):
    verify_student_ownership(current_student, student_id)
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student profile not found")
    return _student_to_dict(student)
