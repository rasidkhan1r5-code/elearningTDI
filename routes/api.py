"""
JSON API endpoints for AJAX interactions.
"""
from fastapi import APIRouter, Request, Depends, HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session, joinedload

from database import get_db
from models.user import User
from models.course import Course, Module, Lesson, CourseStatus
from models.quiz import Quiz
from models.progress import Progress, QuizAttempt, Certificate

router = APIRouter(tags=["api"])


@router.get("/courses")
async def api_courses(request: Request, db: Session = Depends(get_db)):
    """Get all published courses."""
    courses = db.query(Course).filter(Course.status == CourseStatus.PUBLISHED).all()
    return [{
        "id": c.id,
        "title": c.title,
        "description": c.description,
        "category": c.category.value if c.category else None,
        "module_count": c.module_count,
        "duration_minutes": c.duration_minutes
    } for c in courses]


@router.get("/progress/{course_id}")
async def api_progress(request: Request, course_id: int, db: Session = Depends(get_db)):
    """Get user progress for a course."""
    user = request.session.get("user")
    if not user:
        raise HTTPException(status_code=401)

    progress = db.query(Progress).filter(
        Progress.user_id == user["id"],
        Progress.course_id == course_id
    ).first()

    if not progress:
        return {"enrolled": False}

    return {
        "enrolled": True,
        "completion_percentage": progress.completion_percentage,
        "is_completed": progress.is_completed,
        "completed_lessons": progress.get_completed_lesson_ids(),
        "completed_modules": progress.get_completed_module_ids()
    }


@router.get("/stats")
async def api_stats(request: Request, db: Session = Depends(get_db)):
    """Get global stats (admin only)."""
    user = request.session.get("user")
    if not user or user.get("role") != "admin":
        raise HTTPException(status_code=403)

    from models.user import UserRole
    from sqlalchemy import func

    total_learners = db.query(User).filter(User.role == UserRole.LEARNER).count()
    total_courses = db.query(Course).filter(Course.status == CourseStatus.PUBLISHED).count()
    total_completions = db.query(Progress).filter(Progress.is_completed == True).count()
    total_certificates = db.query(Certificate).count()

    return {
        "total_learners": total_learners,
        "total_courses": total_courses,
        "total_completions": total_completions,
        "total_certificates": total_certificates
    }
