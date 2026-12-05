from pydantic import BaseModel, Field
from typing import Optional, List, Literal
import datetime

# --- Student schemas ---
class StudentBase(BaseModel):
    name: str
    class_level: str = "10th"
    preferred_dialect: str = "hinglish"
    board: str = "up"
    
    # EduMind AI Profile Vectors
    learning_goal: str = "engineering"
    preferred_language: str = "english"
    learning_style: str = "visual"
    retention_score: float = 0.0
    readiness_score: float = 0.0

class StudentCreate(StudentBase):
    phone_number: Optional[str] = None
    email: Optional[str] = None
    password: Optional[str] = None


class StudentLogin(BaseModel):
    identifier: str = Field(..., min_length=1)
    password: Optional[str] = None


class StudentResponse(StudentBase):
    id: int
    email: Optional[str] = None
    onboarding_completed: bool = False
    profile_picture: Optional[str] = None
    age_range: Optional[str] = None
    education_level: Optional[str] = None
    institution_name: Optional[str] = None
    academic_year: Optional[str] = None
    primary_subjects: List[str] = Field(default_factory=list)
    daily_study_availability: Optional[str] = None
    session_duration: Optional[str] = None
    learning_goals: List[str] = Field(default_factory=list)
    xp: int
    streak: int
    level: int
    study_hours: float
    offline_mode: bool
    created_at: datetime.datetime
    access_token: Optional[str] = None
    token_type: Optional[str] = "bearer"

    class Config:
        from_attributes = True


class StudentProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    profile_picture: Optional[str] = Field(default=None, max_length=500)
    age_range: Optional[str] = Field(default=None, max_length=40)
    education_level: Optional[str] = Field(default=None, max_length=80)
    institution_name: Optional[str] = Field(default=None, max_length=160)
    class_level: Optional[str] = Field(default=None, max_length=80)
    academic_year: Optional[str] = Field(default=None, max_length=60)
    primary_subjects: Optional[List[str]] = None
    learning_style: Optional[str] = Field(default=None, max_length=40)
    preferred_language: Optional[str] = Field(default=None, max_length=40)
    daily_study_availability: Optional[str] = Field(default=None, max_length=60)
    session_duration: Optional[str] = Field(default=None, max_length=60)
    learning_goals: Optional[List[str]] = None


class StudentOnboardingComplete(BaseModel):
    full_name: str = Field(..., min_length=1, max_length=120)
    profile_picture: Optional[str] = Field(default=None, max_length=500)
    age_range: Optional[str] = Field(default=None, max_length=40)
    education_level: str = Field(..., min_length=1, max_length=80)
    institution_name: Optional[str] = Field(default=None, max_length=160)
    class_level: str = Field(..., min_length=1, max_length=80)
    academic_year: str = Field(..., min_length=1, max_length=60)
    primary_subjects: List[str] = Field(..., min_length=1)
    learning_style: str = Field(..., min_length=1, max_length=40)
    preferred_language: str = Field(..., min_length=1, max_length=40)
    daily_study_availability: str = Field(..., min_length=1, max_length=60)
    session_duration: str = Field(..., min_length=1, max_length=60)
    learning_goals: List[str] = Field(..., min_length=1)


class OnboardingStatusResponse(BaseModel):
    student_id: int
    onboarding_completed: bool
    missing_fields: List[str] = Field(default_factory=list)

# --- Chat schemas ---
class ChatMessageBase(BaseModel):
    sender: str # user, ai
    message_text: str
    voice_url: Optional[str] = None
    image_url: Optional[str] = None

class ChatMessageCreate(ChatMessageBase):
    sentiment_signal: Optional[str] = None

# Support dynamic visual double-panel tutoring response payloads
class ChatMessageResponse(ChatMessageBase):
    id: int
    timestamp: datetime.datetime
    steps: Optional[List[str]] = None
    formulas: Optional[List[str]] = None
    examples: Optional[List[str]] = None
    conceptMap: Optional[dict] = None
    verification_question: Optional[str] = None
    response_source: Optional[Literal["LIVE_AI", "RULE_BASED", "DEMO_FALLBACK"]] = None

    class Config:
        from_attributes = True

# --- Analytics schemas ---
class AnalyticsResponse(BaseModel):
    id: int
    student_id: int
    subject: str
    chapter_name: str
    mastery_percentage: int
    confidence_score: int
    weak_topic_detected: bool
    accuracy_rate: int
    time_spent_seconds: int
    revision_priority: str

    class Config:
        from_attributes = True

# --- Quiz schemas ---
class QuizQuestionResponse(BaseModel):
    id: int
    subject: str
    chapter: str
    question_text: str
    options: List[str]
    correct_option: int
    explanation_text: str
    pyq_years: Optional[str] = None
    importance_tag: str
    difficulty_level: str

# --- Study Plan schemas ---
class StudyPlanCreate(BaseModel):
    title: str
    subject: str
    priority: str = "medium"

class StudyPlanResponse(StudyPlanCreate):
    id: int
    completed: bool
    created_at: datetime.datetime

    class Config:
        from_attributes = True

# --- Spaced Repetition schemas ---
class SpacedRepetitionCardResponse(BaseModel):
    id: int
    student_id: int
    concept: str
    subject: str
    memory_strength: int
    next_review_due: str
    last_reviewed: Optional[str] = None

    class Config:
        from_attributes = True

# --- Study Circle schemas ---
class StudyCircleResponse(BaseModel):
    id: int
    name: str
    members_count: int
    activity: str
    joined_by_student: bool

    class Config:
        from_attributes = True


# --- Cognitive Learning Engine schemas ---
class LearningAttemptCreate(BaseModel):
    student_id: int = Field(..., gt=0)
    question_id: Optional[int] = Field(default=None, gt=0)
    selected_option: Optional[int] = Field(default=None, ge=0, le=3)
    subject: str = Field(..., min_length=1, max_length=120)
    concept: str = Field(..., min_length=1, max_length=120)
    is_correct: bool
    confidence: float = Field(..., ge=0.0, le=1.0)
    response_time_seconds: float = Field(default=0.0, ge=0.0)
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    misconception_tag: Optional[str] = Field(default=None, max_length=120)
    question_text: Optional[str] = Field(default=None, max_length=2000)
    expected_answer: Optional[str] = Field(default=None, max_length=500)
    student_answer: Optional[str] = Field(default=None, max_length=500)


class LearningAttemptResponse(BaseModel):
    id: int
    student_id: int
    question_id: Optional[int] = None
    subject: str
    concept: str
    is_correct: bool
    confidence: float
    response_time_seconds: float
    difficulty: str
    misconception_tag: Optional[str] = None
    question_text: Optional[str] = None
    expected_answer: Optional[str] = None
    student_answer: Optional[str] = None
    created_at: datetime.datetime

    class Config:
        from_attributes = True


class ConceptMasteryResponse(BaseModel):
    id: int
    student_id: int
    concept: str
    mastery_score: float
    attempt_count: int
    correct_count: int
    confidence_score: float
    last_attempt_at: Optional[datetime.datetime] = None
    updated_at: datetime.datetime

    class Config:
        from_attributes = True


class EvidenceSufficiencyResponse(BaseModel):
    sufficient: bool
    attempt_count: int
    minimum_required: int
    status: Literal["none", "insufficient", "sufficient"]


class AttemptRecordResponse(BaseModel):
    status: str = "recorded"
    attempt: LearningAttemptResponse
    concept_mastery: ConceptMasteryResponse
    evidence_sufficiency: EvidenceSufficiencyResponse


class MisconceptionSummary(BaseModel):
    tag: str
    count: int


class CognitiveProfileResponse(BaseModel):
    student_id: int
    total_attempts: int
    overall_mastery: float
    overall_accuracy: float
    average_confidence: float
    calibration_error: float
    calibration_bias: float
    calibration_status: Literal["insufficient_evidence", "overconfident", "underconfident", "calibrated"]
    evidence_sufficiency: EvidenceSufficiencyResponse
    strengths: List[str]
    developing: List[str]
    weaknesses: List[str]
    insufficient_evidence_concepts: List[str]
    top_misconceptions: List[MisconceptionSummary]
    concepts: List[ConceptMasteryResponse]


# --- Misconception Detective schemas ---
class MisconceptionExplanation(BaseModel):
    simple_explanation: str
    step_by_step_correction: List[str]
    prerequisite_concept: str
    verification_question: str


class MisconceptionItemResponse(BaseModel):
    concept: str
    subject: str
    suspected_misconception: str
    evidence_count: int
    total_attempts: int
    evidence_sufficient: bool
    example_incorrect_response: str
    confidence_patterns: List[str]
    severity: Literal["high", "medium", "low"]
    priority: int
    prerequisite_gap: str
    recommended_corrective_action: str
    verification_question_requirement: str
    analysis_source: Literal["LIVE_AI", "RULE_BASED"]
    explanation: MisconceptionExplanation


class ConfidencePatternsSummary(BaseModel):
    high_confidence_incorrect_count: int
    low_confidence_correct_count: int
    concepts_with_repeated_errors: List[str]


class MisconceptionReportResponse(BaseModel):
    student_id: int
    total_attempts_analyzed: int
    total_incorrect_attempts: int
    overall_status: Literal[
        "misconceptions_detected",
        "insufficient_evidence",
        "no_misconceptions_detected",
    ]
    confidence_patterns_summary: ConfidencePatternsSummary
    misconceptions: List[MisconceptionItemResponse]


# --- Predictive Retention Engine schemas ---
class RetentionConceptResponse(BaseModel):
    concept: str
    subject: str
    retention_estimate: Optional[float] = None
    memory_stability: Optional[float] = None
    last_reviewed: Optional[datetime.datetime] = None
    next_review: Optional[datetime.datetime] = None
    recommended_interval_label: Optional[str] = None
    review_priority: Literal["high", "medium", "low", "insufficient_history"]
    evidence_count: int


class RetentionReportResponse(BaseModel):
    student_id: int
    estimate_disclaimer: str
    overall_status: Literal["active", "insufficient_history"]
    high_priority_concepts: List[str]
    concepts: List[RetentionConceptResponse]


# --- Next Best Action (Intervention) schemas ---
class NextBestActionItem(BaseModel):
    action_type: Literal[
        "misconception_correction",
        "prerequisite_learning",
        "conceptual_clarification",
        "immediate_revision",
        "foundational_teaching",
        "confidence_reinforcement",
        "advance_difficulty",
        "diagnostic_baseline",
    ]
    concept: str
    priority: int
    reason: str
    recommended_activity: str
    expected_learning_outcome: str
    verification_required: bool


class NextBestActionResponse(BaseModel):
    student_id: int
    response_source: Literal["LIVE_AI", "RULE_BASED", "DEMO_FALLBACK"]
    primary_action: NextBestActionItem
    recommendations: List[NextBestActionItem]
    ai_summary: str
