import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from fastapi import HTTPException, status

from ..config import FIREBASE_API_KEY

IDENTITY_TOOLKIT_URL = "https://identitytoolkit.googleapis.com/v1"

FRIENDLY_ERRORS = {
    "EMAIL_EXISTS": (status.HTTP_409_CONFLICT, "That email is already registered. Please log in or check your inbox to confirm it."),
    "INVALID_LOGIN_CREDENTIALS": (status.HTTP_401_UNAUTHORIZED, "Invalid email/phone number or password."),
    "INVALID_PASSWORD": (status.HTTP_401_UNAUTHORIZED, "Invalid email/phone number or password."),
    "EMAIL_NOT_FOUND": (status.HTTP_401_UNAUTHORIZED, "Invalid email/phone number or password."),
    "USER_DISABLED": (status.HTTP_403_FORBIDDEN, "This account has been disabled."),
    "INVALID_EMAIL": (status.HTTP_400_BAD_REQUEST, "Please enter a valid email address."),
    "WEAK_PASSWORD": (status.HTTP_400_BAD_REQUEST, "Password should be at least 6 characters."),
    "TOO_MANY_ATTEMPTS_TRY_LATER": (status.HTTP_429_TOO_MANY_REQUESTS, "Too many attempts. Please wait a few minutes and try again."),
    "INVALID_ID_TOKEN": (status.HTTP_401_UNAUTHORIZED, "Your session has expired. Please log in again."),
    "TOKEN_EXPIRED": (status.HTTP_401_UNAUTHORIZED, "Your session has expired. Please log in again."),
    "USER_NOT_FOUND": (status.HTTP_401_UNAUTHORIZED, "Your session has expired. Please log in again."),
}


def _request(path: str, payload: dict):
    if not FIREBASE_API_KEY:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Authentication service is not configured.")
    request = Request(
        f"{IDENTITY_TOOLKIT_URL}/{path}?key={FIREBASE_API_KEY}",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=15) as response:
            return json.loads(response.read().decode("utf-8") or "{}")
    except HTTPError as error:
        try:
            code = json.loads(error.read().decode("utf-8")).get("error", {}).get("message", "")
        except json.JSONDecodeError:
            code = ""
        # Firebase codes can carry details, e.g. "WEAK_PASSWORD : Password should be at least 6 characters"
        status_code, message = FRIENDLY_ERRORS.get(code.split(" ")[0], (error.code, "Authentication request failed."))
        raise HTTPException(status_code=status_code, detail=message) from error
    except URLError as error:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Authentication service is unavailable.") from error


def sign_up(email: str, password: str):
    return _request("accounts:signUp", {"email": email, "password": password, "returnSecureToken": True})


def sign_in(email: str, password: str):
    return _request("accounts:signInWithPassword", {"email": email, "password": password, "returnSecureToken": True})


def send_verification_email(id_token: str):
    return _request("accounts:sendOobCode", {"requestType": "VERIFY_EMAIL", "idToken": id_token})


def send_reset_email(email: str):
    return _request("accounts:sendOobCode", {"requestType": "PASSWORD_RESET", "email": email})


def delete_account(id_token: str):
    return _request("accounts:delete", {"idToken": id_token})


def get_user(id_token: str):
    users = _request("accounts:lookup", {"idToken": id_token}).get("users") or []
    if not users:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Your session has expired. Please log in again.")
    user = users[0]
    return {"id": user["localId"], "email": user.get("email"), "email_verified": bool(user.get("emailVerified"))}
