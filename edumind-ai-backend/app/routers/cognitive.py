"""
Cognitive Learning Engine API Router.

Exposes authenticated endpoints to record learning evidence and retrieve
database-backed cognitive profiles, mastery, misconceptions, retention, and
next-best-action recommendations.
"""

import json
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.schemas_db import QuestionBank, Student
from app.schemas.validation import (
    AttemptRecordResponse,
    CognitiveProfileResponse,
    ConceptMasteryResponse,
    LearningAttemptCreate,
    MisconceptionReportResponse,
    NextBestActionResponse,
    RetentionReportResponse,
)
from app.services.auth_utils import get_current_student, verify_student_ownership
from app.services.cognitive_engine import CognitiveLearningEngine, StudentNotFoundError
from app.services.intervention_engine import InterventionEngine
from app.services.misconception_engine import MisconceptionDetectiveEngine
from app.services.retention_engine import PredictiveRetentionEngine

router = APIRouter(prefix="/cognitive", tags=["Cognitive Learning Engine"])


@router.post("/attempt", response_model=AttemptRecordResponse, status_code=status.HTTP_201_CREATED)
def record_learning_attempt(
    payload: LearningAttemptCreate,
    db: Session = Depends(get_db),
    current_student: Student = Depends(get_current_student),
):
    """Record a student's learning attempt and recompute concept mastery."""
    verify_student_ownership(current_student, payload.student_id)

    is_correct = payload.is_correct
    question_text = payload.question_text
    expected_answer = payload.expected_answer
    student_answer = payload.student_answer

    # Backend-authoritative correctness check when question_id + selected_option are provided
    if payload.question_id is not None and payload.selected_option is not None:
        q_row = db.query(QuestionBank).filter(QuestionBank.id == payload.question_id).first()
        if q_row:
            is_correct = payload.selected_option == q_row.correct_option
            question_text = question_text or q_row.question_text
            try:
                opts = json.loads(q_row.options)
                if 0 <= q_row.correct_option < len(opts):
                    expected_answer = expected_answer or str(opts[q_row.correct_option])
                if 0 <= payload.selected_option < len(opts):
                    student_answer = student_answer or str(opts[payload.selected_option])
            except (ValueError, TypeError):
                pass

    try:
        result = CognitiveLearningEngine.record_attempt(
            db,
            student_id=current_student.id,
            question_id=payload.question_id,
            subject=payload.subject,
            concept=payload.concept,
            is_correct=is_correct,
            confidence=payload.confidence,
            response_time_seconds=payload.response_time_seconds,
            difficulty=payload.difficulty,
            misconception_tag=payload.misconception_tag,
            question_text=question_text,
            expected_answer=expected_answer,
            student_answer=student_answer,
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
def get_cognitive_profile(
    student_id: int,
    db: Session = Depends(get_db),
    current_student: Student = Depends(get_current_student),
):
    """Return the database-backed cognitive profile for the authenticated student."""
    verify_student_ownership(current_student, student_id)
    try:
        return CognitiveLearningEngine.get_cognitive_profile(db, student_id)
    except StudentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/mastery/{student_id}", response_model=List[ConceptMasteryResponse])
def get_student_concept_mastery(
    student_id: int,
    db: Session = Depends(get_db),
    current_student: Student = Depends(get_current_student),
):
    """Return all concept mastery records for the authenticated student."""
    verify_student_ownership(current_student, student_id)
    try:
        return CognitiveLearningEngine.get_student_mastery(db, student_id)
    except StudentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/misconceptions/{student_id}", response_model=MisconceptionReportResponse)
def get_student_misconceptions(
    student_id: int,
    db: Session = Depends(get_db),
    current_student: Student = Depends(get_current_student),
):
    """Analyze persisted attempts and return an explainable misconception report."""
    verify_student_ownership(current_student, student_id)
    try:
        return MisconceptionDetectiveEngine.analyze_student_misconceptions(db, student_id)
    except StudentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/retention/{student_id}", response_model=RetentionReportResponse)
def get_student_retention(
    student_id: int,
    db: Session = Depends(get_db),
    current_student: Student = Depends(get_current_student),
):
    """Return exponential-decay retention estimates and revision schedule for the authenticated student."""
    verify_student_ownership(current_student, student_id)
    try:
        return PredictiveRetentionEngine.get_student_retention(db, student_id)
    except StudentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/next-action/{student_id}", response_model=NextBestActionResponse)
def get_next_best_action(
    student_id: int,
    db: Session = Depends(get_db),
    current_student: Student = Depends(get_current_student),
):
    """Return deterministic priority-ranked next learning actions for the authenticated student."""
    verify_student_ownership(current_student, student_id)
    try:
        return InterventionEngine.generate_next_actions(db, student_id)
    except StudentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
