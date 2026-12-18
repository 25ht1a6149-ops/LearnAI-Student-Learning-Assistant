
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database.database import get_db
from backend.models.chat_history import ChatHistory
from backend.models.user import User
from backend.core.dependencies import get_current_user


router = APIRouter()


# =========================================
# GET CURRENT USER CHAT HISTORY
# =========================================

@router.get("/")
def get_chat_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    try:
        chats = (
            db.query(ChatHistory)
            .filter(ChatHistory.user_id == current_user.id)
            .order_by(
                ChatHistory.created_at.desc(),
                ChatHistory.id.desc()
            )
            .all()
        )

        grouped = {}

        for chat in chats:
            item = grouped.setdefault(chat.chat_id, {
                "chat_id": chat.chat_id,
                "user_message": chat.user_message,
                "ai_response": chat.ai_response,
                "created_at": (
                    chat.created_at.isoformat()
                    if chat.created_at else None
                ),
                "message_count": 0,
                "source_feature": (
                    getattr(chat, "source_feature", "askAI") or "askAI"
                ),
                "source_context": getattr(
                    chat, "source_context", None
                ),
            })

            item["message_count"] += 1

        return {
            "status": "success",
            "total": len(grouped),
            "history": list(grouped.values())
        }

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to fetch chat history."
        )


# =========================================
# GET ONE USER-OWNED CHAT
# =========================================

@router.get("/{chat_id}")
def get_chat_by_id(
    chat_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    chats = (
        db.query(ChatHistory)
        .filter(
            ChatHistory.chat_id == chat_id,
            ChatHistory.user_id == current_user.id
        )
        .order_by(
            ChatHistory.created_at.asc(),
            ChatHistory.id.asc()
        )
        .all()
    )

    if not chats:
        raise HTTPException(
            status_code=404,
            detail="Chat history not found"
        )

    return {
        "status": "success",
        "chat_id": chat_id,
        "source_feature": (
            getattr(chats[0], "source_feature", "askAI") or "askAI"
        ),
        "source_context": getattr(
            chats[0], "source_context", None
        ),
        "history": [
            {
                "id": item.id,
                "user_message": item.user_message,
                "ai_response": item.ai_response,
                "created_at": (
                    item.created_at.isoformat()
                    if item.created_at else None
                )
            }
            for item in chats
        ]
    }


# =========================================
# DELETE ONLY USER-OWNED CHAT
# =========================================

@router.delete("/{chat_id}")
def delete_chat(
    chat_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    chats = (
        db.query(ChatHistory)
        .filter(
            ChatHistory.chat_id == chat_id,
            ChatHistory.user_id == current_user.id
        )
        .all()
    )

    if not chats:
        raise HTTPException(
            status_code=404,
            detail="Chat history not found"
        )

    try:
        for chat in chats:
            db.delete(chat)

        db.commit()

        return {
            "status": "success",
            "message": "Chat deleted successfully"
        }

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to delete chat."
        )
