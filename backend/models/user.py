
from sqlalchemy import Column, Integer, String, DateTime
from datetime import datetime

from backend.database.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)

    name = Column(String(100), nullable=False)

    email = Column(
        String(255),
        unique=True,
        index=True,
        nullable=False
    )

    hashed_password = Column(String(255), nullable=False)

    phone = Column(String(40), nullable=True)
    college = Column(String(160), nullable=True)
    course = Column(String(120), nullable=True)
    bio = Column(String, nullable=True)

    created_at = Column(
        DateTime,
        default=datetime.utcnow
    )
