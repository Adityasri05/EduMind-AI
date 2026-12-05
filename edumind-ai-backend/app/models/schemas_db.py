from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Text, Index, UniqueConstraint
from sqlalchemy.orm import relationship
from app.database import Base
import datetime

class Student(Base):
    __tablename__ = "students"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    phone_number = Column(String, unique=True, index=True, nullable=True)
    email = Column(String, unique=True, index=True, nullable=True)
    password_hash = Column(String, nullable=True)
    
    # Backwards compatibility vernacular properties
    class_level = Column(String, default="10th")
    preferred_dialect = Column(String, default="hinglish")
    board = Column(String, default="up")
    
    # EduMind AI Profile Vectors
    learning_goal = Column(String, default="engineering") # engineering, coding, medical, high_school, languages
    preferred_language = Column(String, default="english") # english, hindi, spanish, marathi, bengali
    learning_style = Column(String, default="visual") # visual, auditory, reading_writing, kinesthetic
    onboarding_completed = Column(Boolean, default=False, nullable=False)
    profile_picture = Column(String, nullable=True)
    age_range = Column(String, nullable=True)
    education_level = Column(String, nullable=True)
    institution_name = Column(String, nullable=True)
    academic_year = Column(String, nullable=True)
    primary_subjects = Column(Text, nullable=True)  # JSON array
    daily_study_availability = Column(String, nullable=True)
    session_duration = Column(String, nullable=True)
    learning_goals = Column(Text, nullable=True)  # JSON array
    retention_score = Column(Float, default=0.0)
    readiness_score = Column(Float, default=0.0)
    
    xp = Column(Integer, default=0)
    streak = Column(Integer, default=0)
    level = Column(Integer, default=1)
    study_hours = Column(Float, default=0.0)
    offline_mode = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    # Relationships
    analytics = relationship("LearningAnalytics", back_populates="student", cascade="all, delete-orphan")
    chats = relationship("AIConversation", back_populates="student", cascade="all, delete-orphan")
    plans = relationship("StudyPlan", back_populates="student", cascade="all, delete-orphan")
    spaced_cards = relationship("SpacedRepetitionCard", back_populates="student", cascade="all, delete-orphan")
    learning_attempts = relationship("LearningAttempt", back_populates="student", cascade="all, delete-orphan")
    concept_masteries = relationship("ConceptMastery", back_populates="student", cascade="all, delete-orphan")
    retention_reviews = relationship("RetentionReview", back_populates="student", cascade="all, delete-orphan")

class LearningAnalytics(Base):
    __tablename__ = "learning_analytics"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"))
    subject = Column(String, index=True)
    chapter_name = Column(String, index=True)
    mastery_percentage = Column(Integer, default=50) # 0 to 100
    confidence_score = Column(Integer, default=60) # 0 to 100
    weak_topic_detected = Column(Boolean, default=False)
    accuracy_rate = Column(Integer, default=70) # 0 to 100
    time_spent_seconds = Column(Integer, default=0)
    revision_priority = Column(String, default="medium") # high, medium, low

    student = relationship("Student", back_populates="analytics")

class AIConversation(Base):
    __tablename__ = "ai_conversations"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"))
    sender = Column(String) # user, ai
    message_text = Column(Text)
    voice_url = Column(String, nullable=True)
    image_url = Column(String, nullable=True)
    sentiment_signal = Column(String, nullable=True) # happy, confused, frustrated, confident
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)

    student = relationship("Student", back_populates="chats")

class QuestionBank(Base):
    __tablename__ = "question_bank"

    id = Column(Integer, primary_key=True, index=True)
    subject = Column(String, index=True)
    chapter = Column(String, index=True)
    question_text = Column(Text)
    options = Column(Text) # JSON-separated values
    correct_option = Column(Integer) # Index 0 to 3
    explanation_text = Column(Text)
    pyq_years = Column(String, nullable=True) # e.g. "2024, 2022"
    importance_tag = Column(String, default="high") # critical, very-high, high
    difficulty_level = Column(String, default="medium") # easy, medium, hard
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class StudyPlan(Base):
    __tablename__ = "study_plans"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"))
    title = Column(String)
    subject = Column(String)
    completed = Column(Boolean, default=False)
    priority = Column(String, default="medium") # high, medium, low
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    student = relationship("Student", back_populates="plans")

class SpacedRepetitionCard(Base):
    __tablename__ = "spaced_repetition_cards"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"))
    concept = Column(String, index=True)
    subject = Column(String, index=True)
    memory_strength = Column(Integer, default=50) # 0 to 100
    next_review_due = Column(String, default="Now") # "Now", "4 hours", "1 day", "2 days"
    last_reviewed = Column(String, nullable=True)

    student = relationship("Student", back_populates="spaced_cards")

class StudyCircle(Base):
    __tablename__ = "study_circles"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    members_count = Column(Integer, default=0)
    activity = Column(String)
    joined_by_student = Column(Boolean, default=False)


class LearningAttempt(Base):
    __tablename__ = "learning_attempts"
    __table_args__ = (
        Index("ix_learning_attempts_student_concept_created", "student_id", "concept", "created_at"),
    )

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    question_id = Column(Integer, nullable=True, index=True)
    subject = Column(String, nullable=False, index=True)
    concept = Column(String, nullable=False, index=True)
    is_correct = Column(Boolean, nullable=False)
    confidence = Column(Float, nullable=False)  # 0.0 to 1.0
    response_time_seconds = Column(Float, nullable=False, default=0.0)
    difficulty = Column(String, nullable=False, default="medium")  # easy, medium, hard
    misconception_tag = Column(String, nullable=True, index=True)
    question_text = Column(Text, nullable=True)
    expected_answer = Column(String, nullable=True)
    student_answer = Column(String, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.datetime.utcnow, index=True)

    student = relationship("Student", back_populates="learning_attempts")


class ConceptMastery(Base):
    __tablename__ = "concept_mastery"
    __table_args__ = (
        UniqueConstraint("student_id", "concept", name="uq_concept_mastery_student_concept"),
        Index("ix_concept_mastery_student_concept", "student_id", "concept"),
    )

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    concept = Column(String, nullable=False, index=True)
    mastery_score = Column(Float, nullable=False, default=0.0)  # 0.0 to 100.0
    attempt_count = Column(Integer, nullable=False, default=0)
    correct_count = Column(Integer, nullable=False, default=0)
    confidence_score = Column(Float, nullable=False, default=0.0)  # 0.0 to 1.0
    last_attempt_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, nullable=False, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    student = relationship("Student", back_populates="concept_masteries")


class RetentionReview(Base):
    __tablename__ = "retention_reviews"
    __table_args__ = (
        Index("ix_retention_reviews_student_concept_reviewed", "student_id", "concept", "reviewed_at"),
    )

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    subject = Column(String, nullable=False, index=True)
    concept = Column(String, nullable=False, index=True)
    is_correct = Column(Boolean, nullable=False)
    confidence = Column(Float, nullable=False, default=0.5)  # 0.0 to 1.0
    difficulty = Column(String, nullable=False, default="medium")
    initial_retention = Column(Float, nullable=False)  # R0 (0.0 to 100.0)
    memory_stability_days = Column(Float, nullable=False)  # S (days, > 0)
    recommended_interval_minutes = Column(Integer, nullable=False)
    next_review_at = Column(DateTime, nullable=False, index=True)
    reviewed_at = Column(DateTime, nullable=False, default=datetime.datetime.utcnow, index=True)

    student = relationship("Student", back_populates="retention_reviews")
