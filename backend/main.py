
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware

from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

# Rate Limiting
from backend.core.rate_limit import limiter

# API Routers
from backend.api.auth import router as auth_router
from backend.api.chat import router as chat_router
from backend.api.documents import router as documents_router
from backend.api.quiz import router as quiz_router
from backend.api.planner import router as planner_router
from backend.api.history import router as history_router
from backend.api.profile import router as profile_router
from backend.api.dashboard import router as dashboard_router

# Database
from backend.database.database import create_tables

# Database Models
from backend.models.user import User
from backend.models.chat_history import ChatHistory
from backend.models.quiz_attempt import QuizAttempt


# =========================================
# FASTAPI APPLICATION
# =========================================

app = FastAPI(
    title="AI Student Learning Assistant",
    description="An AI-powered learning assistant for students.",
    version="1.0.0"
)


# =========================================
# CORS CONFIGURATION
# =========================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://learnai-student-learning-assistant.onrender.com"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =========================================
# RATE LIMITING CONFIGURATION
# =========================================

app.state.limiter = limiter

app.add_exception_handler(
    RateLimitExceeded,
    _rate_limit_exceeded_handler
)


# =========================================
# SECURITY HEADERS
# =========================================

@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)

    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = (
        "camera=(), microphone=(), geolocation=()"
    )

    return response


# =========================================
# DATABASE INITIALIZATION
# =========================================

@app.on_event("startup")
def startup_event():
    create_tables()
    print("Database tables initialized successfully.")


# =========================================
# AUTHENTICATION API
# =========================================

app.include_router(
    auth_router,
    prefix="/auth",
    tags=["Authentication"]
)


# =========================================
# AI CHAT API
# =========================================

app.include_router(
    chat_router,
    prefix="/chat",
    tags=["AI Teacher"]
)


# =========================================
# PDF DOCUMENT API
# =========================================

app.include_router(
    documents_router,
    prefix="/documents",
    tags=["PDF Upload"]
)


# =========================================
# QUIZ API
# =========================================

app.include_router(
    quiz_router,
    prefix="/quiz",
    tags=["Quiz"]
)


# =========================================
# STUDY PLANNER API
# =========================================

app.include_router(
    planner_router,
    prefix="/planner",
    tags=["Study Planner"]
)


# =========================================
# CHAT HISTORY API
# =========================================

app.include_router(
    history_router,
    prefix="/history",
    tags=["Chat History"]
)


# =========================================
# STUDENT PROFILE API
# =========================================

app.include_router(
    profile_router,
    prefix="/profile",
    tags=["Student Profile"]
)


# =========================================
# DASHBOARD API
# =========================================

app.include_router(
    dashboard_router,
    prefix="/dashboard",
    tags=["Dashboard"]
)


# =========================================
# FRONTEND CONFIGURATION
# =========================================

FRONTEND_DIR = PROJECT_ROOT / "frontend"


# =========================================
# HOME PAGE
# =========================================

@app.get("/")
def home():
    index_file = FRONTEND_DIR / "index.html"

    if not index_file.exists():
        return {
            "status": "error",
            "message": "Frontend index.html not found."
        }

    return FileResponse(index_file)


# =========================================
# HEALTH CHECK
# =========================================

@app.get("/health", tags=["System"])
def health_check(request: Request):
    return {
        "status": "healthy",
        "database": "connected"
    }
