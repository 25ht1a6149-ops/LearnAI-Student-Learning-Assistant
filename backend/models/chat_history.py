
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from datetime import datetime

from backend.database.database import Base


class ChatHistory(Base):

    __tablename__ = "chat_history"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    chat_id = Column(
        String,
        index=True,
        nullable=False
    )

    # Associate each conversation with its owner
    # Nullable temporarily for existing database records
    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=True,
        index=True
    )

    # Feature that created this conversation (AI Teacher or Ask PDF).
    source_feature = Column(String(40), nullable=False, default="askAI", server_default="askAI")

    # Optional context such as the PDF filename used in Ask PDF.
    source_context = Column(String(255), nullable=True)

    user_message = Column(
        Text,
        nullable=False
    )

    ai_response = Column(
        Text,
        nullable=False
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow
    )
