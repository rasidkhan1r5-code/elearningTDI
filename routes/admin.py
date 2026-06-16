"""
Admin back-office routes: dashboard, user management, course management, reports.
"""
from fastapi import APIRouter, Request, Depends, HTTPException, Form, UploadFile, File
from fastapi.responses import RedirectResponse, HTMLResponse, StreamingResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func
from passlib.hash import bcrypt
from datetime import datetime, timezone
import csv
import io
import os
import json

from database import get_db
from models.user import User, UserRole
from models.course import Course, Module, Lesson, Category, CourseStatus
from models.quiz import Quiz, Question, Answer
from models.progress import Progress, QuizAttempt, Certificate

router = APIRouter(tags=["admin"])
templates = Jinja2Templates(directory="templates")


def require_admin(request: Request):
    """Verify admin role."""
    user = request.session.get("user")
    if not user or user.get("role") != "admin":
        raise HTTPException(status_code=302, headers={"Location": "/login"})
    return user


# ── Dashboard ─────────────────────────────────────────────

@router.get("/dashboard", response_class=HTMLResponse)
async def admin_dashboard(request: Request, db: Session = Depends(get_db)):
    user = request.session.get("user")
    if not user or user.get("role") != "admin":
        return RedirectResponse(url="/login", status_code=302)

    # Stats
    total_learners = db.query(User).filter(User.role == UserRole.LEARNER).count()
    active_learners = db.query(User).filter(User.role == UserRole.LEARNER, User.is_active == True).count()
    total_courses = db.query(Course).count()
    published_courses = db.query(Course).filter(Course.status == CourseStatus.PUBLISHED).count()

    # Completion rate
    total_progress = db.query(Progress).count()
    completed_progress = db.query(Progress).filter(Progress.is_completed == True).count()
    completion_rate = (completed_progress / total_progress * 100) if total_progress > 0 else 0

    # Most popular courses
    popular_courses = db.query(
        Course.id, Course.title, Course.category_id,
        func.count(Progress.id).label("enrollment_count")
    ).outerjoin(Progress).group_by(Course.id).order_by(
        func.count(Progress.id).desc()
    ).limit(5).all()

    # Recent activity
    recent_attempts = db.query(QuizAttempt).options(
        joinedload(QuizAttempt.user),
        joinedload(QuizAttempt.quiz)
    ).order_by(QuizAttempt.attempted_at.desc()).limit(10).all()

    # Certificates issued
    total_certificates = db.query(Certificate).count()

    return templates.TemplateResponse("admin/dashboard.html", {
        "request": request,
        "user": user,
        "total_learners": total_learners,
        "active_learners": active_learners,
        "total_courses": total_courses,
        "published_courses": published_courses,
        "completion_rate": completion_rate,
        "popular_courses": popular_courses,
        "recent_attempts": recent_attempts,
        "total_certificates": total_certificates,
        "total_progress": total_progress,
        "completed_progress": completed_progress
    })


# ── User Management ──────────────────────────────────────

@router.get("/users", response_class=HTMLResponse)
async def users_list(request: Request, db: Session = Depends(get_db)):
    user = request.session.get("user")
    if not user or user.get("role") != "admin":
        return RedirectResponse(url="/login", status_code=302)

    users = db.query(User).order_by(User.created_at.desc()).all()

    # Get progress stats for each user
    user_stats = {}
    for u in users:
        if u.role == UserRole.LEARNER:
            progress_list = db.query(Progress).filter(Progress.user_id == u.id).all()
            completed = len([p for p in progress_list if p.is_completed])
            in_progress = len([p for p in progress_list if not p.is_completed])
            user_stats[u.id] = {
                "completed": completed,
                "in_progress": in_progress,
                "total": len(progress_list)
            }

    return templates.TemplateResponse("admin/users.html", {
        "request": request,
        "user": user,
        "users": users,
        "user_stats": user_stats
    })


@router.post("/users/create")
async def create_user(
    request: Request,
    email: str = Form(...),
    first_name: str = Form(...),
    last_name: str = Form(...),
    password: str = Form(...),
    role: str = Form(...),
    db: Session = Depends(get_db)
):
    user = request.session.get("user")
    if not user or user.get("role") != "admin":
        return RedirectResponse(url="/login", status_code=302)

    existing = db.query(User).filter(User.email == email).first()
    if existing:
        return RedirectResponse(url="/admin/users?error=email_exists", status_code=302)

    new_user = User(
        email=email,
        password_hash=bcrypt.hash(password),
        first_name=first_name,
        last_name=last_name,
        role=UserRole(role),
        is_active=True
    )
    db.add(new_user)
    db.commit()

    return RedirectResponse(url="/admin/users?success=created", status_code=302)


@router.post("/users/{user_id}/update")
async def update_user(
    request: Request,
    user_id: int,
    db: Session = Depends(get_db)
):
    user = request.session.get("user")
    if not user or user.get("role") != "admin":
        return RedirectResponse(url="/login", status_code=302)

    form_data = await request.form()
    target_user = db.query(User).filter(User.id == user_id).first()
    if not target_user:
        raise HTTPException(status_code=404)

    target_user.first_name = form_data.get("first_name", target_user.first_name)
    target_user.last_name = form_data.get("last_name", target_user.last_name)
    target_user.email = form_data.get("email", target_user.email)

    new_password = form_data.get("password", "")
    if new_password and new_password.strip():
        target_user.password_hash = bcrypt.hash(new_password)

    role_val = form_data.get("role")
    if role_val:
        target_user.role = UserRole(role_val)

    db.commit()
    return RedirectResponse(url="/admin/users?success=updated", status_code=302)


@router.post("/users/{user_id}/toggle")
async def toggle_user(request: Request, user_id: int, db: Session = Depends(get_db)):
    user = request.session.get("user")
    if not user or user.get("role") != "admin":
        return RedirectResponse(url="/login", status_code=302)

    target_user = db.query(User).filter(User.id == user_id).first()
    if not target_user:
        raise HTTPException(status_code=404)

    target_user.is_active = not target_user.is_active
    db.commit()

    return RedirectResponse(url="/admin/users?success=toggled", status_code=302)


# ── Course Management ────────────────────────────────────

@router.get("/courses", response_class=HTMLResponse)
async def courses_list(request: Request, db: Session = Depends(get_db)):
    user = request.session.get("user")
    if not user or user.get("role") != "admin":
        return RedirectResponse(url="/login", status_code=302)

    courses = db.query(Course).options(
        joinedload(Course.modules).joinedload(Module.lessons)
    ).order_by(Course.created_at.desc()).all()

    # Enrollment counts
    enrollment_counts = {}
    for course in courses:
        count = db.query(Progress).filter(Progress.course_id == course.id).count()
        enrollment_counts[course.id] = count

    return templates.TemplateResponse("admin/courses.html", {
        "request": request,
        "user": user,
        "courses": courses,
        "enrollment_counts": enrollment_counts
    })


@router.get("/course/new", response_class=HTMLResponse)
async def new_course_page(request: Request, db: Session = Depends(get_db)):
    user = request.session.get("user")
    if not user or user.get("role") != "admin":
        return RedirectResponse(url="/login", status_code=302)

    categories = db.query(Category).order_by(Category.name).all()
    return templates.TemplateResponse("admin/course_editor.html", {
        "request": request,
        "user": user,
        "course": None,
        "categories": categories
    })


@router.get("/course/{course_id}/edit", response_class=HTMLResponse)
async def edit_course_page(request: Request, course_id: int, db: Session = Depends(get_db)):
    user = request.session.get("user")
    if not user or user.get("role") != "admin":
        return RedirectResponse(url="/login", status_code=302)

    course = db.query(Course).options(
        joinedload(Course.modules).joinedload(Module.lessons),
        joinedload(Course.modules).joinedload(Module.quiz).joinedload(Quiz.questions).joinedload(Question.answers)
    ).filter(Course.id == course_id).first()

    if not course:
        raise HTTPException(status_code=404)

    categories = db.query(Category).order_by(Category.name).all()
    return templates.TemplateResponse("admin/course_editor.html", {
        "request": request,
        "user": user,
        "course": course,
        "categories": categories
    })


@router.post("/course/save")
async def save_course(
    request: Request,
    title: str = Form(...),
    description: str = Form(""),
    category: str = Form(...),
    status: str = Form("draft"),
    duration_minutes: int = Form(0),
    accent_color: str = Form(""),
    cover_image_url: str = Form(""),
    course_id: int = Form(None),
    db: Session = Depends(get_db)
):
    user = request.session.get("user")
    if not user or user.get("role") != "admin":
        return RedirectResponse(url="/login", status_code=302)

    # Resolve category_id from form value
    category_id = None
    if category:
        try:
            category_id = int(category)
        except ValueError:
            cat_obj = db.query(Category).filter(Category.name == category).first()
            category_id = cat_obj.id if cat_obj else None

    if course_id:
        course = db.query(Course).filter(Course.id == course_id).first()
        if not course:
            raise HTTPException(status_code=404)
        course.title = title
        course.description = description
        course.category_id = category_id
        course.status = CourseStatus(status)
        course.duration_minutes = duration_minutes
        course.accent_color = accent_color
        course.cover_image_url = cover_image_url
    else:
        course = Course(
            title=title,
            description=description,
            category_id=category_id,
            status=CourseStatus(status),
            duration_minutes=duration_minutes,
            accent_color=accent_color,
            cover_image_url=cover_image_url
        )
        db.add(course)

    db.commit()
    return RedirectResponse(url=f"/admin/course/{course.id}/edit", status_code=302)


@router.post("/course/{course_id}/delete")
async def delete_course(request: Request, course_id: int, db: Session = Depends(get_db)):
    user = request.session.get("user")
    if not user or user.get("role") != "admin":
        return RedirectResponse(url="/login", status_code=302)

    course = db.query(Course).filter(Course.id == course_id).first()
    if course:
        db.delete(course)
        db.commit()

    return RedirectResponse(url="/admin/courses?success=deleted", status_code=302)


@router.post("/course/{course_id}/toggle-status")
async def toggle_course_status(request: Request, course_id: int, db: Session = Depends(get_db)):
    user = request.session.get("user")
    if not user or user.get("role") != "admin":
        return RedirectResponse(url="/login", status_code=302)

    course = db.query(Course).filter(Course.id == course_id).first()
    if course:
        if course.status == CourseStatus.DRAFT:
            course.status = CourseStatus.PUBLISHED
        else:
            course.status = CourseStatus.DRAFT
        db.commit()

    return RedirectResponse(url="/admin/courses?success=status_changed", status_code=302)


# ── Module Management ────────────────────────────────────

@router.post("/course/{course_id}/module/add")
async def add_module(
    request: Request,
    course_id: int,
    title: str = Form(...),
    description: str = Form(""),
    db: Session = Depends(get_db)
):
    user = request.session.get("user")
    if not user or user.get("role") != "admin":
        return RedirectResponse(url="/login", status_code=302)

    # Get max order
    max_order = db.query(func.max(Module.order)).filter(Module.course_id == course_id).scalar() or 0

    module = Module(
        course_id=course_id,
        title=title,
        description=description,
        order=max_order + 1
    )
    db.add(module)
    db.commit()

    return RedirectResponse(url=f"/admin/course/{course_id}/edit", status_code=302)


@router.post("/module/{module_id}/update")
async def update_module(
    request: Request,
    module_id: int,
    title: str = Form(...),
    description: str = Form(""),
    db: Session = Depends(get_db)
):
    user = request.session.get("user")
    if not user or user.get("role") != "admin":
        return RedirectResponse(url="/login", status_code=302)

    module = db.query(Module).filter(Module.id == module_id).first()
    if not module:
        raise HTTPException(status_code=404)

    module.title = title
    module.description = description
    db.commit()

    return RedirectResponse(url=f"/admin/course/{module.course_id}/edit", status_code=302)


@router.post("/module/{module_id}/delete")
async def delete_module(request: Request, module_id: int, db: Session = Depends(get_db)):
    user = request.session.get("user")
    if not user or user.get("role") != "admin":
        return RedirectResponse(url="/login", status_code=302)

    module = db.query(Module).filter(Module.id == module_id).first()
    if not module:
        raise HTTPException(status_code=404)

    course_id = module.course_id
    db.delete(module)
    db.commit()

    return RedirectResponse(url=f"/admin/course/{course_id}/edit", status_code=302)


# ── Lesson Management ────────────────────────────────────

@router.post("/module/{module_id}/lesson/add")
async def add_lesson(
    request: Request,
    module_id: int,
    title: str = Form(...),
    content: str = Form(""),
    media_type: str = Form(""),
    media_url: str = Form(""),
    db: Session = Depends(get_db)
):
    user = request.session.get("user")
    if not user or user.get("role") != "admin":
        return RedirectResponse(url="/login", status_code=302)

    module = db.query(Module).filter(Module.id == module_id).first()
    if not module:
        raise HTTPException(status_code=404)

    max_order = db.query(func.max(Lesson.order)).filter(Lesson.module_id == module_id).scalar() or 0

    lesson = Lesson(
        module_id=module_id,
        title=title,
        content=content,
        media_type=media_type if media_type else None,
        media_url=media_url if media_url else None,
        order=max_order + 1
    )
    db.add(lesson)
    db.commit()

    return RedirectResponse(url=f"/admin/course/{module.course_id}/edit", status_code=302)


@router.post("/lesson/{lesson_id}/update")
async def update_lesson(
    request: Request,
    lesson_id: int,
    db: Session = Depends(get_db)
):
    user = request.session.get("user")
    if not user or user.get("role") != "admin":
        return RedirectResponse(url="/login", status_code=302)

    form_data = await request.form()
    lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if not lesson:
        raise HTTPException(status_code=404)

    lesson.title = form_data.get("title", lesson.title)
    lesson.content = form_data.get("content", lesson.content)
    lesson.media_type = form_data.get("media_type", "") or None
    lesson.media_url = form_data.get("media_url", "") or None
    db.commit()

    module = db.query(Module).filter(Module.id == lesson.module_id).first()
    return RedirectResponse(url=f"/admin/course/{module.course_id}/edit", status_code=302)


@router.post("/lesson/{lesson_id}/delete")
async def delete_lesson(request: Request, lesson_id: int, db: Session = Depends(get_db)):
    user = request.session.get("user")
    if not user or user.get("role") != "admin":
        return RedirectResponse(url="/login", status_code=302)

    lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if not lesson:
        raise HTTPException(status_code=404)

    module = db.query(Module).filter(Module.id == lesson.module_id).first()
    course_id = module.course_id
    db.delete(lesson)
    db.commit()

    return RedirectResponse(url=f"/admin/course/{course_id}/edit", status_code=302)


# ── Quiz Management ──────────────────────────────────────

@router.get("/module/{module_id}/quiz/edit", response_class=HTMLResponse)
async def edit_quiz(request: Request, module_id: int, db: Session = Depends(get_db)):
    user = request.session.get("user")
    if not user or user.get("role") != "admin":
        return RedirectResponse(url="/login", status_code=302)

    module = db.query(Module).options(
        joinedload(Module.quiz).joinedload(Quiz.questions).joinedload(Question.answers)
    ).filter(Module.id == module_id).first()

    if not module:
        raise HTTPException(status_code=404)

    course = db.query(Course).filter(Course.id == module.course_id).first()

    return templates.TemplateResponse("admin/quiz_editor.html", {
        "request": request,
        "user": user,
        "module": module,
        "course": course,
        "quiz": module.quiz
    })


@router.post("/module/{module_id}/quiz/save")
async def save_quiz(request: Request, module_id: int, db: Session = Depends(get_db)):
    user = request.session.get("user")
    if not user or user.get("role") != "admin":
        return RedirectResponse(url="/login", status_code=302)

    form_data = await request.form()
    module = db.query(Module).filter(Module.id == module_id).first()
    if not module:
        raise HTTPException(status_code=404)

    # Get or create quiz
    quiz = db.query(Quiz).filter(Quiz.module_id == module_id).first()
    quiz_title = form_data.get("quiz_title", f"Quiz — {module.title}")
    passing_score = float(form_data.get("passing_score", 70))

    if not quiz:
        quiz = Quiz(module_id=module_id, title=quiz_title, passing_score=passing_score)
        db.add(quiz)
        db.flush()
    else:
        quiz.title = quiz_title
        quiz.passing_score = passing_score
        # Delete existing questions
        db.query(Answer).filter(
            Answer.question_id.in_(
                db.query(Question.id).filter(Question.quiz_id == quiz.id)
            )
        ).delete(synchronize_session=False)
        db.query(Question).filter(Question.quiz_id == quiz.id).delete()

    # Parse questions from form
    question_idx = 0
    while True:
        q_text = form_data.get(f"question_{question_idx}_text")
        if not q_text:
            break

        q_type = form_data.get(f"question_{question_idx}_type", "mcq")
        q_explanation = form_data.get(f"question_{question_idx}_explanation", "")

        question = Question(
            quiz_id=quiz.id,
            text=q_text,
            question_type=q_type,
            explanation=q_explanation,
            order=question_idx
        )
        db.add(question)
        db.flush()

        # Parse answers
        answer_idx = 0
        while True:
            a_text = form_data.get(f"question_{question_idx}_answer_{answer_idx}")
            if not a_text:
                break

            correct_val = form_data.get(f"question_{question_idx}_correct")
            is_correct = str(answer_idx) == str(correct_val)

            answer = Answer(
                question_id=question.id,
                text=a_text,
                is_correct=is_correct
            )
            db.add(answer)
            answer_idx += 1

        question_idx += 1

    db.commit()
    return RedirectResponse(url=f"/admin/course/{module.course_id}/edit", status_code=302)


# ── Reports ──────────────────────────────────────────────

@router.get("/reports", response_class=HTMLResponse)
async def reports_page(request: Request, db: Session = Depends(get_db)):
    user = request.session.get("user")
    if not user or user.get("role") != "admin":
        return RedirectResponse(url="/login", status_code=302)

    # Get all learners with their progress
    learners = db.query(User).filter(User.role == UserRole.LEARNER).all()
    learner_data = []

    for learner in learners:
        progress_list = db.query(Progress).filter(Progress.user_id == learner.id).all()
        courses_data = []
        for p in progress_list:
            course = db.query(Course).filter(Course.id == p.course_id).first()
            if course:
                courses_data.append({
                    "course": course,
                    "progress": p
                })

        # Quiz attempts
        attempts = db.query(QuizAttempt).filter(QuizAttempt.user_id == learner.id).all()

        learner_data.append({
            "user": learner,
            "courses": courses_data,
            "total_courses": len(progress_list),
            "completed_courses": len([p for p in progress_list if p.is_completed]),
            "avg_progress": sum(p.completion_percentage for p in progress_list) / len(progress_list) if progress_list else 0,
            "quiz_attempts": len(attempts),
            "quiz_passed": len([a for a in attempts if a.passed])
        })

    return templates.TemplateResponse("admin/reports.html", {
        "request": request,
        "user": user,
        "learner_data": learner_data
    })


@router.get("/reports/export-csv")
async def export_csv(request: Request, db: Session = Depends(get_db)):
    user = request.session.get("user")
    if not user or user.get("role") != "admin":
        return RedirectResponse(url="/login", status_code=302)

    output = io.StringIO()
    writer = csv.writer(output, delimiter=';')
    writer.writerow([
        "Apprenant", "Email", "Formation", "Catégorie",
        "Progression (%)", "Statut", "Date début", "Date fin"
    ])

    progress_list = db.query(Progress).all()
    for p in progress_list:
        u = db.query(User).filter(User.id == p.user_id).first()
        c = db.query(Course).filter(Course.id == p.course_id).first()
        if u and c:
            writer.writerow([
                u.full_name,
                u.email,
                c.title,
                c.category.name if c.category else "",
                f"{p.completion_percentage:.0f}",
                "Terminé" if p.is_completed else "En cours",
                p.started_at.strftime("%d/%m/%Y") if p.started_at else "",
                p.completed_at.strftime("%d/%m/%Y") if p.completed_at else ""
            ])

    output.seek(0)
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode("utf-8-sig")),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=rapport_progression.csv"}
    )


# ── User Detail / Progress View ──────────────────────────

@router.get("/user/{user_id}/progress", response_class=HTMLResponse)
async def user_progress(request: Request, user_id: int, db: Session = Depends(get_db)):
    user = request.session.get("user")
    if not user or user.get("role") != "admin":
        return RedirectResponse(url="/login", status_code=302)

    target_user = db.query(User).filter(User.id == user_id).first()
    if not target_user:
        raise HTTPException(status_code=404)

    progress_list = db.query(Progress).filter(Progress.user_id == user_id).all()
    courses = {}
    for p in progress_list:
        course = db.query(Course).filter(Course.id == p.course_id).first()
        if course:
            courses[p.course_id] = course

    quiz_attempts = db.query(QuizAttempt).options(
        joinedload(QuizAttempt.quiz)
    ).filter(QuizAttempt.user_id == user_id).order_by(
        QuizAttempt.attempted_at.desc()
    ).all()

    certificates = db.query(Certificate).filter(Certificate.user_id == user_id).all()

    return templates.TemplateResponse("admin/user_progress.html", {
        "request": request,
        "user": user,
        "target_user": target_user,
        "progress_list": progress_list,
        "courses": courses,
        "quiz_attempts": quiz_attempts,
        "certificates": certificates
    })
