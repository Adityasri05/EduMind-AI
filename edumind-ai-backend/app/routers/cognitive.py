"""
Cognitive Learning Engine API Router.

Exposes endpoints to record learning evidence and retrieve database-backed
cognitive profiles and concept mastery metrics.
"""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.validation import (
    AttemptRecordResponse,
    CognitiveProfileResponse,
    ConceptMasteryResponse,
    LearningAttemptCreate,
    MisconceptionReportResponse,
    NextBestActionResponse,
    RetentionReportResponse,
)
from app.services.cognitive_engine import CognitiveLearningEngine, StudentNotFoundError
from app.services.intervention_engine import InterventionEngine
from app.services.misconception_engine import MisconceptionDetectiveEngine
from app.services.retention_engine import PredictiveRetentionEngine

router = APIRouter(prefix="/cognitive", tags=["Cognitive Learning Engine"])


@router.post("/attempt", response_model=AttemptRecordResponse, status_code=status.HTTP_201_CREATED)
def record_learning_attempt(payload: LearningAttemptCreate, db: Session = Depends(get_db)):
    """Record a student's learning attempt and recompute concept mastery."""
    try:
        result = CognitiveLearningEngine.record_attempt(
            db,
            student_id=payload.student_id,
            question_id=payload.question_id,
            subject=payload.subject,
            concept=payload.concept,
            is_correct=payload.is_correct,
            confidence=payload.confidence,
            response_time_seconds=payload.response_time_seconds,
            difficulty=payload.difficulty,
            misconception_tag=payload.misconception_tag,
            question_text=payload.question_text,
            expected_answer=payload.expected_answer,
            student_answer=payload.student_answer,
        )
        return {
            "status": "recorded",
            "attempt": result["attempt"],
            "concept_mastery": result["concept_mastery"],
            "evidence_sufficiency": result["evidence_sufficiency"],
        }
    except StudentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/profile/{student_id}", response_model=CognitiveProfileResponse)
def get_cognitive_profile(student_id: int, db: Session = Depends(get_db)):
    """Return the database-backed cognitive profile for a student."""
    try:
        return CognitiveLearningEngine.get_cognitive_profile(db, student_id)
    except StudentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/mastery/{student_id}", response_model=List[ConceptMasteryResponse])
def get_student_concept_mastery(student_id: int, db: Session = Depends(get_db)):
    """Return all concept mastery records for a student."""
    try:
        return CognitiveLearningEngine.get_student_mastery(db, student_id)
    except StudentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/misconceptions/{student_id}", response_model=MisconceptionReportResponse)
def get_student_misconceptions(student_id: int, db: Session = Depends(get_db)):
    """Analyze persisted attempts and return an explainable misconception report."""
    try:
        return MisconceptionDetectiveEngine.analyze_student_misconceptions(db, student_id)
    except StudentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/retention/{student_id}", response_model=RetentionReportResponse)
def get_student_retention(student_id: int, db: Session = Depends(get_db)):
    """Return exponential-decay retention estimates and revision schedule for a student."""
    try:
        return PredictiveRetentionEngine.get_student_retention(db, student_id)
    except StudentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/next-action/{student_id}", response_model=NextBestActionResponse)
def get_next_best_action(student_id: int, db: Session = Depends(get_db)):
    """Return deterministic priority-ranked next learning actions for a student."""
    try:
        return InterventionEngine.generate_next_actions(db, student_id)
    except StudentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
