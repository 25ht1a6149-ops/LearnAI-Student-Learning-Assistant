
import os

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from backend.database.database import get_db
from backend.models.user import User
from backend.core.security import (
    hash_password,
    verify_password,
    create_access_token
)
from backend.core.dependencies import get_current_user
from backend.core.rate_limit import limiter


router = APIRouter()


# =========================================
# REQUEST MODELS
# =========================================

class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class GoogleLoginRequest(BaseModel):
    credential: str = Field(min_length=20, max_length=10000)


# =========================================
# REGISTER
# =========================================

@router.post("/register", status_code=status.HTTP_201_CREATED)
@limiter.limit("5/minute")
def register_user(
    request: Request,
    data: RegisterRequest,
    db: Session = Depends(get_db)
):
    email = str(data.email).lower().strip()

    existing_user = (
        db.query(User)
        .filter(User.email == email)
        .first()
    )

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered."
        )

    new_user = User(
        name=data.name.strip(),
        email=email,
        hashed_password=hash_password(data.password)
    )

    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Registration failed."
        )

    return {
        "status": "success",
        "message": "Registration successful.",
        "user": {
            "id": new_user.id,
            "name": new_user.name,
            "email": new_user.email
        }
    }


# =========================================
# LOGIN
# =========================================

@router.post("/login")
@limiter.limit("5/minute")
def login_user(
    request: Request,
    data: LoginRequest,
    db: Session = Depends(get_db)
):
    email = str(data.email).lower().strip()

    user = (
        db.query(User)
        .filter(User.email == email)
        .first()
    )

    if not user or not verify_password(
        data.password,
        user.hashed_password
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password."
        )

    access_token = create_access_token(
        {"sub": str(user.id)}
    )

    return {
        "status": "success",
        "message": "Login successful.",
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email
        }
    }


# =========================================
# GOOGLE LOGIN
# =========================================

@router.post("/google")
@limiter.limit("10/minute")
def google_login(
    request: Request,
    data: GoogleLoginRequest,
    db: Session = Depends(get_db)
):
    try:
        from google.oauth2 import id_token
        from google.auth.transport import requests

        google_client_id = os.getenv("GOOGLE_CLIENT_ID")

        if not google_client_id:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Google Client ID is not configured."
            )

        # Verify Google ID token with 5-second clock tolerance.
        google_user = id_token.verify_oauth2_token(
            data.credential,
            requests.Request(),
            google_client_id,
            clock_skew_in_seconds=5
        )

        email = google_user.get("email")
        name = google_user.get("name", "Google User")
        email_verified = google_user.get("email_verified", False)

        if not email or not email_verified:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Google email is not verified."
            )

        email = email.lower().strip()

        user = (
            db.query(User)
            .filter(User.email == email)
            .first()
        )

        if not user:
            user = User(
                name=name,
                email=email,
                hashed_password=hash_password(
                    os.urandom(32).hex()
                )
            )

            db.add(user)
            db.commit()
            db.refresh(user)

        access_token = create_access_token(
            {"sub": str(user.id)}
        )

        return {
            "status": "success",
            "message": "Google login successful.",
            "access_token": access_token,
            "token_type": "bearer",
            "user": {
                "id": user.id,
                "name": user.name,
                "email": user.email
            }
        }

    except HTTPException:
        raise

    except Exception as exc:
        print("GOOGLE LOGIN ERROR:", str(exc))

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google authentication failed."
        )


# =========================================
# GET CURRENT USER
# =========================================

@router.get("/me")
def get_me(
    current_user: User = Depends(get_current_user)
):
    return {
        "status": "success",
        "user": {
            "id": current_user.id,
            "name": current_user.name,
            "email": current_user.email
        }
    }


# =========================================
# LOGOUT
# =========================================

@router.post("/logout")
def logout_user(
    current_user: User = Depends(get_current_user)
):
    return {
        "status": "success",
        "message": "Logout successful."
    }
