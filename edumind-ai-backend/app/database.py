from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, declarative_base
from app.config import settings

# If connecting to SQLite, require check_same_thread=False parameter
connect_args = {"check_same_thread": False} if settings.DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(
    settings.DATABASE_URL, connect_args=connect_args
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def ensure_sqlite_columns():
    """Safely add newly introduced nullable columns on existing SQLite tables."""
    if not settings.DATABASE_URL.startswith("sqlite"):
        return
    with engine.begin() as conn:
        tables = {
            row[0]
            for row in conn.execute(
                text("SELECT name FROM sqlite_master WHERE type='table'")
            ).fetchall()
        }
        if "students" in tables:
            student_cols = {
                row[1]
                for row in conn.execute(text("PRAGMA table_info(students)")).fetchall()
            }
            for col_name, col_def in [
                ("password_hash", "VARCHAR"),
                ("onboarding_completed", "BOOLEAN NOT NULL DEFAULT 0"),
                ("profile_picture", "VARCHAR"),
                ("age_range", "VARCHAR"),
                ("education_level", "VARCHAR"),
                ("institution_name", "VARCHAR"),
                ("academic_year", "VARCHAR"),
                ("primary_subjects", "TEXT"),
                ("daily_study_availability", "VARCHAR"),
                ("session_duration", "VARCHAR"),
                ("learning_goals", "TEXT"),
            ]:
                if col_name not in student_cols:
                    conn.execute(text(f"ALTER TABLE students ADD COLUMN {col_name} {col_def}"))

        if "learning_attempts" in tables:
            existing_cols = {
                row[1]
                for row in conn.execute(text("PRAGMA table_info(learning_attempts)")).fetchall()
            }
            for col_name, col_type in [
                ("question_text", "TEXT"),
                ("expected_answer", "VARCHAR"),
                ("student_answer", "VARCHAR"),
            ]:
                if col_name not in existing_cols:
                    conn.execute(
                        text(f"ALTER TABLE learning_attempts ADD COLUMN {col_name} {col_type}")
                    )


# DB Dependency injection to fetch active sessions
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
