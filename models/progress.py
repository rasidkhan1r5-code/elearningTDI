"""
Progress tracking, quiz attempts, and certificate models.
"""
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime, timezone

from database import Base


class Progress(Base):
    __tablename__ = "progress"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    course_id = Column(Integer, ForeignKey("courses.id", ondelete="CASCADE"), nullable=False)
    current_module_id = Column(Integer, ForeignKey("modules.id", ondelete="SET NULL"), nullable=True)
    current_lesson_id = Column(Integer, ForeignKey("lessons.id", ondelete="SET NULL"), nullable=True)
    completed_lessons = Column(Text, default="")  # Comma-separated lesson IDs
    completed_modules = Column(Text, default="")  # Comma-separated module IDs
    is_completed = Column(Boolean, default=False)
    completion_percentage = Column(Float, default=0.0)
    started_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    completed_at = Column(DateTime, nullable=True)

    # Relationships
    user = relationship("User", back_populates="progress")
    course = relationship("Course", back_populates="progress")

    def get_completed_lesson_ids(self):
        if not self.completed_lessons:
            return []
        return [int(x) for x in self.completed_lessons.split(",") if x.strip()]

    def add_completed_lesson(self, lesson_id):
        ids = self.get_completed_lesson_ids()
        if lesson_id not in ids:
            ids.append(lesson_id)
            self.completed_lessons = ",".join(str(x) for x in ids)

    def get_completed_module_ids(self):
        if not self.completed_modules:
            return []
        return [int(x) for x in self.completed_modules.split(",") if x.strip()]

    def add_completed_module(self, module_id):
        ids = self.get_completed_module_ids()
        if module_id not in ids:
            ids.append(module_id)
            self.completed_modules = ",".join(str(x) for x in ids)


class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    quiz_id = Column(Integer, ForeignKey("quizzes.id", ondelete="CASCADE"), nullable=False)
    score = Column(Float, nullable=False)
    passed = Column(Boolean, nullable=False)
    answers_json = Column(Text, nullable=True)  # JSON of user's answers
    attempted_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    user = relationship("User", back_populates="quiz_attempts")
    quiz = relationship("Quiz")


class Certificate(Base):
    __tablename__ = "certificates"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    course_id = Column(Integer, ForeignKey("courses.id", ondelete="CASCADE"), nullable=False)
    certificate_uid = Column(String(100), unique=True, nullable=False)
    issued_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    user = relationship("User", back_populates="certificates")
    course = relationship("Course", back_populates="certificates")
