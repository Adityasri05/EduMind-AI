from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.schemas_db import (
    Student,
    LearningAnalytics,
    SpacedRepetitionCard,
    StudyCircle,
    QuestionBank,
    LearningAttempt,
    ConceptMastery,
)
from app.schemas.validation import QuizQuestionResponse, SpacedRepetitionCardResponse, StudyCircleResponse
from app.services.agents import QuizGeneratorAgent, DiagnosticAgent
from app.services.auth_utils import get_current_student, verify_student_ownership
from app.services.misconception_engine import PREREQUISITE_MAP
from typing import List, Optional
import datetime
import json

router = APIRouter(prefix="/quiz", tags=["Adaptive Quizzes & Active Recall"])

DIFFICULTY_LEVELS = ["easy", "medium", "hard"]
CONCEPT_PROGRESSION = {
    "taylor series": "Maclaurin Expansion",
    "maclaurin expansion": "Integrals",
    "wave optics": "Quantum Diffraction",
    "binary trees": "Balanced AVL Trees",
    "algorithms": "Dynamic Programming",
    "thermodynamics": "Statistical Mechanics",
}


def _select_adaptive_target(db: Session, student_id: Optional[int], chapter: str, difficulty: str) -> tuple[str, str]:
    """
    Apply deterministic adaptive rules using persisted LearningAttempt & ConceptMastery:
    - Repeated incorrect answers -> reduce difficulty and teach prerequisites
    - Correct with low confidence -> reinforce same concept & difficulty
    - Correct with high confidence -> gradually increase difficulty
    - Repeated successful performance -> introduce more challenging concept
    """
    norm_diff = difficulty if difficulty in DIFFICULTY_LEVELS else "medium"
    if not student_id:
        return chapter, norm_diff

    recent_attempts = (
        db.query(LearningAttempt)
        .filter(LearningAttempt.student_id == student_id)
        .order_by(LearningAttempt.created_at.desc(), LearningAttempt.id.desc())
        .limit(5)
        .all()
    )
    if not recent_attempts:
        return chapter, norm_diff

    latest = recent_attempts[0]
    concept_attempts = [a for a in recent_attempts if a.concept.lower() == latest.concept.lower()]
    recent_incorrect_count = sum(1 for a in concept_attempts if not a.is_correct)

    mastery_row = (
        db.query(ConceptMastery)
        .filter(
            ConceptMastery.student_id == student_id,
            ConceptMastery.concept == latest.concept,
        )
        .first()
    )

    # Rule 4: Repeated successful performance -> introduce more challenging concept
    if mastery_row and mastery_row.attempt_count >= 3 and mastery_row.mastery_score >= 75.0:
        next_concept = CONCEPT_PROGRESSION.get(latest.concept.strip().lower())
        if next_concept:
            return next_concept, "medium"
        return chapter, "hard"

    # Rule 1: Repeated incorrect answers -> reduce difficulty & teach prerequisites
    if recent_incorrect_count >= 2:
        idx = DIFFICULTY_LEVELS.index(latest.difficulty if latest.difficulty in DIFFICULTY_LEVELS else norm_diff)
        easier_diff = DIFFICULTY_LEVELS[max(0, idx - 1)]
        prereq = PREREQUISITE_MAP.get(latest.concept.strip().lower(), chapter)
        return prereq, easier_diff

    # Rule 2: Correct but low confidence -> reinforce with similar question
    if latest.is_correct and latest.confidence < 0.45:
        same_diff = latest.difficulty if latest.difficulty in DIFFICULTY_LEVELS else norm_diff
        return latest.concept, same_diff

    # Rule 3: Correct with high confidence -> gradually increase difficulty
    if latest.is_correct and latest.confidence >= 0.75:
        idx = DIFFICULTY_LEVELS.index(latest.difficulty if latest.difficulty in DIFFICULTY_LEVELS else norm_diff)
        harder_diff = DIFFICULTY_LEVELS[min(2, idx + 1)]
        return latest.concept, harder_diff

    return chapter, norm_diff


@router.get("/generate", response_model=QuizQuestionResponse)
def get_adaptive_question(
    chapter: str = "Taylor Series",
    difficulty: str = "medium",
    student_id: Optional[int] = None,
    db: Session = Depends(get_db),
):
    target_chapter, target_difficulty = _select_adaptive_target(
        db, student_id, chapter, difficulty
    )

    # Prefer persisted QuestionBank records not yet answered by this student
    answered_ids = set()
    if student_id:
        answered_ids = {
            row[0]
            for row in db.query(LearningAttempt.question_id)
            .filter(
                LearningAttempt.student_id == student_id,
                LearningAttempt.question_id.isnot(None),
            )
            .all()
        }

    candidates = (
        db.query(QuestionBank)
        .filter(
            QuestionBank.chapter == target_chapter,
            QuestionBank.difficulty_level == target_difficulty,
        )
        .order_by(QuestionBank.id.asc())
        .all()
    )
    selected = next((q for q in candidates if q.id not in answered_ids), None)

    if selected is None:
        q_data = QuizGeneratorAgent.generate_question(target_chapter, target_difficulty)
        selected = QuestionBank(
            subject=q_data["subject"],
            chapter=target_chapter,
            question_text=q_data["question_text"],
            options=json.dumps(q_data["options"]),
            correct_option=int(q_data["correct_option"]),
            explanation_text=q_data["explanation_text"],
            pyq_years="2023, 2024",
            importance_tag=q_data.get("importance_tag", "medium"),
            difficulty_level=target_difficulty,
        )
        db.add(selected)
        db.commit()
        db.refresh(selected)

    try:
        parsed_options = json.loads(selected.options)
    except (ValueError, TypeError):
        parsed_options = [opt.strip() for opt in str(selected.options).split(",")]

    return QuizQuestionResponse(
        id=selected.id,
        subject=selected.subject,
        chapter=selected.chapter,
        question_text=selected.question_text,
        options=parsed_options,
        correct_option=selected.correct_option,
        explanation_text=selected.explanation_text,
        pyq_years=selected.pyq_years,
        importance_tag=selected.importance_tag,
        difficulty_level=selected.difficulty_level,
    )

@router.post("/submit")
def submit_quiz_score(
    student_id: int,
    subject: str,
    chapter: str,
    score: int, # 0 to 100
    db: Session = Depends(get_db),
    current_student: Student = Depends(get_current_student),
):
    verify_student_ownership(current_student, student_id)
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    # Save to learning analytics
    analysis_record = db.query(LearningAnalytics).filter(
        LearningAnalytics.student_id == student_id,
        LearningAnalytics.chapter_name == chapter
    ).first()

    # Diagnostic Agent run to assess strengths/weaknesses
    assessment = DiagnosticAgent.analyze_performance(subject, [score])

    if not analysis_record:
        analysis_record = LearningAnalytics(
            student_id=student_id,
            subject=subject,
            chapter_name=chapter,
            mastery_percentage=score,
            confidence_score=assessment["confidence_score"],
            weak_topic_detected=assessment["weakness_flag"],
            accuracy_rate=score,
            revision_priority="high" if assessment["weakness_flag"] else "low"
        )
        db.add(analysis_record)
    else:
        analysis_record.accuracy_rate = int((analysis_record.accuracy_rate + score) / 2)
        analysis_record.mastery_percentage = score
        analysis_record.confidence_score = assessment["confidence_score"]
        analysis_record.weak_topic_detected = assessment["weakness_flag"]
        analysis_record.revision_priority = "high" if assessment["weakness_flag"] else "low"

    # Reward XP
    student.xp += 25 if score >= 80 else 5
    if score >= 80:
        student.streak += 1

    # Update dynamic readiness and retention scores
    student.readiness_score = int(min(100, max(20, student.readiness_score + (5 if score >= 80 else -8))))
    student.retention_score = int(min(100, max(25, student.retention_score + (3 if score >= 80 else -5))))

    # Find the corresponding spaced card and update memory strength
    card = db.query(SpacedRepetitionCard).filter(
        SpacedRepetitionCard.student_id == student_id,
        SpacedRepetitionCard.concept.like(f"%{chapter}%")
    ).first()
    if card:
        card.memory_strength = int(min(100, max(10, card.memory_strength + (20 if score >= 80 else -15))))
        card.next_review_due = "1 day" if score >= 80 else "Now"

    db.commit()
    
    return {
        "status": "success",
        "student_xp": student.xp,
        "streak_count": student.streak,
        "diagnostic_assessment": assessment
    }

# --- SPACED REPETITION CARD API ENDPOINTS ---

@router.get("/spaced-cards/{student_id}", response_model=List[SpacedRepetitionCardResponse])
def get_spaced_cards(
    student_id: int,
    db: Session = Depends(get_db),
    current_student: Student = Depends(get_current_student),
):
    """Fetch student's spaced repetition cards queue."""
    verify_student_ownership(current_student, student_id)
    cards = db.query(SpacedRepetitionCard).filter(SpacedRepetitionCard.student_id == student_id).all()
    return cards

@router.post("/spaced-cards/review")
def review_spaced_card(
    card_id: int,
    know_it: bool,
    db: Session = Depends(get_db),
    current_student: Student = Depends(get_current_student),
):
    """Update spaced repetition card memory strength on active recall reviews."""
    card = db.query(SpacedRepetitionCard).filter(SpacedRepetitionCard.id == card_id).first()
    if not card:
        raise HTTPException(status_code=404, detail="Spaced repetition card not found")
    verify_student_ownership(current_student, card.student_id)

    student = db.query(Student).filter(Student.id == card.student_id).first()

    old_strength = card.memory_strength
    new_strength = min(100, old_strength + 25) if know_it else max(10, old_strength - 15)
    
    card.memory_strength = new_strength
    card.next_review_due = "1 day" if know_it else "Now"
    card.last_reviewed = datetime.datetime.utcnow().strftime("%I:%M %p")

    # Reward XP
    if student:
        student.xp += 15
        student.retention_score = int(min(100, max(20, student.retention_score + (4 if know_it else -6))))

    from app.services.retention_engine import PredictiveRetentionEngine

    review = PredictiveRetentionEngine.record_review(
        db,
        student_id=card.student_id,
        subject=card.subject,
        concept=card.concept,
        is_correct=know_it,
        confidence=0.8 if know_it else 0.3,
        difficulty="medium",
        commit=False,
    )

    db.commit()
    return {
        "status": "success",
        "new_strength": card.memory_strength,
        "next_review_due": card.next_review_due,
        "retention_estimate": review.initial_retention,
        "memory_stability": review.memory_stability_days,
    }

# --- STUDY CIRCLES API ENDPOINTS ---

@router.get("/study-circles", response_model=List[StudyCircleResponse])
def get_study_circles(db: Session = Depends(get_db)):
    """Fetch all study circles."""
    circles = db.query(StudyCircle).all()
    return circles

@router.post("/study-circles/toggle")
def toggle_study_circle(circle_id: int, db: Session = Depends(get_db)):
    """Join or leave a community study circle."""
    circle = db.query(StudyCircle).filter(StudyCircle.id == circle_id).first()
    if not circle:
        raise HTTPException(status_code=404, detail="Study circle not found")

    circle.joined_by_student = not circle.joined_by_student
    circle.members_count += 1 if circle.joined_by_student else -1
    
    db.commit()
    return {
        "status": "success",
        "joined": circle.joined_by_student,
        "members_count": circle.members_count
    }
