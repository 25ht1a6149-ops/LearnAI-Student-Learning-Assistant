
from datetime import datetime, timedelta, timezone
import jwt

from backend.core.security import SECRET_KEY, ALGORITHM

# Create an already expired token directly
now = datetime.now(timezone.utc)

expired_payload = {
    "sub": "1",
    "iat": now - timedelta(hours=2),
    "exp": now - timedelta(minutes=5)
}

expired_token = jwt.encode(
    expired_payload,
    SECRET_KEY,
    algorithm=ALGORITHM
)

print("Expired token created successfully!")
print("Use this token only for testing:")
print(expired_token)
