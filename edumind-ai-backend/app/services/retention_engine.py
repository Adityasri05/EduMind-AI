"""
Predictive Retention Engine for EduMind AI.

Estimates concept retention from actual recall history using an explainable
exponential decay model: R(t) = R0 * exp(-t / S).

Retention values are deterministic estimates based on recorded recall history,
not scientifically validated predictions.
"""

from __future__ import annotations

import datetime
import math
from collections import defaultdict
from typing import Dict, List, Optional

from sqlalchemy.orm import Session

from app.models.schemas_db import RetentionReview, SpacedRepetitionCard, Student
from app.services.cognitive_engine import StudentNotFoundError

RETENTION_ESTIMATE_DISCLAIMER = (
    "Retention values are deterministic exponential-decay estimates based on "
    "recorded recall history, not a scientifically validated prediction."
)

DIFFICULTY_STABILITY_FACTORS: Dict[str, float] = {
    "easy": 0.9,
    "medium": 1.0,
    "hard": 1.2,
}

FAILED_INTERVAL_MINUTES: Dict[str, int] = {
    "hard": 10,
    "medium": 15,
    "easy": 25,
}

MAX_INTERVAL_MINUTES = 60 * 24 * 60  # 60 days
LOW_CONFIDENCE_CUTOFF = 0.45
HIGH_CONFIDENCE_CUTOFF = 0.75


def format_interval_label(minutes: int) -> str:
    """Format an interval in minutes into a human-readable schedule label."""
    if minutes < 60:
        return f"{minutes} minutes"
    hours = minutes / 60.0
    if hours < 24:
        rounded_h = round(hours, 1)
        return f"{int(rounded_h) if rounded_h.is_integer() else rounded_h} hours"
    days = minutes / 1440.0
    rounded_d = round(days, 1)
    if rounded_d == 1.0:
        return "1 day"
    return f"{int(rounded_d) if rounded_d.is_integer() else rounded_d} days"


class PredictiveRetentionEngine:
    """Deterministic exponential-decay retention estimator and scheduler."""

    @staticmethod
    def _ensure_student(db: Session, student_id: int) -> Student:
        student = db.query(Student).filter(Student.id == student_id).first()
        if not student:
            raise StudentNotFoundError(f"Student with id={student_id} not found")
        return student

    @staticmethod
    def calculate_retention(
        initial_retention: float,
        elapsed_days: float,
        stability_days: float,
    ) -> float:
        """Compute R(t) = R0 * exp(-t / S) clamped to [0.0, 100.0]."""
        if stability_days <= 0:
            return 0.0
        t = max(0.0, float(elapsed_days))
        r0 = max(0.0, min(100.0, float(initial_retention)))
        estimate = r0 * math.exp(-t / float(stability_days))
        return round(max(0.0, min(100.0, estimate)), 2)

    @staticmethod
    def estimate_memory_stability(
        *,
        is_correct: bool,
        confidence: float,
        difficulty: str,
        previous_reviews: List[RetentionReview],
        reviewed_at: datetime.datetime,
    ) -> float:
        """
        Estimate memory stability S (in days) from previous recalls, failed recalls,
        time since last review, and question difficulty.
        """
        diff_key = (difficulty or "medium").strip().lower()
        diff_factor = DIFFICULTY_STABILITY_FACTORS.get(diff_key, 1.0)

        if not is_correct:
            if previous_reviews:
                prev_s = previous_reviews[-1].memory_stability_days
                return round(max(0.25, prev_s * 0.45), 2)
            return 0.35

        # Count trailing consecutive successful recalls and total prior failures
        consecutive_successes = 0
        for rev in reversed(previous_reviews):
            if rev.is_correct:
                consecutive_successes += 1
            else:
                break
        prior_failures = sum(1 for rev in previous_reviews if not rev.is_correct)

        if confidence < LOW_CONFIDENCE_CUTOFF:
            base_days = 1.4
        elif confidence < HIGH_CONFIDENCE_CUTOFF:
            base_days = 2.8
        else:
            base_days = 5.5

        success_multiplier = 1.0 + 0.45 * consecutive_successes
        failure_penalty = max(0.6, 1.0 - 0.1 * prior_failures)

        spacing_bonus = 1.0
        if previous_reviews:
            elapsed_days = max(
                0.0,
                (reviewed_at - previous_reviews[-1].reviewed_at).total_seconds() / 86400.0,
            )
            spacing_bonus = 1.0 + min(0.5, elapsed_days * 0.1)

        stability = base_days * diff_factor * success_multiplier * spacing_bonus * failure_penalty
        return round(max(0.5, min(90.0, stability)), 2)

    @staticmethod
    def recommend_interval_minutes(
        *,
        is_correct: bool,
        confidence: float,
        difficulty: str,
        previous_reviews: List[RetentionReview],
    ) -> int:
        """
        Determine next revision interval in minutes:
        - Failed recall: 10-30 minutes
        - Correct + low confidence: 1 day
        - Correct + medium confidence: 2 days
        - Correct + high confidence: 4 days
        - Repeated successful recalls: progressively longer intervals
        """
        diff_key = (difficulty or "medium").strip().lower()
        if not is_correct:
            return FAILED_INTERVAL_MINUTES.get(diff_key, 15)

        if confidence < LOW_CONFIDENCE_CUTOFF:
            base_minutes = 1 * 1440
        elif confidence < HIGH_CONFIDENCE_CUTOFF:
            base_minutes = 2 * 1440
        else:
            base_minutes = 4 * 1440

        consecutive_successes = 1
        for rev in reversed(previous_reviews):
            if rev.is_correct:
                consecutive_successes += 1
            else:
                break

        if consecutive_successes >= 2:
            scaled = int(round(base_minutes * (1.6 ** (consecutive_successes - 1))))
            return min(MAX_INTERVAL_MINUTES, scaled)
        return base_minutes

    @classmethod
    def record_review(
        cls,
        db: Session,
        *,
        student_id: int,
        subject: str,
        concept: str,
        is_correct: bool,
        confidence: float = 0.5,
        difficulty: str = "medium",
        reviewed_at: Optional[datetime.datetime] = None,
        commit: bool = True,
    ) -> RetentionReview:
        """Persist a recall review, compute stability & next review, and sync SpacedRepetitionCard."""
        cls._ensure_student(db, student_id)
        now = reviewed_at or datetime.datetime.utcnow()
        norm_subject = subject.strip()
        norm_concept = concept.strip()
        norm_diff = (difficulty or "medium").strip().lower()

        previous_reviews = (
            db.query(RetentionReview)
            .filter(
                RetentionReview.student_id == student_id,
                RetentionReview.concept == norm_concept,
            )
            .order_by(RetentionReview.reviewed_at.asc(), RetentionReview.id.asc())
            .all()
        )

        stability_days = cls.estimate_memory_stability(
            is_correct=is_correct,
            confidence=confidence,
            difficulty=norm_diff,
            previous_reviews=previous_reviews,
            reviewed_at=now,
        )
        interval_minutes = cls.recommend_interval_minutes(
            is_correct=is_correct,
            confidence=confidence,
            difficulty=norm_diff,
            previous_reviews=previous_reviews,
        )
        next_review_at = now + datetime.timedelta(minutes=interval_minutes)

        if is_correct:
            initial_retention = round(85.0 + 15.0 * max(0.0, min(1.0, float(confidence))), 2)
        else:
            initial_retention = 35.0

        review = RetentionReview(
            student_id=student_id,
            subject=norm_subject,
            concept=norm_concept,
            is_correct=bool(is_correct),
            confidence=float(confidence),
            difficulty=norm_diff,
            initial_retention=initial_retention,
            memory_stability_days=stability_days,
            recommended_interval_minutes=interval_minutes,
            next_review_at=next_review_at,
            reviewed_at=now,
        )
        db.add(review)

        # Keep existing SpacedRepetitionCard in sync if present
        card = (
            db.query(SpacedRepetitionCard)
            .filter(
                SpacedRepetitionCard.student_id == student_id,
                SpacedRepetitionCard.concept == norm_concept,
            )
            .first()
        )
        if card:
            card.memory_strength = int(round(initial_retention))
            card.next_review_due = format_interval_label(interval_minutes)
            card.last_reviewed = now.strftime("%I:%M %p")

        if commit:
            db.commit()
            db.refresh(review)
        else:
            db.flush()

        return review

    @classmethod
    def get_student_retention(
        cls,
        db: Session,
        student_id: int,
        as_of: Optional[datetime.datetime] = None,
    ) -> dict:
        """
        Compute current retention estimates for all concepts with recorded recall history.
        Missing historical data returns insufficient_history without inventing predictions.
        """
        cls._ensure_student(db, student_id)
        now = as_of or datetime.datetime.utcnow()

        reviews = (
            db.query(RetentionReview)
            .filter(RetentionReview.student_id == student_id)
            .order_by(RetentionReview.reviewed_at.asc(), RetentionReview.id.asc())
            .all()
        )

        if not reviews:
            return {
                "student_id": student_id,
                "estimate_disclaimer": RETENTION_ESTIMATE_DISCLAIMER,
                "overall_status": "insufficient_history",
                "high_priority_concepts": [],
                "concepts": [],
            }

        by_concept: Dict[str, List[RetentionReview]] = defaultdict(list)
        for rev in reviews:
            by_concept[rev.concept].append(rev)

        concept_items: List[dict] = []
        high_priority_concepts: List[str] = []

        for concept, concept_reviews in by_concept.items():
            latest = concept_reviews[-1]
            elapsed_days = max(
                0.0,
                (now - latest.reviewed_at).total_seconds() / 86400.0,
            )
            retention_est = cls.calculate_retention(
                initial_retention=latest.initial_retention,
                elapsed_days=elapsed_days,
                stability_days=latest.memory_stability_days,
            )

            is_due = now >= latest.next_review_at
            if (not latest.is_correct) or retention_est < 50.0 or is_due:
                priority = "high"
                high_priority_concepts.append(concept)
            elif retention_est < 75.0:
                priority = "medium"
            else:
                priority = "low"

            concept_items.append(
                {
                    "concept": concept,
                    "subject": latest.subject,
                    "retention_estimate": retention_est,
                    "memory_stability": latest.memory_stability_days,
                    "last_reviewed": latest.reviewed_at,
                    "next_review": latest.next_review_at,
                    "recommended_interval_label": format_interval_label(
                        latest.recommended_interval_minutes
                    ),
                    "review_priority": priority,
                    "evidence_count": len(concept_reviews),
                }
            )

        priority_rank = {"high": 0, "medium": 1, "low": 2, "insufficient_history": 3}
        concept_items.sort(
            key=lambda item: (
                priority_rank.get(item["review_priority"], 3),
                item["retention_estimate"] if item["retention_estimate"] is not None else 999.0,
                item["concept"],
            )
        )

        return {
            "student_id": student_id,
            "estimate_disclaimer": RETENTION_ESTIMATE_DISCLAIMER,
            "overall_status": "active",
            "high_priority_concepts": sorted(high_priority_concepts),
            "concepts": concept_items,
        }
