from fastapi import Header, HTTPException, status

from .services.firebase_auth import get_user


def current_user(authorization: str | None = Header(default=None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication is required.")
    user = get_user(authorization.removeprefix("Bearer ").strip())
    if not user["email_verified"]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Please confirm your email before continuing.")
    return user
