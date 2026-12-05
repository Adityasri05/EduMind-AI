"""
Deterministic Cognitive Learning Engine for EduMind AI.

Computes concept mastery, confidence calibration, evidence sufficiency,
strengths/weaknesses, and student cognitive profiles strictly from persisted
LearningAttempt and ConceptMastery database records.
"""

from __future__ import annotations

import datetime
from collections import Counter
from typing import Dict, List, Optional

from sqlalchemy.orm import Session

from app.models.schemas_db import ConceptMastery, LearningAttempt, Student

MIN_EVIDENCE_THRESHOLD = 3
RECENCY_DECAY_ALPHA = 0.8
DIFFICULTY_WEIGHTS: Dict[str, float] = {
    "easy": 0.85,
    "medium": 1.0,
    "hard": 1.25,
}
STRENGTH_THRESHOLD = 75.0
WEAKNESS_THRESHOLD = 60.0
CALIBRATION_TOLERANCE = 0.15


class StudentNotFoundError(LookupError):
    """Raised when a referenced student does not exist in the database."""


class CognitiveLearningEngine:
    """Deterministic cognitive analytics and mastery engine backed by SQLAlchemy."""

    @staticmethod
    def _ensure_student(db: Session, student_id: int) -> Student:
        student = db.query(Student).filter(Student.id == student_id).first()
        if not student:
            raise StudentNotFoundError(f"Student with id={student_id} not found")
        return student

    @staticmethod
    def calculate_weighted_mastery(attempts: List[LearningAttempt]) -> float:
        """
        Compute recency- and difficulty-weighted mastery (0.0 to 100.0).

        Applies an evidence sufficiency damping factor when attempt count is below
        MIN_EVIDENCE_THRESHOLD so a single correct answer never yields 100% mastery.
        """
        if not attempts:
            return 0.0

        n = len(attempts)
        weighted_sum = 0.0
        total_weight = 0.0

        for idx, attempt in enumerate(attempts):
            recency_weight = RECENCY_DECAY_ALPHA ** (n - 1 - idx)
            diff_key = (attempt.difficulty or "medium").strip().lower()
            difficulty_weight = DIFFICULTY_WEIGHTS.get(diff_key, 1.0)
            weight = recency_weight * difficulty_weight

            score = 100.0 if attempt.is_correct else 0.0
            weighted_sum += score * weight
            total_weight += weight

        raw_mastery = (weighted_sum / total_weight) if total_weight > 0 else 0.0
        evidence_factor = min(1.0, n / float(MIN_EVIDENCE_THRESHOLD))
        return round(raw_mastery * evidence_factor, 2)

    @staticmethod
    def calculate_confidence_calibration(attempts: List[LearningAttempt]) -> dict:
        """
        Compute confidence calibration metrics from persisted attempts.

        Returns average_confidence, actual_accuracy, calibration_error (abs diff),
        calibration_bias (confidence - accuracy), and calibration_status.
        """
        if not attempts:
            return {
                "average_confidence": 0.0,
                "actual_accuracy": 0.0,
                "calibration_error": 0.0,
                "calibration_bias": 0.0,
                "calibration_status": "insufficient_evidence",
            }

        n = len(attempts)
        avg_confidence = sum(float(a.confidence) for a in attempts) / n
        actual_accuracy = sum(1.0 if a.is_correct else 0.0 for a in attempts) / n
        bias = avg_confidence - actual_accuracy
        error = abs(bias)

        if n < MIN_EVIDENCE_THRESHOLD:
            status = "insufficient_evidence"
        elif bias > CALIBRATION_TOLERANCE:
            status = "overconfident"
        elif bias < -CALIBRATION_TOLERANCE:
            status = "underconfident"
        else:
            status = "calibrated"

        return {
            "average_confidence": round(avg_confidence, 4),
            "actual_accuracy": round(actual_accuracy, 4),
            "calibration_error": round(error, 4),
            "calibration_bias": round(bias, 4),
            "calibration_status": status,
        }

    @staticmethod
    def calculate_evidence_sufficiency(
        attempt_count: int,
        minimum_required: int = MIN_EVIDENCE_THRESHOLD,
    ) -> dict:
        """Determine whether enough learning attempts exist for reliable inference."""
        if attempt_count <= 0:
            status = "none"
        elif attempt_count < minimum_required:
            status = "insufficient"
        else:
            status = "sufficient"

        return {
            "sufficient": attempt_count >= minimum_required,
            "attempt_count": attempt_count,
            "minimum_required": minimum_required,
            "status": status,
        }

    @classmethod
    def record_attempt(
        cls,
        db: Session,
        *,
        student_id: int,
        subject: str,
        concept: str,
        is_correct: bool,
        confidence: float,
        response_time_seconds: float = 0.0,
        difficulty: str = "medium",
        question_id: Optional[int] = None,
        misconception_tag: Optional[str] = None,
        question_text: Optional[str] = None,
        expected_answer: Optional[str] = None,
        student_answer: Optional[str] = None,
    ) -> dict:
        """Persist a LearningAttempt and recompute ConceptMastery for (student_id, concept)."""
        cls._ensure_student(db, student_id)

        normalized_subject = subject.strip()
        normalized_concept = concept.strip()
        normalized_difficulty = difficulty.strip().lower()
        now = datetime.datetime.utcnow()

        attempt = LearningAttempt(
            student_id=student_id,
            question_id=question_id,
            subject=normalized_subject,
            concept=normalized_concept,
            is_correct=bool(is_correct),
            confidence=float(confidence),
            response_time_seconds=float(response_time_seconds),
            difficulty=normalized_difficulty,
            misconception_tag=misconception_tag.strip() if misconception_tag else None,
            question_text=question_text.strip() if question_text else None,
            expected_answer=expected_answer.strip() if expected_answer else None,
            student_answer=student_answer.strip() if student_answer else None,
            created_at=now,
        )
        db.add(attempt)
        db.flush()

        concept_attempts = (
            db.query(LearningAttempt)
            .filter(
                LearningAttempt.student_id == student_id,
                LearningAttempt.concept == normalized_concept,
            )
            .order_by(LearningAttempt.created_at.asc(), LearningAttempt.id.asc())
            .all()
        )

        mastery_score = cls.calculate_weighted_mastery(concept_attempts)
        attempt_count = len(concept_attempts)
        correct_count = sum(1 for a in concept_attempts if a.is_correct)
        confidence_score = round(
            sum(float(a.confidence) for a in concept_attempts) / attempt_count,
            4,
        )
        last_attempt_at = concept_attempts[-1].created_at

        mastery_row = (
            db.query(ConceptMastery)
            .filter(
                ConceptMastery.student_id == student_id,
                ConceptMastery.concept == normalized_concept,
            )
            .first()
        )
        if mastery_row is None:
            mastery_row = ConceptMastery(
                student_id=student_id,
                concept=normalized_concept,
                mastery_score=mastery_score,
                attempt_count=attempt_count,
                correct_count=correct_count,
                confidence_score=confidence_score,
                last_attempt_at=last_attempt_at,
                updated_at=now,
            )
            db.add(mastery_row)
        else:
            mastery_row.mastery_score = mastery_score
            mastery_row.attempt_count = attempt_count
            mastery_row.correct_count = correct_count
            mastery_row.confidence_score = confidence_score
            mastery_row.last_attempt_at = last_attempt_at
            mastery_row.updated_at = now

        db.commit()
        db.refresh(attempt)
        db.refresh(mastery_row)

        from app.services.retention_engine import PredictiveRetentionEngine

        PredictiveRetentionEngine.record_review(
            db,
            student_id=student_id,
            subject=normalized_subject,
            concept=normalized_concept,
            is_correct=bool(is_correct),
            confidence=float(confidence),
            difficulty=normalized_difficulty,
            reviewed_at=now,
        )

        return {
            "attempt": attempt,
            "concept_mastery": mastery_row,
            "evidence_sufficiency": cls.calculate_evidence_sufficiency(attempt_count),
        }

    @classmethod
    def get_student_mastery(cls, db: Session, student_id: int) -> List[ConceptMastery]:
        """Return all persisted ConceptMastery records for a specific student."""
        cls._ensure_student(db, student_id)
        return (
            db.query(ConceptMastery)
            .filter(ConceptMastery.student_id == student_id)
            .order_by(ConceptMastery.mastery_score.asc(), ConceptMastery.concept.asc())
            .all()
        )

    @staticmethod
    def classify_strengths_and_weaknesses(masteries: List[ConceptMastery]) -> dict:
        """
        Partition concepts into strengths, developing, weaknesses, and insufficient_evidence.
        Concepts below MIN_EVIDENCE_THRESHOLD are never classified as mastered strengths.
        """
        strengths: List[str] = []
        developing: List[str] = []
        weaknesses: List[str] = []
        insufficient_evidence: List[str] = []

        for row in masteries:
            if row.attempt_count < MIN_EVIDENCE_THRESHOLD:
                insufficient_evidence.append(row.concept)
            elif row.mastery_score >= STRENGTH_THRESHOLD:
                strengths.append(row.concept)
            elif row.mastery_score < WEAKNESS_THRESHOLD:
                weaknesses.append(row.concept)
            else:
                developing.append(row.concept)

        return {
            "strengths": strengths,
            "developing": developing,
            "weaknesses": weaknesses,
            "insufficient_evidence_concepts": insufficient_evidence,
        }

    @classmethod
    def get_cognitive_profile(cls, db: Session, student_id: int) -> dict:
        """Generate a complete database-backed cognitive profile for a student."""
        cls._ensure_student(db, student_id)

        attempts = (
            db.query(LearningAttempt)
            .filter(LearningAttempt.student_id == student_id)
            .order_by(LearningAttempt.created_at.asc(), LearningAttempt.id.asc())
            .all()
        )
        masteries = cls.get_student_mastery(db, student_id)

        calibration = cls.calculate_confidence_calibration(attempts)
        sufficiency = cls.calculate_evidence_sufficiency(len(attempts))
        classification = cls.classify_strengths_and_weaknesses(masteries)

        overall_mastery = (
            round(sum(m.mastery_score for m in masteries) / len(masteries), 2)
            if masteries
            else 0.0
        )

        misconception_counts = Counter(
            a.misconception_tag
            for a in attempts
            if not a.is_correct and a.misconception_tag
        )
        top_misconceptions = [
            {"tag": tag, "count": count}
            for tag, count in misconception_counts.most_common(5)
        ]

        return {
            "student_id": student_id,
            "total_attempts": len(attempts),
            "overall_mastery": overall_mastery,
            "overall_accuracy": calibration["actual_accuracy"],
            "average_confidence": calibration["average_confidence"],
            "calibration_error": calibration["calibration_error"],
            "calibration_bias": calibration["calibration_bias"],
            "calibration_status": calibration["calibration_status"],
            "evidence_sufficiency": sufficiency,
            "strengths": classification["strengths"],
            "developing": classification["developing"],
            "weaknesses": classification["weaknesses"],
            "insufficient_evidence_concepts": classification["insufficient_evidence_concepts"],
            "top_misconceptions": top_misconceptions,
            "concepts": masteries,
        }
