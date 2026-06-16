"""
Learner routes: dashboard, catalog, course detail, lesson player, quiz, certificate.
"""
from fastapi import APIRouter, Request, Depends, HTTPException, UploadFile, File, Form
from fastapi.responses import RedirectResponse, HTMLResponse, StreamingResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session, joinedload
from datetime import datetime, timezone
import uuid
import io
import json
import os
import shutil

from database import get_db
from models.user import User
from models.course import Course, Module, Lesson, CourseStatus, Category
from models.quiz import Quiz, Question, Answer
from models.progress import Progress, QuizAttempt, Certificate

router = APIRouter(tags=["learner"])
templates = Jinja2Templates(directory="templates")


def require_learner(request: Request):
    """Check that the user is logged in as a learner."""
    user = request.session.get("user")
    if not user:
        raise HTTPException(status_code=302, headers={"Location": "/login"})
    return user


@router.get("/profile", response_class=HTMLResponse)
async def profile_page(request: Request, db: Session = Depends(get_db)):
    """Afficher la page de profil."""
    user = request.session.get("user")
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    
    db_user = db.query(User).filter(User.id == user["id"]).first()
    return templates.TemplateResponse("learner/profile.html", {
        "request": request,
        "user": user,
        "db_user": db_user
    })


@router.post("/profile")
async def update_profile(
    request: Request,
    first_name: str = Form(...),
    last_name: str = Form(...),
    avatar: UploadFile = File(None),
    db: Session = Depends(get_db)
):
    """Mettre à jour les informations du profil utilisateur."""
    user = request.session.get("user")
    if not user:
        return RedirectResponse(url="/login", status_code=302)

    db_user = db.query(User).filter(User.id == user["id"]).first()
    db_user.first_name = first_name
    db_user.last_name = last_name

    if avatar and avatar.filename:
        os.makedirs("static/uploads/avatars", exist_ok=True)
        ext = os.path.splitext(avatar.filename)[1]
        filename = f"{uuid.uuid4()}{ext}"
        filepath = os.path.join("static/uploads/avatars", filename)
        with open(filepath, "wb") as buffer:
            shutil.copyfileobj(avatar.file, buffer)
        db_user.avatar_url = f"/static/uploads/avatars/{filename}"

    db.commit()

    # Mettre à jour la session
    request.session["user"]["first_name"] = db_user.first_name
    request.session["user"]["last_name"] = db_user.last_name
    request.session["user"]["full_name"] = db_user.full_name
    request.session["user"]["initials"] = db_user.initials
    request.session["user"]["avatar_url"] = db_user.avatar_url

    return RedirectResponse(url="/learner/profile?success=updated", status_code=302)


@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request, db: Session = Depends(get_db)):
    """Learner dashboard with progress overview."""
    user = request.session.get("user")
    if not user:
        return RedirectResponse(url="/login", status_code=302)

    user_id = user["id"]

    # Get all progress records
    progress_list = db.query(Progress).filter(Progress.user_id == user_id).all()

    # Stats
    courses_in_progress = [p for p in progress_list if not p.is_completed]
    courses_completed = [p for p in progress_list if p.is_completed]

    # Overall progress
    total_progress = 0
    if progress_list:
        total_progress = sum(p.completion_percentage for p in progress_list) / len(progress_list)

    # Get course details for progress records
    course_ids = [p.course_id for p in progress_list]
    courses = {}
    if course_ids:
        for course in db.query(Course).filter(Course.id.in_(course_ids)).all():
            courses[course.id] = course

    # Recent courses (published)
    recent_courses = db.query(Course).filter(
        Course.status == CourseStatus.PUBLISHED
    ).order_by(Course.created_at.desc()).limit(3).all()

    # Certificates
    certificates = db.query(Certificate).filter(Certificate.user_id == user_id).all()
    cert_courses = {}
    if certificates:
        cert_course_ids = [c.course_id for c in certificates]
        for course in db.query(Course).filter(Course.id.in_(cert_course_ids)).all():
            cert_courses[course.id] = course

    return templates.TemplateResponse("learner/dashboard.html", {
        "request": request,
        "user": user,
        "progress_list": progress_list,
        "courses_in_progress": courses_in_progress,
        "courses_completed": courses_completed,
        "total_progress": total_progress,
        "courses": courses,
        "recent_courses": recent_courses,
        "certificates": certificates,
        "cert_courses": cert_courses
    })


@router.get("/catalog", response_class=HTMLResponse)
async def catalog(
    request: Request,
    category: str = None,
    search: str = None,
    progress: str = None,
    db: Session = Depends(get_db)
):
    """Course catalog with search, category and progress filters."""
    user = request.session.get("user")
    if not user:
        return RedirectResponse(url="/login", status_code=302)

    query = db.query(Course).filter(Course.status == CourseStatus.PUBLISHED)
    
    if category:
        query = query.join(Course.category).filter(Category.name == category)
        
    if search:
        search_filter = f"%{search}%"
        query = query.filter(
            Course.title.ilike(search_filter) | Course.description.ilike(search_filter)
        )

    # Get user's progress for each course
    progress_map = {}
    progress_list = db.query(Progress).filter(Progress.user_id == user["id"]).all()
    for p in progress_list:
        progress_map[p.course_id] = p

    courses = query.order_by(Course.created_at.desc()).all()

    # Filter courses by progress if specified
    if progress:
        if progress == "in_progress":
            courses = [c for c in courses if c.id in progress_map and not progress_map[c.id].is_completed]
        elif progress == "completed":
            courses = [c for c in courses if c.id in progress_map and progress_map[c.id].is_completed]

    return templates.TemplateResponse("learner/catalog.html", {
        "request": request,
        "user": user,
        "courses": courses,
        "progress_map": progress_map,
        "current_category": category,
        "current_search": search,
        "current_progress": progress
    })


@router.get("/course/{course_id}", response_class=HTMLResponse)
async def course_detail(request: Request, course_id: int, db: Session = Depends(get_db)):
    """Course detail with modules list."""
    user = request.session.get("user")
    if not user:
        return RedirectResponse(url="/login", status_code=302)

    course = db.query(Course).options(
        joinedload(Course.modules).joinedload(Module.lessons),
        joinedload(Course.modules).joinedload(Module.quiz)
    ).filter(Course.id == course_id, Course.status == CourseStatus.PUBLISHED).first()

    if not course:
        raise HTTPException(status_code=404, detail="Formation non trouvée")

    # Get or create progress
    progress = db.query(Progress).filter(
        Progress.user_id == user["id"],
        Progress.course_id == course_id
    ).first()

    # Get quiz attempts for this course
    quiz_attempts = {}
    if progress:
        quiz_ids = [m.quiz.id for m in course.modules if m.quiz]
        if quiz_ids:
            attempts = db.query(QuizAttempt).filter(
                QuizAttempt.user_id == user["id"],
                QuizAttempt.quiz_id.in_(quiz_ids)
            ).all()
            for a in attempts:
                if a.quiz_id not in quiz_attempts or a.passed:
                    quiz_attempts[a.quiz_id] = a

    return templates.TemplateResponse("learner/course_detail.html", {
        "request": request,
        "user": user,
        "course": course,
        "progress": progress,
        "quiz_attempts": quiz_attempts
    })


@router.get("/course/{course_id}/start")
async def start_course(request: Request, course_id: int, db: Session = Depends(get_db)):
    """Start a course — create progress record and redirect to first lesson."""
    user = request.session.get("user")
    if not user:
        return RedirectResponse(url="/login", status_code=302)

    course = db.query(Course).options(
        joinedload(Course.modules).joinedload(Module.lessons)
    ).filter(Course.id == course_id, Course.status == CourseStatus.PUBLISHED).first()

    if not course or not course.modules:
        raise HTTPException(status_code=404)

    # Get or create progress
    progress = db.query(Progress).filter(
        Progress.user_id == user["id"],
        Progress.course_id == course_id
    ).first()

    if not progress:
        first_module = course.modules[0]
        first_lesson = first_module.lessons[0] if first_module.lessons else None
        progress = Progress(
            user_id=user["id"],
            course_id=course_id,
            current_module_id=first_module.id,
            current_lesson_id=first_lesson.id if first_lesson else None
        )
        db.add(progress)
        db.commit()

    # Redirect to current lesson or first lesson
    if progress.current_lesson_id:
        return RedirectResponse(
            url=f"/learner/lesson/{progress.current_lesson_id}",
            status_code=302
        )

    first_module = course.modules[0]
    if first_module.lessons:
        return RedirectResponse(
            url=f"/learner/lesson/{first_module.lessons[0].id}",
            status_code=302
        )

    raise HTTPException(status_code=404, detail="Aucune leçon trouvée")


@router.get("/lesson/{lesson_id}", response_class=HTMLResponse)
async def lesson_player(request: Request, lesson_id: int, db: Session = Depends(get_db)):
    """Lesson player with sequential navigation."""
    user = request.session.get("user")
    if not user:
        return RedirectResponse(url="/login", status_code=302)

    lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if not lesson:
        raise HTTPException(status_code=404)

    module = db.query(Module).options(
        joinedload(Module.lessons),
        joinedload(Module.quiz)
    ).filter(Module.id == lesson.module_id).first()

    course = db.query(Course).options(
        joinedload(Course.modules).joinedload(Module.lessons)
    ).filter(Course.id == module.course_id).first()

    # Get progress
    progress = db.query(Progress).filter(
        Progress.user_id == user["id"],
        Progress.course_id == course.id
    ).first()

    if not progress:
        progress = Progress(
            user_id=user["id"],
            course_id=course.id,
            current_module_id=module.id,
            current_lesson_id=lesson.id
        )
        db.add(progress)
        db.commit()

    # Check access: ensure sequential navigation
    completed_lesson_ids = progress.get_completed_lesson_ids()

    # Build full lesson sequence
    all_lessons = []
    for m in course.modules:
        for l in m.lessons:
            all_lessons.append({"lesson": l, "module": m})

    current_idx = None
    for i, item in enumerate(all_lessons):
        if item["lesson"].id == lesson_id:
            current_idx = i
            break

    # Check if user can access this lesson (must have completed all previous)
    if current_idx is not None and current_idx > 0:
        for i in range(current_idx):
            prev_lesson = all_lessons[i]["lesson"]
            if prev_lesson.id not in completed_lesson_ids:
                # Check if the previous lesson's module quiz needs to be passed
                # For now, just check lesson completion
                pass  # Allow access but show warning

    # Determine prev/next
    prev_lesson = all_lessons[current_idx - 1]["lesson"] if current_idx and current_idx > 0 else None
    next_item = None
    if current_idx is not None and current_idx < len(all_lessons) - 1:
        next_item = all_lessons[current_idx + 1]

    # Check if this is the last lesson in the module
    module_lessons = [l for l in module.lessons]
    is_last_in_module = lesson.id == module_lessons[-1].id if module_lessons else False

    # Check quiz status for current module
    quiz_passed = False
    if module.quiz:
        attempt = db.query(QuizAttempt).filter(
            QuizAttempt.user_id == user["id"],
            QuizAttempt.quiz_id == module.quiz.id,
            QuizAttempt.passed == True
        ).first()
        quiz_passed = attempt is not None

    return templates.TemplateResponse("learner/lesson_player.html", {
        "request": request,
        "user": user,
        "lesson": lesson,
        "module": module,
        "course": course,
        "progress": progress,
        "prev_lesson": prev_lesson,
        "next_item": next_item,
        "is_last_in_module": is_last_in_module,
        "quiz_passed": quiz_passed,
        "all_lessons": all_lessons,
        "current_idx": current_idx,
        "completed_lesson_ids": completed_lesson_ids
    })


@router.post("/lesson/{lesson_id}/complete")
async def complete_lesson(request: Request, lesson_id: int, db: Session = Depends(get_db)):
    """Mark a lesson as completed."""
    user = request.session.get("user")
    if not user:
        return RedirectResponse(url="/login", status_code=302)

    lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if not lesson:
        raise HTTPException(status_code=404)

    module = db.query(Module).options(
        joinedload(Module.lessons),
        joinedload(Module.quiz)
    ).filter(Module.id == lesson.module_id).first()

    course = db.query(Course).options(
        joinedload(Course.modules).joinedload(Module.lessons)
    ).filter(Course.id == module.course_id).first()

    progress = db.query(Progress).filter(
        Progress.user_id == user["id"],
        Progress.course_id == course.id
    ).first()

    if progress:
        progress.add_completed_lesson(lesson_id)

        # Calculate completion percentage
        total_lessons = sum(len(m.lessons) for m in course.modules)
        completed = len(progress.get_completed_lesson_ids())
        if total_lessons > 0:
            progress.completion_percentage = (completed / total_lessons) * 100

        # Update current position
        progress.current_lesson_id = lesson_id
        progress.current_module_id = module.id

        db.commit()

    # Determine where to go next
    module_lessons = list(module.lessons)
    is_last_in_module = lesson.id == module_lessons[-1].id if module_lessons else False

    if is_last_in_module and module.quiz:
        return RedirectResponse(url=f"/learner/quiz/{module.quiz.id}", status_code=302)

    # Find next lesson
    all_lessons = []
    for m in course.modules:
        for l in m.lessons:
            all_lessons.append(l)

    current_idx = None
    for i, l in enumerate(all_lessons):
        if l.id == lesson_id:
            current_idx = i
            break

    if current_idx is not None and current_idx < len(all_lessons) - 1:
        next_lesson = all_lessons[current_idx + 1]
        return RedirectResponse(url=f"/learner/lesson/{next_lesson.id}", status_code=302)

    # Course complete check
    if progress and progress.completion_percentage >= 100:
        return RedirectResponse(url=f"/learner/course/{course.id}/complete", status_code=302)

    return RedirectResponse(url=f"/learner/course/{course.id}", status_code=302)


@router.get("/quiz/{quiz_id}", response_class=HTMLResponse)
async def quiz_page(request: Request, quiz_id: int, db: Session = Depends(get_db)):
    """Display quiz for a module."""
    user = request.session.get("user")
    if not user:
        return RedirectResponse(url="/login", status_code=302)

    quiz = db.query(Quiz).options(
        joinedload(Quiz.questions).joinedload(Question.answers)
    ).filter(Quiz.id == quiz_id).first()

    if not quiz:
        raise HTTPException(status_code=404)

    module = db.query(Module).filter(Module.id == quiz.module_id).first()
    course = db.query(Course).filter(Course.id == module.course_id).first()

    # Check for previous attempts
    previous_attempt = db.query(QuizAttempt).filter(
        QuizAttempt.user_id == user["id"],
        QuizAttempt.quiz_id == quiz_id
    ).order_by(QuizAttempt.attempted_at.desc()).first()

    return templates.TemplateResponse("learner/quiz.html", {
        "request": request,
        "user": user,
        "quiz": quiz,
        "module": module,
        "course": course,
        "previous_attempt": previous_attempt
    })


@router.post("/quiz/{quiz_id}/submit")
async def submit_quiz(request: Request, quiz_id: int, db: Session = Depends(get_db)):
    """Process quiz submission and show results."""
    user = request.session.get("user")
    if not user:
        return RedirectResponse(url="/login", status_code=302)

    quiz = db.query(Quiz).options(
        joinedload(Quiz.questions).joinedload(Question.answers)
    ).filter(Quiz.id == quiz_id).first()

    if not quiz:
        raise HTTPException(status_code=404)

    module = db.query(Module).options(joinedload(Module.lessons)).filter(Module.id == quiz.module_id).first()
    course = db.query(Course).options(
        joinedload(Course.modules).joinedload(Module.lessons)
    ).filter(Course.id == module.course_id).first()

    # Parse form data
    form_data = await request.form()
    user_answers = {}
    for key, value in form_data.items():
        if key.startswith("question_"):
            q_id = int(key.replace("question_", ""))
            user_answers[q_id] = int(value)

    # Grade quiz
    total_questions = len(quiz.questions)
    correct_count = 0
    results = []

    for question in quiz.questions:
        selected_answer_id = user_answers.get(question.id)
        correct_answer = next((a for a in question.answers if a.is_correct), None)
        is_correct = selected_answer_id == correct_answer.id if correct_answer and selected_answer_id else False

        if is_correct:
            correct_count += 1

        results.append({
            "question": question,
            "selected_answer_id": selected_answer_id,
            "correct_answer_id": correct_answer.id if correct_answer else None,
            "is_correct": is_correct
        })

    score = (correct_count / total_questions * 100) if total_questions > 0 else 0
    passed = score >= quiz.passing_score

    # Save attempt
    attempt = QuizAttempt(
        user_id=user["id"],
        quiz_id=quiz_id,
        score=score,
        passed=passed,
        answers_json=json.dumps(user_answers)
    )
    db.add(attempt)

    # Update progress if passed
    progress = db.query(Progress).filter(
        Progress.user_id == user["id"],
        Progress.course_id == course.id
    ).first()

    if passed and progress:
        # Mark all lessons in this module as completed
        for lesson in module.lessons:
            progress.add_completed_lesson(lesson.id)
        progress.add_completed_module(module.id)

        # Recalculate completion
        total_lessons = sum(len(m.lessons) for m in course.modules)
        completed = len(progress.get_completed_lesson_ids())
        if total_lessons > 0:
            progress.completion_percentage = (completed / total_lessons) * 100

        # Check if all modules are completed
        all_module_ids = [m.id for m in course.modules]
        completed_module_ids = progress.get_completed_module_ids()
        if all(mid in completed_module_ids for mid in all_module_ids):
            progress.is_completed = True
            progress.completed_at = datetime.now(timezone.utc)
            progress.completion_percentage = 100.0

    db.commit()

    return templates.TemplateResponse("learner/quiz_result.html", {
        "request": request,
        "user": user,
        "quiz": quiz,
        "module": module,
        "course": course,
        "results": results,
        "score": score,
        "passed": passed,
        "correct_count": correct_count,
        "total_questions": total_questions,
        "progress": progress
    })


@router.get("/course/{course_id}/complete", response_class=HTMLResponse)
async def course_complete(request: Request, course_id: int, db: Session = Depends(get_db)):
    """Course completion page with certificate."""
    user = request.session.get("user")
    if not user:
        return RedirectResponse(url="/login", status_code=302)

    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404)

    progress = db.query(Progress).filter(
        Progress.user_id == user["id"],
        Progress.course_id == course_id,
        Progress.is_completed == True
    ).first()

    if not progress:
        return RedirectResponse(url=f"/learner/course/{course_id}", status_code=302)

    # Get or create certificate
    certificate = db.query(Certificate).filter(
        Certificate.user_id == user["id"],
        Certificate.course_id == course_id
    ).first()

    if not certificate:
        certificate = Certificate(
            user_id=user["id"],
            course_id=course_id,
            certificate_uid=str(uuid.uuid4())[:12].upper()
        )
        db.add(certificate)
        db.commit()

    return templates.TemplateResponse("learner/certificate.html", {
        "request": request,
        "user": user,
        "course": course,
        "certificate": certificate,
        "progress": progress
    })


@router.get("/certificate/{cert_id}/download")
async def download_certificate(request: Request, cert_id: int, db: Session = Depends(get_db)):
    """Generate and download PDF certificate."""
    user = request.session.get("user")
    if not user:
        return RedirectResponse(url="/login", status_code=302)

    certificate = db.query(Certificate).filter(
        Certificate.id == cert_id,
        Certificate.user_id == user["id"]
    ).first()

    if not certificate:
        raise HTTPException(status_code=404)

    course = db.query(Course).filter(Course.id == certificate.course_id).first()
    db_user = db.query(User).filter(User.id == user["id"]).first()

    # Generate PDF
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.units import cm
    from reportlab.lib.colors import HexColor
    from reportlab.pdfgen import canvas

    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=landscape(A4))
    width, height = landscape(A4)

    # Background
    c.setFillColor(HexColor("#1a2e4a"))
    c.rect(0, 0, width, height, fill=True)

    # Inner border
    margin = 1.5 * cm
    c.setStrokeColor(HexColor("#27ae60"))
    c.setLineWidth(3)
    c.rect(margin, margin, width - 2 * margin, height - 2 * margin)

    # Inner white area
    inner_margin = 2.5 * cm
    c.setFillColor(HexColor("#ffffff"))
    c.rect(inner_margin, inner_margin, width - 2 * inner_margin, height - 2 * inner_margin, fill=True)

    # Title
    c.setFillColor(HexColor("#1a2e4a"))
    c.setFont("Helvetica-Bold", 36)
    c.drawCentredString(width / 2, height - 5 * cm, "CERTIFICAT DE COMPLÉTION")

    # Green line
    c.setStrokeColor(HexColor("#27ae60"))
    c.setLineWidth(2)
    c.line(width / 2 - 150, height - 5.5 * cm, width / 2 + 150, height - 5.5 * cm)

    # Body
    c.setFillColor(HexColor("#333333"))
    c.setFont("Helvetica", 14)
    c.drawCentredString(width / 2, height - 7.5 * cm, "Ce certificat atteste que")

    c.setFillColor(HexColor("#1a2e4a"))
    c.setFont("Helvetica-Bold", 28)
    c.drawCentredString(width / 2, height - 9 * cm, db_user.full_name)

    c.setFillColor(HexColor("#333333"))
    c.setFont("Helvetica", 14)
    c.drawCentredString(width / 2, height - 10.5 * cm, "a complété avec succès la formation")

    c.setFillColor(HexColor("#27ae60"))
    c.setFont("Helvetica-Bold", 22)
    c.drawCentredString(width / 2, height - 12 * cm, f"« {course.title} »")

    # Date and cert ID
    c.setFillColor(HexColor("#666666"))
    c.setFont("Helvetica", 11)
    issued_date = certificate.issued_at.strftime("%d/%m/%Y") if certificate.issued_at else "N/A"
    c.drawCentredString(width / 2, height - 14 * cm, f"Délivré le {issued_date}")
    c.drawCentredString(width / 2, height - 14.8 * cm, f"Référence : {certificate.certificate_uid}")

    # Footer
    c.setFillColor(HexColor("#999999"))
    c.setFont("Helvetica", 9)
    c.drawCentredString(width / 2, 2 * cm, "Plateforme E-Learning Interne — Document généré automatiquement")

    c.save()
    buffer.seek(0)

    filename = f"certificat_{course.title.replace(' ', '_')[:30]}_{db_user.last_name}.pdf"
    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )
