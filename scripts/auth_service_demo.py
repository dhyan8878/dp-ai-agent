
import uuid

from dp_ai_agent.database.connection import SessionLocal
from dp_ai_agent.auth.service import (
    register_user,
    authenticate_user,
)


def main():

    db = SessionLocal()

    try:
        email = f"auth_{uuid.uuid4().hex[:8]}@example.com"
        password = "TestPassword123!"

        # 1. Register user
        user = register_user(
            db=db,
            email=email,
            password=password,
            display_name="Authentication Test",
        )

        print("User registered:", user.id)
        print("Email:", user.email)

        # 2. Authenticate with correct password
        authenticated = authenticate_user(
            db=db,
            email=email,
            password=password,
        )

        print("Correct login:", authenticated is not None)

        # 3. Authenticate with incorrect password
        rejected = authenticate_user(
            db=db,
            email=email,
            password="WrongPassword123!",
        )

        print("Incorrect login rejected:", rejected is None)

        # 4. Test duplicate registration
        try:
            register_user(
                db=db,
                email=email,
                password=password,
            )
        except ValueError as exc:
            print("Duplicate registration rejected:", str(exc))

    finally:
        db.rollback()
        db.close()


if __name__ == "__main__":
    main()
