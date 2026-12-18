from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from backend.database.database import Base

class StudyPlan(Base):
    __tablename__ = "study_plans"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    subject = Column(String(160), nullable=False)
    start_date = Column(String(10), nullable=False)
    exam_date = Column(String(10), nullable=False)
    hours_per_day = Column(String(20), nullable=False)
    topics_json = Column(Text, nullable=False)
    timetable_json = Column(Text, nullable=False)
    study_plan = Column(Text, nullable=False)
    statuses_json = Column(Text, nullable=False, default="{}")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
