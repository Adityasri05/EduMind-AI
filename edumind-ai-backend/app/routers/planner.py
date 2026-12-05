from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.schemas_db import Student, StudyPlan
from app.schemas.validation import StudyPlanCreate, StudyPlanResponse
from app.services.agents import ExamStrategyAgent
from app.services.auth_utils import get_current_student, verify_student_ownership
from app.services.cognitive_engine import StudentNotFoundError
from app.services.intervention_engine import InterventionEngine
from typing import List, Optional

router = APIRouter(prefix="/planner", tags=["Study Planner"])

@router.get("/strategy/{days_remaining}")
def get_emergency_strategy(
    days_remaining: int,
    student_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_student: Student = Depends(get_current_student),
):
    goal = "engineering"
    cognitive_recommendations = []
    response_source = "DEMO_FALLBACK"

    if student_id:
        verify_student_ownership(current_student, student_id)
        student = db.query(Student).filter(Student.id == student_id).first()
        if not student:
            raise HTTPException(status_code=404, detail="Student not found")
        if student.learning_goal:
            goal = student.learning_goal

        action_plan = InterventionEngine.generate_next_actions(db, student_id)
        cognitive_recommendations = action_plan["recommendations"]
        response_source = action_plan["response_source"]

    timeline = ExamStrategyAgent.get_strategy_timeline(days_remaining, goal=goal)
    if cognitive_recommendations:
        priority_map = {1: "high", 2: "high", 3: "medium", 4: "medium", 5: "low"}
        evidence_blocks = [
            {
                "day": f"Priority {rec['priority']}",
                "task": f"[{rec['concept']}] {rec['recommended_activity']}",
                "priority": priority_map.get(rec["priority"], "medium"),
                "action_type": rec["action_type"],
            }
            for rec in cognitive_recommendations[:4]
        ]
        timeline = evidence_blocks
        if response_source == "DEMO_FALLBACK":
            response_source = "RULE_BASED"

    return {
        "days_remaining": days_remaining,
        "is_emergency_mode": days_remaining <= 20,
        "response_source": response_source,
        "recommended_timeline": timeline,
        "cognitive_recommendations": cognitive_recommendations,
    }


@router.get("/recommendations/{student_id}")
def get_cognitive_study_recommendations(
    student_id: int,
    db: Session = Depends(get_db),
    current_student: Student = Depends(get_current_student),
):
    """
    Generate study recommendations from actual cognitive evidence without overwriting
    existing user-created StudyPlan tasks.
    """
    verify_student_ownership(current_student, student_id)
    try:
        action_plan = InterventionEngine.generate_next_actions(db, student_id)
    except StudentNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    existing_tasks = db.query(StudyPlan).filter(StudyPlan.student_id == student_id).all()
    return {
        "student_id": student_id,
        "response_source": action_plan["response_source"],
        "ai_summary": action_plan["ai_summary"],
        "primary_action": action_plan["primary_action"],
        "recommended_actions": action_plan["recommendations"],
        "existing_tasks_preserved": len(existing_tasks),
    }

@router.post("/tasks", response_model=StudyPlanResponse)
def create_study_task(
    student_id: int,
    task_in: StudyPlanCreate,
    db: Session = Depends(get_db),
    current_student: Student = Depends(get_current_student),
):
    verify_student_ownership(current_student, student_id)
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    new_task = StudyPlan(
        student_id=student_id,
        title=task_in.title,
        subject=task_in.subject,
        priority=task_in.priority,
        completed=False
    )
    db.add(new_task)
    db.commit()
    db.refresh(new_task)
    return new_task

@router.get("/tasks/{student_id}", response_model=List[StudyPlanResponse])
def get_student_tasks(
    student_id: int,
    db: Session = Depends(get_db),
    current_student: Student = Depends(get_current_student),
):
    verify_student_ownership(current_student, student_id)
    tasks = db.query(StudyPlan).filter(StudyPlan.student_id == student_id).all()
    return tasks

@router.post("/tasks/{task_id}/toggle", response_model=StudyPlanResponse)
def toggle_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_student: Student = Depends(get_current_student),
):
    task = db.query(StudyPlan).filter(StudyPlan.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    verify_student_ownership(current_student, task.student_id)

    task.completed = not task.completed
    db.commit()
    db.refresh(task)
    return task
