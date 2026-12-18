
import os
from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash


# =====================================
# PASSWORD HASHING
# =====================================

password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(
    plain_password: str,
    hashed_password: str
) -> bool:
    try:
        return password_hash.verify(
            plain_password,
            hashed_password
        )
    except (ValueError, TypeError):
        return False


# =====================================
# JWT CONFIGURATION
# =====================================

SECRET_KEY = os.getenv("JWT_SECRET_KEY")

if not SECRET_KEY or len(SECRET_KEY) < 32:
    raise RuntimeError(
        "JWT_SECRET_KEY is missing or too short. "
        "Set a secure key of at least 32 characters in .env"
    )

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60


# =====================================
# CREATE ACCESS TOKEN
# =====================================

def create_access_token(data: dict) -> str:

    to_encode = data.copy()

    now = datetime.now(timezone.utc)

    expire = now + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    to_encode.update({
        "iat": now,
        "exp": expire
    })

    return jwt.encode(
        to_encode,
        SECRET_KEY,
        algorithm=ALGORITHM
    )


# =====================================
# VERIFY ACCESS TOKEN
# =====================================

def decode_access_token(token: str):

    try:
        return jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            options={
                "require": ["exp", "sub"]
            }
        )

    except jwt.InvalidTokenError:
        return None
