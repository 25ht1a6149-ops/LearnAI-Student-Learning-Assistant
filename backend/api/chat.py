
from fastapi import APIRouter, HTTPException, Depends, Request, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from uuid import uuid4
import json

from backend.core.teacher_mode import generate_teacher_response
from backend.database.database import get_db
from backend.models.chat_history import ChatHistory
from backend.models.user import User
from backend.core.dependencies import get_current_user
from backend.core.rate_limit import limiter


router = APIRouter()

router = APIRouter()


# =========================================
# REQUEST MODEL
# =========================================

class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    chat_id: str | None = Field(default=None, max_length=80)
    source_feature: str = "askAI"
    source_context: str | None = Field(default=None, max_length=255)


# =========================================
# ASK AI TEACHER
# =========================================

@router.post("/ask")
@limiter.limit("10/minute")
def ask_teacher(
    request: Request,
    data: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    question = data.question.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Please enter a valid question."
        )

    try:
        chat_id = data.chat_id or str(uuid4())
        source_feature = data.source_feature if data.source_feature in {"askAI", "pdfAsk"} else "askAI"
        prior = db.query(ChatHistory).filter(
            ChatHistory.chat_id == chat_id,
            ChatHistory.user_id == current_user.id,
        ).order_by(ChatHistory.created_at.asc(), ChatHistory.id.asc()).limit(12).all()
        conversation = []
        for item in prior:
            conversation.append({"role": "user", "content": item.user_message})
            try:
                old_answer = json.loads(item.ai_response)
                old_answer = old_answer.get("answer", item.ai_response) if isinstance(old_answer, dict) else item.ai_response
            except (json.JSONDecodeError, TypeError):
                old_answer = item.ai_response
            conversation.append({"role": "assistant", "content": str(old_answer)})
        ai_response = generate_teacher_response(question, conversation=conversation)

        if ai_response is None:
            raise HTTPException(
                status_code=500,
                detail="AI teacher could not generate a response."
            )

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="AI teacher service is temporarily unavailable."
        )

    if isinstance(ai_response, str):
        response_text = ai_response
    else:
        response_text = json.dumps(
            ai_response,
            ensure_ascii=False,
            default=str
        )

    try:
        new_chat = ChatHistory(
            chat_id=chat_id,
            user_id=current_user.id,
            user_message=question,
            ai_response=response_text,
            source_feature=source_feature,
            source_context=(data.source_context or None)
        )

        db.add(new_chat)
        db.commit()
        db.refresh(new_chat)

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to save chat history."
        )

    if isinstance(ai_response, dict):
        return {**ai_response, "chat_id": chat_id}
    return {"answer": response_text, "chat_id": chat_id}
