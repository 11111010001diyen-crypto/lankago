from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from psycopg2.errors import UniqueViolation

from ..database import execute_returning, fetch_one
from ..dependencies import current_user
from ..schemas import ForgotPasswordRequest, LoginRequest, RegisterRequest
from ..services.firebase_auth import delete_account, get_user, send_reset_email, send_verification_email, sign_in, sign_up

router = APIRouter(prefix="/api/auth", tags=["auth"])


TERMS_VERSION = "2026-10-15"


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest):
    if not payload.accepted_terms:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Please agree to the Terms of Use and Privacy Policy to create an account.")
    email = payload.email.strip().lower()
    if fetch_one("select 1 from public.profiles where phone = %s", (payload.phone,)):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="That phone number is already registered.")
    auth_result = sign_up(email, payload.password)
    user_id, id_token = auth_result.get("localId"), auth_result.get("idToken")
    if not user_id or not id_token:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Firebase did not return a user ID. Please try again.")
    try:
        execute_returning(
            """insert into public.profiles (user_id, email, full_name, phone, accepted_terms_at, terms_version)
               values (%s, %s, %s, %s, %s, %s) returning user_id""",
            (user_id, email, payload.full_name.strip(), payload.phone, datetime.now(timezone.utc), TERMS_VERSION),
        )
    except Exception as error:
        # Keep Firebase and the database in step: remove the login if the profile could not be saved.
        delete_account(id_token)
        if isinstance(error, UniqueViolation):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="That email or phone number is already registered.") from error
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="We could not save your profile. Please try again.") from error
    send_verification_email(id_token)
    return {"message": "Account created. Check your email to confirm it before logging in.", "email_confirmation_required": True}


@router.post("/login")
def login(payload: LoginRequest):
    identity = payload.identity.strip()
    email = identity.lower()
    if "@" not in identity:
        profile = fetch_one("select email from public.profiles where phone = %s", (identity,))
        if not profile:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email/phone number or password.")
        email = profile["email"]
    result = sign_in(email, payload.password)
    user = get_user(result["idToken"])
    if not user["email_verified"]:
        send_verification_email(result["idToken"])
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Please confirm your email first. We have sent you a new confirmation link.")
    return {"access_token": result["idToken"], "refresh_token": result.get("refreshToken"), "expires_in": int(result.get("expiresIn", 3600)), "user": {"id": user["id"], "email": user["email"]}}


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest):
    try:
        send_reset_email(payload.email.strip().lower())
    except HTTPException as error:
        # Do not reveal whether an account exists for this email.
        if error.status_code >= 500:
            raise
    return {"message": "If an account exists for that email, a password reset link has been sent."}


@router.get("/me")
def me(user=Depends(current_user)):
    profile = fetch_one("select full_name, phone from public.profiles where user_id = %s", (user["id"],))
    return {"user": {"id": user["id"], "email": user.get("email"), "profile": profile}}
