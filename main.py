"""
E-Learning Platform - Main entry point
Starts FastAPI with all routes, static files, and template configuration.
Run with: python main.py
"""
import os
import sys
import io
import uvicorn
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware

from database import init_db, engine

# Fix Windows console encoding
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize database and seed demo data on first run."""
    init_db()
    from sqlalchemy.orm import Session
    from models.user import User
    db = Session(bind=engine)
    try:
        user_count = db.query(User).count()
        if user_count == 0:
            print("[SEED] First run detected - seeding demo data...")
            from seed_data import seed_demo_data
            seed_demo_data(db)
            print("[SEED] Demo data loaded successfully!")
        else:
            print(f"[DB] Database ready ({user_count} users found)")
    finally:
        db.close()
    yield


# Create app
app = FastAPI(title="E-Learning Platform", version="1.0.0", lifespan=lifespan)

# Session middleware for auth
app.add_middleware(SessionMiddleware, secret_key="elearning-secret-key-change-in-prod-2024")

# Ensure directories exist
os.makedirs("static/uploads", exist_ok=True)
os.makedirs("static/certificates", exist_ok=True)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Templates
templates = Jinja2Templates(directory="templates")

# Import and include routers
from routes.auth import router as auth_router
from routes.learner import router as learner_router
from routes.admin import router as admin_router
from routes.api import router as api_router
from routes.chat import router as chat_router

app.include_router(auth_router)
app.include_router(learner_router, prefix="/learner")
app.include_router(admin_router, prefix="/admin")
app.include_router(api_router, prefix="/api")
app.include_router(chat_router)


@app.get("/")
async def root(request: Request):
    """Redirect to login or dashboard based on session."""
    user = request.session.get("user")
    if user:
        if user.get("role") == "admin":
            return RedirectResponse(url="/admin/dashboard", status_code=302)
        else:
            return RedirectResponse(url="/learner/dashboard", status_code=302)
    return RedirectResponse(url="/login", status_code=302)


if __name__ == "__main__":
    print("[START] E-Learning Platform on http://localhost:8000")
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
