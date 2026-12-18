from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from backend.core.dependencies import get_current_user
from backend.database.database import get_db
from backend.models.user import User

router = APIRouter()

class ProfileUpdate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    phone: str = Field(default="", max_length=40)
    college: str = Field(default="", max_length=160)
    course: str = Field(default="", max_length=120)
    bio: str = Field(default="", max_length=1000)


def serialize(user: User):
    return {"id": user.id, "name": user.name, "email": user.email,
            "phone": user.phone or "", "college": user.college or "",
            "course": user.course or "", "bio": user.bio or ""}

@router.get("/me")
def get_profile(current_user: User = Depends(get_current_user)):
    return {"status": "success", "profile": serialize(current_user)}

@router.put("/me")
def update_profile(data: ProfileUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    current_user.name = data.name.strip()
    current_user.phone = data.phone.strip()
    current_user.college = data.college.strip()
    current_user.course = data.course.strip()
    current_user.bio = data.bio.strip()
    db.commit()
    db.refresh(current_user)
    return {"status": "success", "message": "Profile updated successfully.", "profile": serialize(current_user)}
