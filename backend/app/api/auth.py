import base64
import json
import secrets
from datetime import datetime, timezone
from urllib.error import URLError
from urllib.request import urlopen

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from jose import jwt
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import (
    create_access_token,
    get_current_user,
    hash_password,
    require_csrf,
    require_admin,
    verify_password,
)
from app.models import RevokedToken, User, UserProfile
from app.schemas.auth import (
    CsrfResponse,
    GoogleAuthRequest,
    LoginRequest,
    PasswordChangeRequest,
    ProfileUpdateRequest,
    RegisterRequest,
    UserRead,
)


router = APIRouter(prefix="/auth", tags=["Authentication"])
settings = get_settings()
ACCESS_COOKIE = "access_token"
CSRF_COOKIE = "csrf_token"


def set_session_cookie(response: Response, token: str, expires_at: datetime, remember_me: bool) -> None:
    max_age = int((expires_at - datetime.now(timezone.utc)).total_seconds()) if remember_me else None
    response.set_cookie(
        key=ACCESS_COOKIE,
        value=token,
        max_age=max_age,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        path="/",
    )


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(
        key=ACCESS_COOKIE,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        path="/",
    )


@router.get("/csrf", response_model=CsrfResponse)
def issue_csrf_token(response: Response) -> CsrfResponse:
    token = secrets.token_urlsafe(32)
    response.set_cookie(
        key=CSRF_COOKIE,
        value=token,
        httponly=False,
        secure=settings.cookie_secure,
        samesite="lax",
        path="/",
    )
    return CsrfResponse(csrf_token=token)


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest,
    db: Session = Depends(get_db),
    _: None = Depends(require_csrf),
) -> User:
    email = str(payload.email).lower()
    existing = db.scalar(select(User).where(User.email == email))
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists.")

    user = User(
        full_name=payload.full_name,
        email=email,
        hashed_password=hash_password(payload.password),
        role="student",
        profile=UserProfile(
            educational_qualification=payload.educational_qualification,
            learning_interests=payload.learning_interests,
            learning_goals=payload.learning_goals,
        ),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        ) from None
    db.refresh(user)
    return user


@router.post("/login", response_model=UserRead)
def login(
    payload: LoginRequest,
    response: Response,
    db: Session = Depends(get_db),
    _: None = Depends(require_csrf),
) -> User:
    email = str(payload.email).lower()
    user = db.scalar(
        select(User).options(joinedload(User.profile)).where(User.email == email)
    )
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Email or password is incorrect.")
    if payload.expected_role in ("student", "admin") and user.role != payload.expected_role:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"This account is not a {payload.expected_role} account. Use the {user.role} sign-in option.",
        )
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This account is inactive.")

    token, _, expires_at = create_access_token(user, payload.remember_me)
    set_session_cookie(response, token, expires_at, payload.remember_me)
    return user


def _verify_google_credential(credential: str) -> dict[str, object]:
    if not settings.google_client_id:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google Sign-In is not configured on this server yet.",
        )
    # Support standard Google ID tokens via Google's tokeninfo verification endpoint.
    parts = credential.split(".")
    if len(parts) != 3:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid Google credential.")
    try:
        url = f"https://oauth2.googleapis.com/tokeninfo?id_token={credential}"
        with urlopen(url, timeout=10) as resp:
            claims = json.loads(resp.read().decode("utf-8"))
    except (URLError, TimeoutError, ValueError, json.JSONDecodeError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Could not verify Google credential.") from None

    if claims.get("aud") != settings.google_client_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Google token audience mismatch.")
    email_verified = str(claims.get("email_verified", "")).lower() == "true"
    if not email_verified or not claims.get("email"):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Google account email is not verified.")
    return claims


@router.post("/google", response_model=UserRead)
def google_auth(
    payload: GoogleAuthRequest,
    response: Response,
    db: Session = Depends(get_db),
    _: None = Depends(require_csrf),
) -> User:
    claims = _verify_google_credential(payload.credential)
    email = str(claims["email"]).lower()
    full_name = str(claims.get("name") or email.split("@")[0] or "Learner").strip()[:120]
    if len(full_name) < 2:
        full_name = "Learner"
    picture = str(claims["picture"])[:500] if claims.get("picture") else None

    user = db.scalar(
        select(User).options(joinedload(User.profile)).where(User.email == email)
    )
    if user is None:
        user = User(
            full_name=full_name,
            email=email,
            hashed_password=hash_password(secrets.token_urlsafe(24) + "Aa1!"),
            role="student",
            profile=UserProfile(
                educational_qualification="Undergraduate",
                learning_interests=["Python"],
                learning_goals="Build personalized learning skills.",
                profile_image=picture,
            ),
        )
        db.add(user)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            user = db.scalar(
                select(User).options(joinedload(User.profile)).where(User.email == email)
            )
        if user is not None:
            db.refresh(user)
    elif picture and user.profile and not user.profile.profile_image:
        user.profile.profile_image = picture
        db.commit()
        db.refresh(user)

    if user is None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Could not create account.")
    if payload.expected_role in ("student", "admin") and user.role != payload.expected_role:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"This account is not a {payload.expected_role} account. Use the {user.role} sign-in option.",
        )
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This account is inactive.")

    token, _, expires_at = create_access_token(user, payload.remember_me)
    set_session_cookie(response, token, expires_at, payload.remember_me)
    return user


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    request: Request,
    response: Response,
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _csrf_validated: None = Depends(require_csrf),
) -> Response:
    token = request.cookies.get(ACCESS_COOKIE)
    payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
    expires_at = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)
    db.add(RevokedToken(jti=payload["jti"], expires_at=expires_at))
    db.commit()
    clear_session_cookie(response)
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.get("/me", response_model=UserRead)
def current_user(user: User = Depends(get_current_user)) -> User:
    return user


@router.get("/profile", response_model=UserRead)
def get_profile(user: User = Depends(get_current_user)) -> User:
    return user


@router.patch("/profile", response_model=UserRead)
def update_profile(
    payload: ProfileUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _: None = Depends(require_csrf),
) -> User:
    changes = payload.model_dump(exclude_unset=True)
    profile_fields = {
        "educational_qualification",
        "learning_interests",
        "learning_goals",
        "profile_image",
    }
    for field, value in changes.items():
        if field in profile_fields:
            setattr(user.profile, field, value)
        else:
            setattr(user, field, value)
    db.commit()
    db.refresh(user)
    return user


@router.post("/password", status_code=status.HTTP_204_NO_CONTENT)
def change_password(
    payload: PasswordChangeRequest,
    response: Response,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _: None = Depends(require_csrf),
) -> Response:
    if not verify_password(payload.current_password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Current password is incorrect.")
    user.hashed_password = hash_password(payload.new_password)
    user.auth_version += 1
    db.commit()
    clear_session_cookie(response)
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.get("/admin/summary")
def admin_summary(
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> dict[str, int]:
    return {"registered_students": db.scalar(select(func.count(User.id)).where(User.role == "student")) or 0}
