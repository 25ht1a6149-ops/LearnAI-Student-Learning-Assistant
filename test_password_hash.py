from getpass import getpass

from backend.database.database import SessionLocal
from backend.models.user import User
from backend.core.security import verify_password

db = SessionLocal()

try:
    email = input("Registered email: ").strip().lower()
    password = getpass("Enter your password: ")

    user = db.query(User).filter(
        User.email == email
    ).first()

    if not user:
        print("User not found.")
    else:
        is_hashed = user.hashed_password != password
        is_valid = verify_password(
            password,
            user.hashed_password
        )

        print("\nPassword hashing test:")
        print("Password stored as hash:", is_hashed)
        print("Password verification:", is_valid)

finally:
    db.close()