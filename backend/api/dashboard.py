from pathlib import Path
from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from backend.core.dependencies import get_current_user
from backend.database.database import get_db
from backend.models.user import User
from backend.models.chat_history import ChatHistory
from backend.models.quiz_attempt import QuizAttempt
from backend.models.study_plan import StudyPlan
from backend.models.study_note import StudyNote
from backend.api.documents import UPLOAD_DIR, _user_file_prefix

router = APIRouter()

@router.get("/summary")
def dashboard_summary(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    prefix = _user_file_prefix(current_user.id)
    documents = [p for p in UPLOAD_DIR.glob(f"{prefix}*.pdf") if p.is_file()]
    activity = []
    for path in documents:
        activity.append({"type": "PDF uploaded", "label": path.name.split("_", 2)[-1], "timestamp": datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc).isoformat()})
    for row in db.query(ChatHistory).filter(ChatHistory.user_id == current_user.id).order_by(ChatHistory.created_at.desc()).limit(5):
        activity.append({"type": "AI Teacher chat", "label": row.user_message[:100], "timestamp": row.created_at.isoformat() if row.created_at else ""})
    for row in db.query(QuizAttempt).filter(QuizAttempt.user_id == current_user.id).order_by(QuizAttempt.created_at.desc()).limit(5):
        activity.append({"type": "Quiz attempt", "label": row.filename, "timestamp": row.created_at.isoformat() if row.created_at else ""})
    for row in db.query(StudyPlan).filter(StudyPlan.user_id == current_user.id).order_by(StudyPlan.created_at.desc()).limit(3):
        activity.append({"type": "Study plan created", "label": row.subject, "timestamp": row.created_at.isoformat() if row.created_at else ""})
    for row in db.query(StudyNote).filter(StudyNote.user_id == current_user.id).order_by(StudyNote.created_at.desc()).limit(3):
        activity.append({"type": "Study notes generated", "label": row.filename, "timestamp": row.created_at.isoformat() if row.created_at else ""})
    activity.sort(key=lambda item: item["timestamp"], reverse=True)
    return {"status": "success", "document_count": len(documents), "recent_activity": activity[:10]}
