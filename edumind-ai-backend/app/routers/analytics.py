from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.schemas_db import LearningAnalytics, Student
from app.schemas.validation import AnalyticsResponse
from app.services.agents import DiagnosticAgent, MotivationAgent
from app.services.auth_utils import get_current_student, verify_student_ownership

router = APIRouter(prefix="/analytics", tags=["Learning Analytics"])


@router.get("/student/{student_id}", response_model=List[AnalyticsResponse])
def get_student_analytics(
    student_id: int,
    db: Session = Depends(get_db),
    current_student: Student = Depends(get_current_student),
):
    """Retrieve persisted learning analytics records for the authenticated student."""
    verify_student_ownership(current_student, student_id)
    return (
        db.query(LearningAnalytics)
        .filter(LearningAnalytics.student_id == student_id)
        .all()
    )


@router.get("/diagnostic/{student_id}")
def run_diagnostic(
    student_id: int,
    subject: str = "Mathematics",
    db: Session = Depends(get_db),
    current_student: Student = Depends(get_current_student),
):
    """Run the Diagnostic Agent on a student's actual persisted history."""
    verify_student_ownership(current_student, student_id)

    records = (
        db.query(LearningAnalytics)
        .filter(
            LearningAnalytics.student_id == student_id,
            LearningAnalytics.subject == subject,
        )
        .all()
    )
    if not records:
        return {
            "student_id": student_id,
            "subject": subject,
            "records_analyzed": 0,
            "assessment": {
                "subject": subject,
                "average_score": 0,
                "weakness_flag": False,
                "confidence_score": 0,
                "recommendations": [
                    f"No quiz records found for {subject} yet. Complete a quiz to generate diagnostics."
                ],
            },
        }

    scores = [r.accuracy_rate for r in records]
    assessment = DiagnosticAgent.analyze_performance(subject, scores)

    return {
        "student_id": student_id,
        "subject": subject,
        "records_analyzed": len(scores),
        "assessment": assessment,
    }


@router.get("/motivation/{student_id}")
def get_motivation(
    student_id: int,
    db: Session = Depends(get_db),
    current_student: Student = Depends(get_current_student),
):
    """Get a personalized motivational nudge for the authenticated student."""
    verify_student_ownership(current_student, student_id)

    last_record = (
        db.query(LearningAnalytics)
        .filter(LearningAnalytics.student_id == student_id)
        .order_by(LearningAnalytics.id.desc())
        .first()
    )

    last_score = last_record.accuracy_rate if last_record else 0

    nudge = MotivationAgent.get_motivational_nudge(
        current_student.streak,
        last_score,
        goal=current_student.learning_goal,
        language=current_student.preferred_language,
    )

    return {
        "student_id": student_id,
        "streak": current_student.streak,
        "level": current_student.level,
        "xp": current_student.xp,
        "nudge_message": nudge,
    }


@router.get("/leaderboard")
def get_leaderboard(limit: int = 10, db: Session = Depends(get_db)):
    """Return actual persisted students ordered by XP (no fabricated leaderboard rows)."""
    students = db.query(Student).order_by(Student.xp.desc(), Student.id.asc()).limit(limit).all()
    return [
        {
            "rank": idx + 1,
            "name": s.name,
            "xp": s.xp,
            "streak": s.streak,
            "level": s.level,
            "class_level": s.class_level,
        }
        for idx, s in enumerate(students)
    ]


@router.get("/heatmap/{student_id}")
def get_weakness_heatmap(
    student_id: int,
    db: Session = Depends(get_db),
    current_student: Student = Depends(get_current_student),
):
    """Generate a subject-chapter weakness heatmap strictly from persisted records."""
    verify_student_ownership(current_student, student_id)

    records = (
        db.query(LearningAnalytics)
        .filter(LearningAnalytics.student_id == student_id)
        .all()
    )

    heatmap = []
    for r in records:
        if r.mastery_percentage < 50:
            status = "critical"
        elif r.mastery_percentage < 65:
            status = "needs_focus"
        elif r.mastery_percentage < 80:
            status = "average"
        elif r.mastery_percentage < 90:
            status = "good"
        else:
            status = "excellent"

        heatmap.append(
            {
                "subject": r.subject,
                "chapter": r.chapter_name,
                "mastery": r.mastery_percentage,
                "status": status,
            }
        )

    return {"student_id": student_id, "heatmap": heatmap}
