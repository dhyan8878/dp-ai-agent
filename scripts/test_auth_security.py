
from uuid import uuid4

from dp_ai_agent.auth.security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token,
)


def main():

    # 1. Test password hashing
    password = "TestPassword123!"

    hashed = hash_password(password)

    print("Password hashed:", hashed != password)

    # 2. Test correct password
    valid = verify_password(password, hashed)

    print("Correct password verified:", valid)

    # 3. Test incorrect password
    invalid = verify_password("WrongPassword", hashed)

    print("Wrong password rejected:", not invalid)

    # 4. Generate JWT
    user_id = uuid4()

    token = create_access_token(user_id)

    print("JWT generated:", bool(token))

    # 5. Decode JWT
    decoded_user_id = decode_access_token(token)

    print("JWT user ID matches:", decoded_user_id == user_id)

    # 6. Test invalid JWT
    try:
        decode_access_token("invalid.token.value")
    except ValueError:
        print("Invalid JWT rejected: True")


if __name__ == "__main__":
    main()
