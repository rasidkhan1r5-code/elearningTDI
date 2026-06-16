"""
Database connection and initialization for SQLite via SQLAlchemy.
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

DATABASE_URL = "sqlite:///./elearning.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    """Dependency that provides a database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Create all tables in the database."""
    from models.user import User  # noqa: F401
    from models.course import Course, Module, Lesson, Category  # noqa: F401
    from models.quiz import Quiz, Question, Answer  # noqa: F401
    from models.progress import Progress, QuizAttempt, Certificate  # noqa: F401
    from models.chat import ChatMessage, Feedback, SharedDocument  # noqa: F401
    Base.metadata.create_all(bind=engine)
