"""
Misconception Detective Engine for EduMind AI.

Analyzes persisted LearningAttempt records to detect recurring conceptual
errors, confidence-related error patterns, and prerequisite knowledge gaps.
Uses Gemini for educational explanations when available, with strict Pydantic
validation and deterministic RULE_BASED fallback.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from typing import Dict, List, Optional

from pydantic import BaseModel, Field, ValidationError
from sqlalchemy.orm import Session

from app.models.schemas_db import LearningAttempt, QuestionBank, Student
from app.services import agents as agent_service
from app.services.cognitive_engine import StudentNotFoundError

REPEATED_ERROR_THRESHOLD = 2
HIGH_CONFIDENCE_THRESHOLD = 0.70
LOW_CONFIDENCE_THRESHOLD = 0.40

PREREQUISITE_MAP: Dict[str, str] = {
    "taylor series": "Derivatives & Power Series",
    "integrals": "Antiderivatives & Limits",
    "derivatives": "Limits & Continuity",
    "wave optics": "Wave Superposition & Path Difference",
    "thermodynamics": "Ideal Gas Laws & Energy Conservation",
    "binary trees": "Recursion & Pointer References",
    "algorithms": "Time Complexity & Basic Data Structures",
    "linear algebra": "Vectors & Matrix Operations",
    "eigenvalues": "Matrix Determinants & Linear Transformations",
}


class GeminiMisconceptionOutput(BaseModel):
    """Strict schema for validating Gemini misconception explanations."""

    likely_misconception: str = Field(..., min_length=3, max_length=300)
    simple_explanation: str = Field(..., min_length=5, max_length=1500)
    step_by_step_correction: List[str] = Field(..., min_length=1, max_length=8)
    prerequisite_concept: str = Field(..., min_length=2, max_length=200)
    verification_question: str = Field(..., min_length=5, max_length=600)


class MisconceptionDetectiveEngine:
    """Identifies recurring conceptual errors from actual student learning evidence."""

    @staticmethod
    def _ensure_student(db: Session, student_id: int) -> Student:
        student = db.query(Student).filter(Student.id == student_id).first()
        if not student:
            raise StudentNotFoundError(f"Student with id={student_id} not found")
        return student

    @staticmethod
    def _infer_prerequisite(concept: str, subject: str) -> str:
        key = concept.strip().lower()
        for known, prereq in PREREQUISITE_MAP.items():
            if known in key or key in known:
                return prereq
        return f"Foundational {subject} principles"

    @staticmethod
    def _resolve_question_context(db: Session, attempt: LearningAttempt) -> dict:
        """Extract actual recorded question, expected answer, and student answer."""
        question_text = attempt.question_text
        expected_answer = attempt.expected_answer
        student_answer = attempt.student_answer

        if (not question_text or not expected_answer) and attempt.question_id:
            q_row = (
                db.query(QuestionBank)
                .filter(QuestionBank.id == attempt.question_id)
                .first()
            )
            if q_row:
                question_text = question_text or q_row.question_text
                if not expected_answer:
                    expected_answer = f"Option index {q_row.correct_option}"

        return {
            "question": question_text or "Not recorded in attempt",
            "expected_answer": expected_answer or "Not recorded in attempt",
            "student_answer": student_answer
            or (
                f"Incorrect response on attempt #{attempt.id} "
                f"(difficulty={attempt.difficulty}, confidence={attempt.confidence:.2f})"
            ),
        }

    @staticmethod
    def _detect_confidence_patterns(concept_attempts: List[LearningAttempt]) -> dict:
        high_conf_incorrect = [
            a
            for a in concept_attempts
            if not a.is_correct and float(a.confidence) >= HIGH_CONFIDENCE_THRESHOLD
        ]
        low_conf_correct = [
            a
            for a in concept_attempts
            if a.is_correct and float(a.confidence) <= LOW_CONFIDENCE_THRESHOLD
        ]
        incorrect_attempts = [a for a in concept_attempts if not a.is_correct]

        patterns: List[str] = []
        if high_conf_incorrect:
            patterns.append("high_confidence_incorrect")
        if low_conf_correct:
            patterns.append("low_confidence_correct")
        if len(incorrect_attempts) >= REPEATED_ERROR_THRESHOLD:
            patterns.append("repeated_incorrect_on_concept")

        return {
            "patterns": patterns,
            "high_confidence_incorrect_count": len(high_conf_incorrect),
            "low_confidence_correct_count": len(low_conf_correct),
            "repeated_incorrect": len(incorrect_attempts) >= REPEATED_ERROR_THRESHOLD,
        }

    @classmethod
    def _build_rule_based_explanation(
        cls,
        *,
        concept: str,
        subject: str,
        suspected_misconception: str,
        prerequisite: str,
        evidence_sufficient: bool,
        example_incorrect: str,
    ) -> dict:
        if evidence_sufficient:
            simple = (
                f"Repeated incorrect attempts on {concept} suggest a conceptual gap "
                f"around '{suspected_misconception}'."
            )
        else:
            simple = (
                f"Only a single incorrect attempt was observed on {concept}; "
                f"more attempts are needed to confirm whether '{suspected_misconception}' "
                f"is a recurring misconception."
            )

        steps = [
            f"1. Review the prerequisite concept: {prerequisite}.",
            f"2. Compare your previous response ({example_incorrect}) against the core definition of {concept}.",
            f"3. Work through one guided example on {concept} and verify each step.",
        ]
        verification_q = (
            f"Explain the key rule governing {concept} and solve a medium-difficulty "
            f"problem without referring to hints."
        )
        return {
            "simple_explanation": simple,
            "step_by_step_correction": steps,
            "prerequisite_concept": prerequisite,
            "verification_question": verification_q,
        }

    @classmethod
    def _try_gemini_explanation(
        cls,
        *,
        concept: str,
        subject: str,
        question: str,
        expected_answer: str,
        student_answer: str,
        previous_mistakes: List[str],
        evidence_sufficient: bool,
    ) -> Optional[GeminiMisconceptionOutput]:
        if not agent_service.client:
            return None

        certainty_rule = (
            "There are repeated incorrect attempts, so describe the likely misconception clearly."
            if evidence_sufficient
            else "There is INSUFFICIENT EVIDENCE (only 1 incorrect attempt). Do NOT claim the misconception is certain; frame it explicitly as a tentative hypothesis."
        )

        mistakes_block = "\n".join(f"- {m}" for m in previous_mistakes) or "- None"
        prompt = (
            "You are EduMind AI's Misconception Detective.\n"
            f"Subject: {subject}\n"
            f"Concept: {concept}\n"
            f"Actual question: {question}\n"
            f"Expected answer: {expected_answer}\n"
            f"Student answer: {student_answer}\n"
            f"Previous relevant mistakes (ONLY from recorded database attempts):\n{mistakes_block}\n\n"
            "Rules:\n"
            "- Never invent historical attempts or claim unrecorded facts.\n"
            f"- {certainty_rule}\n"
            "- Return ONLY valid JSON matching this exact schema:\n"
            '{"likely_misconception": "<concise label>", '
            '"simple_explanation": "<clear explanation>", '
            '"step_by_step_correction": ["step 1", "step 2", "step 3"], '
            '"prerequisite_concept": "<one prerequisite concept>", '
            '"verification_question": "<one targeted verification question>"}\n'
        )

        raw = agent_service._call_gemini(prompt, response_json=True)
        parsed = agent_service._parse_json_safe(raw)
        if not isinstance(parsed, dict):
            return None

        try:
            return GeminiMisconceptionOutput.model_validate(parsed)
        except ValidationError:
            return None

    @classmethod
    def analyze_student_misconceptions(cls, db: Session, student_id: int) -> dict:
        """
        Analyze all persisted LearningAttempt records for student_id and return an
        explainable misconception report.
        """
        cls._ensure_student(db, student_id)

        attempts = (
            db.query(LearningAttempt)
            .filter(LearningAttempt.student_id == student_id)
            .order_by(LearningAttempt.created_at.asc(), LearningAttempt.id.asc())
            .all()
        )

        if not attempts:
            return {
                "student_id": student_id,
                "total_attempts_analyzed": 0,
                "total_incorrect_attempts": 0,
                "overall_status": "insufficient_evidence",
                "confidence_patterns_summary": {
                    "high_confidence_incorrect_count": 0,
                    "low_confidence_correct_count": 0,
                    "concepts_with_repeated_errors": [],
                },
                "misconceptions": [],
            }

        attempts_by_concept: Dict[str, List[LearningAttempt]] = defaultdict(list)
        for attempt in attempts:
            attempts_by_concept[attempt.concept].append(attempt)

        total_incorrect = sum(1 for a in attempts if not a.is_correct)
        total_high_conf_incorrect = 0
        total_low_conf_correct = 0
        concepts_with_repeated_errors: List[str] = []
        reports: List[dict] = []

        for concept, concept_attempts in attempts_by_concept.items():
            pattern_info = cls._detect_confidence_patterns(concept_attempts)
            total_high_conf_incorrect += pattern_info["high_confidence_incorrect_count"]
            total_low_conf_correct += pattern_info["low_confidence_correct_count"]
            if pattern_info["repeated_incorrect"]:
                concepts_with_repeated_errors.append(concept)

            incorrect_attempts = [a for a in concept_attempts if not a.is_correct]
            if not incorrect_attempts:
                continue

            evidence_count = len(incorrect_attempts)
            evidence_sufficient = evidence_count >= REPEATED_ERROR_THRESHOLD
            subject = incorrect_attempts[-1].subject

            tag_counts = Counter(
                a.misconception_tag for a in incorrect_attempts if a.misconception_tag
            )
            if tag_counts:
                primary_tag = tag_counts.most_common(1)[0][0]
            elif evidence_sufficient:
                primary_tag = f"recurring_{concept.lower().replace(' ', '_')}_error"
            else:
                primary_tag = f"unconfirmed_{concept.lower().replace(' ', '_')}_error"

            latest_incorrect = incorrect_attempts[-1]
            q_ctx = cls._resolve_question_context(db, latest_incorrect)
            previous_mistakes = [
                (
                    f"Attempt #{a.id}: tag={a.misconception_tag or 'none'}, "
                    f"confidence={a.confidence:.2f}, difficulty={a.difficulty}, "
                    f"student_answer={a.student_answer or 'not recorded'}"
                )
                for a in incorrect_attempts
            ]

            prerequisite = cls._infer_prerequisite(concept, subject)

            # Severity & Priority
            if evidence_sufficient and (
                pattern_info["high_confidence_incorrect_count"] > 0 or evidence_count >= 3
            ):
                severity = "high"
                priority = 1
            elif evidence_sufficient or pattern_info["high_confidence_incorrect_count"] > 0:
                severity = "medium"
                priority = 2
            else:
                severity = "low"
                priority = 3

            # Gemini explanation (with strict schema validation and RULE_BASED fallback)
            ai_out = cls._try_gemini_explanation(
                concept=concept,
                subject=subject,
                question=q_ctx["question"],
                expected_answer=q_ctx["expected_answer"],
                student_answer=q_ctx["student_answer"],
                previous_mistakes=previous_mistakes,
                evidence_sufficient=evidence_sufficient,
            )

            if ai_out is not None:
                analysis_source = "LIVE_AI"
                suspected_misconception = (
                    ai_out.likely_misconception
                    if evidence_sufficient
                    else f"Tentative (insufficient evidence): {ai_out.likely_misconception}"
                )
                prerequisite = ai_out.prerequisite_concept
                explanation_payload = {
                    "simple_explanation": ai_out.simple_explanation,
                    "step_by_step_correction": ai_out.step_by_step_correction,
                    "prerequisite_concept": ai_out.prerequisite_concept,
                    "verification_question": ai_out.verification_question,
                }
            else:
                analysis_source = "RULE_BASED"
                suspected_misconception = (
                    primary_tag
                    if evidence_sufficient
                    else f"Tentative (insufficient evidence): {primary_tag}"
                )
                explanation_payload = cls._build_rule_based_explanation(
                    concept=concept,
                    subject=subject,
                    suspected_misconception=primary_tag,
                    prerequisite=prerequisite,
                    evidence_sufficient=evidence_sufficient,
                    example_incorrect=q_ctx["student_answer"],
                )

            if evidence_sufficient:
                corrective_action = (
                    f"Review '{prerequisite}' and complete 2 targeted practice questions "
                    f"on '{concept}' with step-by-step verification."
                )
                verification_req = (
                    f"Must answer at least 1 {latest_incorrect.difficulty} verification "
                    f"question on '{concept}' correctly with calibrated confidence."
                )
            else:
                corrective_action = (
                    f"Gather at least {REPEATED_ERROR_THRESHOLD} attempts on '{concept}' "
                    f"before locking in a remediation plan; review '{prerequisite}' if errors repeat."
                )
                verification_req = (
                    f"Additional diagnostic attempt required on '{concept}' to confirm "
                    f"whether this is a recurring misconception."
                )

            reports.append(
                {
                    "concept": concept,
                    "subject": subject,
                    "suspected_misconception": suspected_misconception,
                    "evidence_count": evidence_count,
                    "total_attempts": len(concept_attempts),
                    "evidence_sufficient": evidence_sufficient,
                    "example_incorrect_response": q_ctx["student_answer"],
                    "confidence_patterns": pattern_info["patterns"],
                    "severity": severity,
                    "priority": priority,
                    "prerequisite_gap": prerequisite,
                    "recommended_corrective_action": corrective_action,
                    "verification_question_requirement": verification_req,
                    "analysis_source": analysis_source,
                    "explanation": explanation_payload,
                }
            )

        reports.sort(key=lambda r: (r["priority"], -r["evidence_count"], r["concept"]))

        if any(r["evidence_sufficient"] for r in reports):
            overall_status = "misconceptions_detected"
        elif total_incorrect > 0:
            overall_status = "insufficient_evidence"
        else:
            overall_status = "no_misconceptions_detected"

        return {
            "student_id": student_id,
            "total_attempts_analyzed": len(attempts),
            "total_incorrect_attempts": total_incorrect,
            "overall_status": overall_status,
            "confidence_patterns_summary": {
                "high_confidence_incorrect_count": total_high_conf_incorrect,
                "low_confidence_correct_count": total_low_conf_correct,
                "concepts_with_repeated_errors": sorted(concepts_with_repeated_errors),
            },
            "misconceptions": reports,
        }
