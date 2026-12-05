"""
Next Best Action (Intervention) Engine for EduMind AI.

Deterministically prioritizes learning interventions using actual database-backed
evidence from:
- CognitiveLearningEngine (mastery, confidence calibration, evidence sufficiency)
- MisconceptionDetectiveEngine (repeated errors, confidence patterns, prerequisite gaps)
- PredictiveRetentionEngine (forgetting risk, overdue revisions)
"""

from __future__ import annotations

from typing import Dict, List, Optional

from pydantic import BaseModel, Field, ValidationError
from sqlalchemy.orm import Session

from app.models.schemas_db import LearningAttempt
from app.services import agents as agent_service
from app.services.cognitive_engine import (
    MIN_EVIDENCE_THRESHOLD,
    STRENGTH_THRESHOLD,
    WEAKNESS_THRESHOLD,
    CognitiveLearningEngine,
)
from app.services.misconception_engine import (
    PREREQUISITE_MAP,
    MisconceptionDetectiveEngine,
)
from app.services.retention_engine import PredictiveRetentionEngine


class GeminiInterventionFraming(BaseModel):
    """Strict schema for optional Gemini educational framing."""

    summary: str = Field(..., min_length=5, max_length=600)


class InterventionEngine:
    """Deterministic priority-based Next Best Action decision engine."""

    @staticmethod
    def _has_known_prerequisite(concept: str) -> Optional[str]:
        key = concept.strip().lower()
        for known, prereq in PREREQUISITE_MAP.items():
            if known in key or key in known:
                return prereq
        return None

    @classmethod
    def generate_next_actions(cls, db: Session, student_id: int) -> dict:
        """
        Compute ranked next-best-action recommendations for student_id strictly
        from persisted cognitive, misconception, and retention evidence.
        """
        profile = CognitiveLearningEngine.get_cognitive_profile(db, student_id)
        misconception_report = MisconceptionDetectiveEngine.analyze_student_misconceptions(
            db, student_id
        )
        retention_report = PredictiveRetentionEngine.get_student_retention(db, student_id)

        mastery_by_concept = {m.concept: m for m in profile["concepts"]}
        retention_by_concept = {r["concept"]: r for r in retention_report["concepts"]}
        misconceptions_by_concept = {
            m["concept"]: m for m in misconception_report["misconceptions"]
        }

        recommendations: List[dict] = []
        seen_keys = set()

        def add_rec(rec: dict) -> None:
            dedup_key = (rec["action_type"], rec["concept"])
            if dedup_key not in seen_keys:
                seen_keys.add(dedup_key)
                recommendations.append(rec)

        # Rule 2 & Rule 7: Repeated misconception + missing prerequisite
        for concept, m in misconceptions_by_concept.items():
            if m["evidence_sufficient"]:
                add_rec(
                    {
                        "action_type": "misconception_correction",
                        "concept": concept,
                        "priority": 1,
                        "reason": (
                            f"Detected {m['evidence_count']} incorrect attempts on '{concept}' "
                            f"(suspected: {m['suspected_misconception']})."
                        ),
                        "recommended_activity": m["recommended_corrective_action"],
                        "expected_learning_outcome": (
                            f"Resolve '{m['suspected_misconception']}' and demonstrate accurate "
                            f"reasoning on '{concept}'."
                        ),
                        "verification_required": True,
                    }
                )
                if m["prerequisite_gap"]:
                    add_rec(
                        {
                            "action_type": "prerequisite_learning",
                            "concept": m["prerequisite_gap"],
                            "priority": 1,
                            "reason": (
                                f"Recurring errors on '{concept}' point to a prerequisite gap "
                                f"in '{m['prerequisite_gap']}'."
                            ),
                            "recommended_activity": (
                                f"Complete a guided refresher on '{m['prerequisite_gap']}' "
                                f"before attempting more '{concept}' problems."
                            ),
                            "expected_learning_outcome": (
                                f"Build foundational fluency in '{m['prerequisite_gap']}' to "
                                f"unlock '{concept}'."
                            ),
                            "verification_required": True,
                        }
                    )

            # Rule 3: High confidence + incorrect answers
            if "high_confidence_incorrect" in m["confidence_patterns"]:
                add_rec(
                    {
                        "action_type": "conceptual_clarification",
                        "concept": concept,
                        "priority": 2,
                        "reason": (
                            f"High-confidence incorrect responses detected on '{concept}'; "
                            f"mental model needs targeted clarification."
                        ),
                        "recommended_activity": (
                            f"Work through a contrast-and-verify session with the AI Tutor on "
                            f"'{concept}' comparing your assumption against the correct rule."
                        ),
                        "expected_learning_outcome": (
                            f"Eliminate overconfident errors and calibrate confidence on '{concept}'."
                        ),
                        "verification_required": True,
                    }
                )

        # Rule 5: High forgetting risk
        for concept, r in retention_by_concept.items():
            if r["review_priority"] == "high":
                add_rec(
                    {
                        "action_type": "immediate_revision",
                        "concept": concept,
                        "priority": 2,
                        "reason": (
                            f"Estimated retention for '{concept}' is {r['retention_estimate']}% "
                            f"(memory stability {r['memory_stability']} days; priority: high)."
                        ),
                        "recommended_activity": (
                            f"Complete an active-recall spaced repetition drill on '{concept}' immediately."
                        ),
                        "expected_learning_outcome": (
                            f"Boost memory stability for '{concept}' and prevent forgetting decay."
                        ),
                        "verification_required": True,
                    }
                )

        # Rule 1, 4, 6, 7 across ConceptMastery records
        for concept, mastery in mastery_by_concept.items():
            if mastery.mastery_score < WEAKNESS_THRESHOLD:
                prereq = cls._has_known_prerequisite(concept)
                if prereq and mastery.mastery_score < 50.0:
                    add_rec(
                        {
                            "action_type": "prerequisite_learning",
                            "concept": prereq,
                            "priority": 2,
                            "reason": (
                                f"Low mastery ({mastery.mastery_score}%) on '{concept}' suggests "
                                f"strengthening prerequisite '{prereq}' first."
                            ),
                            "recommended_activity": (
                                f"Review '{prereq}' core principles and worked examples."
                            ),
                            "expected_learning_outcome": (
                                f"Establish prerequisite readiness for '{concept}'."
                            ),
                            "verification_required": True,
                        }
                    )

                add_rec(
                    {
                        "action_type": "foundational_teaching",
                        "concept": concept,
                        "priority": 3,
                        "reason": (
                            f"Concept mastery for '{concept}' is {mastery.mastery_score}% "
                            f"across {mastery.attempt_count} attempt(s)."
                        ),
                        "recommended_activity": (
                            f"Launch a step-by-step foundational lesson on '{concept}' in the AI Tutor."
                        ),
                        "expected_learning_outcome": (
                            f"Raise '{concept}' mastery above {WEAKNESS_THRESHOLD:.0f}%."
                        ),
                        "verification_required": True,
                    }
                )
            elif mastery.attempt_count >= MIN_EVIDENCE_THRESHOLD and mastery.mastery_score >= STRENGTH_THRESHOLD:
                # Rule 6: Strong mastery -> higher difficulty
                add_rec(
                    {
                        "action_type": "advance_difficulty",
                        "concept": concept,
                        "priority": 5,
                        "reason": (
                            f"Strong mastery ({mastery.mastery_score}%) verified across "
                            f"{mastery.attempt_count} attempts on '{concept}'."
                        ),
                        "recommended_activity": (
                            f"Attempt hard-difficulty synthesis problems on '{concept}'."
                        ),
                        "expected_learning_outcome": (
                            f"Deepen transfer and problem-solving speed under hard difficulty."
                        ),
                        "verification_required": False,
                    }
                )

        # Rule 4: Low confidence + correct answers (check recent correct low-confidence attempts)
        low_conf_correct_attempts = (
            db.query(LearningAttempt)
            .filter(
                LearningAttempt.student_id == student_id,
                LearningAttempt.is_correct == True,  # noqa: E712
                LearningAttempt.confidence <= 0.40,
            )
            .all()
        )
        low_conf_concepts = sorted({a.concept for a in low_conf_correct_attempts})
        for concept in low_conf_concepts:
            add_rec(
                {
                    "action_type": "confidence_reinforcement",
                    "concept": concept,
                    "priority": 4,
                    "reason": (
                        f"Correct answers on '{concept}' were submitted with low confidence (<= 40%)."
                    ),
                    "recommended_activity": (
                        f"Practice 2-3 medium reinforcement exercises on '{concept}' to build "
                        f"self-efficacy and confidence calibration."
                    ),
                    "expected_learning_outcome": (
                        f"Align confidence with demonstrated accuracy on '{concept}'."
                    ),
                    "verification_required": False,
                }
            )

        # Baseline fallback when student has no recorded attempts yet
        if not recommendations:
            add_rec(
                {
                    "action_type": "diagnostic_baseline",
                    "concept": "Diagnostic Baseline",
                    "priority": 3,
                    "reason": (
                        "No learning attempts recorded yet; a baseline diagnostic is required "
                        "before personalized interventions can be ranked."
                    ),
                    "recommended_activity": (
                        "Complete a short 3-question diagnostic quiz with confidence ratings."
                    ),
                    "expected_learning_outcome": (
                        "Establish an evidence-backed cognitive baseline across core concepts."
                    ),
                    "verification_required": True,
                }
            )

        recommendations.sort(key=lambda r: (r["priority"], r["concept"], r["action_type"]))
        primary_action = recommendations[0]

        # Optional Gemini educational summary (never invents scores)
        response_source = "RULE_BASED"
        ai_summary = (
            f"Recommended next step: {primary_action['action_type'].replace('_', ' ')} "
            f"for '{primary_action['concept']}' — {primary_action['reason']}"
        )
        if agent_service.client:
            prompt = (
                "You are EduMind AI's Study Coach. Summarize the student's top priority action "
                "in 1-2 encouraging sentences without inventing any new scores or attempts.\n"
                f"Primary action: {primary_action['action_type']} on {primary_action['concept']}\n"
                f"Reason: {primary_action['reason']}\n"
                f"Activity: {primary_action['recommended_activity']}\n"
                'Return ONLY JSON: {"summary": "<1-2 sentence coaching summary>"}'
            )
            raw = agent_service._call_gemini(prompt, response_json=True)
            parsed = agent_service._parse_json_safe(raw)
            if isinstance(parsed, dict):
                try:
                    framed = GeminiInterventionFraming.model_validate(parsed)
                    ai_summary = framed.summary
                    response_source = "LIVE_AI"
                except ValidationError:
                    pass

        return {
            "student_id": student_id,
            "response_source": response_source,
            "primary_action": primary_action,
            "recommendations": recommendations,
            "ai_summary": ai_summary,
        }

    @classmethod
    def get_tutor_cognitive_context(
        cls,
        db: Session,
        student_id: int,
        current_query: str = "",
    ) -> dict:
        """
        Build compact cognitive context for TutorAgent from persisted DB records,
        including weaknesses, misconceptions, mastery level, and recent AI explanations
        on similar queries so the tutor avoids repeating failed explanations.
        """
        profile = CognitiveLearningEngine.get_cognitive_profile(db, student_id)
        misconception_report = MisconceptionDetectiveEngine.analyze_student_misconceptions(
            db, student_id
        )

        from app.models.schemas_db import AIConversation

        recent_ai_msgs = (
            db.query(AIConversation)
            .filter(
                AIConversation.student_id == student_id,
                AIConversation.sender == "ai",
            )
            .order_by(AIConversation.id.desc())
            .limit(3)
            .all()
        )

        return {
            "overall_mastery": profile["overall_mastery"],
            "calibration_status": profile["calibration_status"],
            "weaknesses": profile["weaknesses"],
            "strengths": profile["strengths"],
            "misconceptions": [
                {
                    "concept": m["concept"],
                    "suspected_misconception": m["suspected_misconception"],
                    "prerequisite_gap": m["prerequisite_gap"],
                }
                for m in misconception_report["misconceptions"][:3]
            ],
            "previous_explanations": [
                m.message_text[:180] for m in recent_ai_msgs if m.message_text
            ],
            "current_query": current_query,
        }
