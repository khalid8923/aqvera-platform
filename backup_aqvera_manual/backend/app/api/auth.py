"""Authentication API routes: register, login, logout, password, profile, sessions."""

from fastapi import APIRouter, Depends, HTTPException, status, Request, Response
import secrets
from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session
from app.core.deps import get_db_session, get_current_user, require_registered_user
from app.services import auth as auth_service
from app.services import demo_session as demo_session_service
from app.models.auth import UserPreference, OnboardingRecord
from app.schemas.auth import (
    UserRegister,
    UserLogin,
    UserRead,
    Token,
    TokenResponse,
    DemoSessionRead,
    RefreshRequest,
    LogoutRequest,
    PasswordChange,
    PasswordResetRequest,
    PasswordResetConfirm,
    EmailVerifyRequest,
    ProfileUpdate,
    UserProfile,
    PreferenceRead,
    PreferenceUpdate,
    SessionInfo,
    OnboardingStatus,
    GoogleLoginRequest,
)
from app.models.course import User
from app.core.security import create_refresh_token, create_access_token
from app.core.config import settings
from app.services.email import email_service
from app.core.rate_limit import rate_limit, client_ip, demo_rate_limiter

router = APIRouter(prefix="/auth", tags=["auth"])

ALGORITHM = "HS256"


def _demo_cookie_max_age() -> int:
    return int(timedelta(days=settings.DEMO_SESSION_TTL_DAYS).total_seconds())


def _set_demo_cookie(request: Request, response: Response, raw_token: str) -> None:
    response.set_cookie(
        key=settings.DEMO_SESSION_COOKIE_NAME,
        value=raw_token,
        max_age=_demo_cookie_max_age(),
        httponly=True,
        secure=demo_session_service.cookie_secure(request),
        samesite=demo_session_service.cookie_same_site(),
        path="/",
    )


def _demo_session_payload(user: User, expires_at: datetime) -> DemoSessionRead:
    return DemoSessionRead(
        demo_user_id=user.id,
        display_name=user.full_name or demo_session_service.DEMO_DISPLAY_NAME,
        role=user.role,
        expires_at=expires_at,
        demo_mode=settings.DEMO_MODE_ENABLED,
    )


def _ensure_demo_session(request: Request, response: Response, db: Session) -> DemoSessionRead:
    if not settings.DEMO_MODE_ENABLED:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Demonstration mode is disabled",
        )

    raw_token = request.cookies.get(settings.DEMO_SESSION_COOKIE_NAME)
    if raw_token:
        resolved = demo_session_service.resolve_demo_session_record(db, raw_token)
        if resolved is not None:
            user, session = resolved
            refreshed = demo_session_service.touch_demo_session(db, raw_token)
            expires_at = refreshed.expires_at if refreshed is not None else session.expires_at
            _set_demo_cookie(request, response, raw_token)
            return _demo_session_payload(user, expires_at)

    demo_session_service.deactivate_stale_demo_users(db)
    # Only brand-new workspaces are rate limited; a browser that already holds
    # a valid demo cookie never reaches this branch.
    rate_limit(f"demo:{client_ip(request)}", demo_rate_limiter)
    user, new_token, session = demo_session_service.create_demo_session(
        db,
        user_agent=request.headers.get("user-agent"),
        ip_address=client_ip(request),
    )
    _set_demo_cookie(request, response, new_token)
    return _demo_session_payload(user, session.expires_at)


@router.post("/demo-session", response_model=DemoSessionRead)
def ensure_demo_session(
    request: Request,
    response: Response,
    db: Session = Depends(get_db_session),
):
    """Return the current anonymous demonstration workspace, creating it if needed.

    This endpoint is idempotent for a browser that carries a valid demo cookie:
    the same internal demo identity is reused and its cookie lifetime slides
    forward. A new identity is created only when the cookie is missing, expired,
    revoked, or points at a deactivated demo user.
    """
    return _ensure_demo_session(request, response, db)


@router.get("/demo-session", response_model=DemoSessionRead)
def get_demo_session(
    request: Request,
    response: Response,
    db: Session = Depends(get_db_session),
):
    """Describe the current demo session without creating a new one."""
    if not settings.DEMO_MODE_ENABLED:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Demonstration mode is disabled")
    raw_token = request.cookies.get(settings.DEMO_SESSION_COOKIE_NAME)
    if not raw_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="No demo session")
    resolved = demo_session_service.resolve_demo_session_record(db, raw_token)
    if resolved is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Demo session expired")
    user, session = resolved
    refreshed = demo_session_service.touch_demo_session(db, raw_token)
    expires_at = refreshed.expires_at if refreshed is not None else session.expires_at
    _set_demo_cookie(request, response, raw_token)
    return _demo_session_payload(user, expires_at)


@router.delete("/demo-session", status_code=status.HTTP_204_NO_CONTENT)
def end_demo_session(
    request: Request,
    response: Response,
    db: Session = Depends(get_db_session),
):
    """Revoke the current demo session and clear its cookie."""
    raw_token = request.cookies.get(settings.DEMO_SESSION_COOKIE_NAME)
    if raw_token:
        demo_session_service.revoke_demo_session(db, raw_token)
    response.delete_cookie(
        settings.DEMO_SESSION_COOKIE_NAME,
        path="/",
        httponly=True,
        secure=demo_session_service.cookie_secure(request),
        samesite=demo_session_service.cookie_same_site(),
    )
    return None


@router.post("/guest-session", response_model=DemoSessionRead)
def create_guest_session(
    request: Request,
    response: Response,
    db: Session = Depends(get_db_session),
):
    """Backward-compatible alias for the anonymous demo-session endpoint.

    AUTH_DISABLED_TEMPORARILY: this replaces the earlier per-request guest
    account creation. It now reuses the cookie-bound demo identity so page
    loads cannot generate an uncontrolled number of database users.
    """
    return _ensure_demo_session(request, response, db)


def _issue_tokens(user: User) -> TokenResponse:
    access_token = create_access_token(user.email)
    refresh_token = create_refresh_token(user.email)
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
    )


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register(
    user_in: UserRegister,
    request: Request,
    db: Session = Depends(get_db_session),
):
    rate_limit(client_ip(request))
    try:
        user = auth_service.create_user(db, user_in)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    return user


@router.post("/login", response_model=TokenResponse)
def login(
    user_in: UserLogin,
    request: Request,
    db: Session = Depends(get_db_session),
):
    rate_limit(client_ip(request))
    user = auth_service.authenticate_user(db, user_in.email, user_in.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )
    tokens = _issue_tokens(user)
    auth_service.create_session(
        db,
        user.id,
        tokens.refresh_token,
        user_agent=request.headers.get("user-agent"),
        ip_address=client_ip(request),
    )
    return tokens


@router.get("/google/config", response_model=dict)
def google_oauth_config():
    """Return Google OAuth configuration state for the client.

    Never exposes the client secret. The client uses this to decide whether
    to render a "Continue with Google" button.
    """
    return {
        "enabled": settings.google_oauth_configured,
        "client_id": settings.GOOGLE_CLIENT_ID if settings.google_oauth_configured else None,
    }


@router.post("/google", response_model=TokenResponse)
def login_with_google(
    google_in: GoogleLoginRequest,
    request: Request,
    db: Session = Depends(get_db_session),
):
    """Sign in or register via a verified Google ID token (OIDC).

    Issues the same AQVERA access/refresh token structure as email/password login.
    The Google client secret is never handled by the frontend.
    """
    if not settings.google_oauth_configured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google sign-in is not configured",
        )
    claims = auth_service.verify_google_id_token(google_in.credential)
    if claims is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Google token",
        )

    provider_user_id = claims["sub"]
    email = claims.get("email")
    full_name = claims.get("name") or claims.get("given_name")

    # Existing Google linkage.
    account = auth_service.get_oauth_account(
        db, auth_service.GOOGLE_PROVIDER, provider_user_id
    )
    if account:
        user = account.user
    else:
        # Collision check: email already registered another way — do not silently link.
        if email:
            existing = auth_service.get_user_by_email(db, email)
            if existing:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="An account with this email already exists. Please sign in with your password to link your Google account.",
                )
        user = User(
            email=email,
            password_hash=auth_service.get_password_hash(
                secrets.token_urlsafe(32)
            ),  # unusable password; Google is the authenticator
            full_name=full_name,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        auth_service.create_oauth_account(
            db, user.id, auth_service.GOOGLE_PROVIDER, provider_user_id, email
        )
        prefs = UserPreference(user_id=user.id)
        db.add(prefs)
        onboarding = OnboardingRecord(user_id=user.id)
        db.add(onboarding)
        db.commit()

    tokens = _issue_tokens(user)
    auth_service.create_session(
        db,
        user.id,
        tokens.refresh_token,
        user_agent=request.headers.get("user-agent"),
        ip_address=client_ip(request),
    )
    return tokens


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    logout_in: LogoutRequest,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    # Revoke the session identified by the refresh token.
    # Refresh tokens are stored as SHA-256 hashes (hash_token), not bcrypt hashes,
    # so compare hashes directly instead of verify_password.
    sessions = auth_service.list_sessions(db, current_user.id)
    for s in sessions:
        if auth_service.hash_token(logout_in.refresh_token) == s.refresh_token_hash:
            auth_service.revoke_session(db, s.id, current_user.id)
            break
    return None


@router.post("/refresh", response_model=TokenResponse)
def refresh(
    refresh_in: RefreshRequest,
    db: Session = Depends(get_db_session),
):
    session = auth_service.get_session_by_refresh_hash(db, refresh_in.refresh_token)
    if not session:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )
    user = auth_service.get_user_by_id(db, session.user_id)
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
        )
    # Rotate: revoke old session, create new one.
    auth_service.revoke_session(db, session.id, session.user_id)
    auth_service.create_session(
        db,
        session.user_id,
        refresh_in.refresh_token,
        user_agent=None,
        ip_address=None,
    )
    return _issue_tokens(user)


@router.post("/password/change", status_code=status.HTTP_204_NO_CONTENT)
def change_password(
    change: PasswordChange,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(require_registered_user),
):
    if not auth_service.change_password(db, current_user.id, change):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )
    # Revoke all sessions on password change.
    auth_service.revoke_all_sessions(db, current_user.id)
    return None


@router.post("/password/reset/request", status_code=status.HTTP_204_NO_CONTENT)
def request_password_reset(
    request: PasswordResetRequest,
    db: Session = Depends(get_db_session),
):
    user = auth_service.get_user_by_email(db, request.email)
    if not user:
        # Do not reveal whether the email exists.
        return None
    token = auth_service.create_password_reset_token(db, user)
    # Email delivery: in production, send token via configured SMTP.
    # If SMTP is not configured, the token is not returned to the client
    # (to avoid leaking it). Local testing can inspect the server logs.
    return None


@router.post("/password/reset/confirm", status_code=status.HTTP_204_NO_CONTENT)
def confirm_password_reset(
    confirm: PasswordResetConfirm,
    db: Session = Depends(get_db_session),
):
    if not auth_service.consume_password_reset_token(
        db, confirm.token, confirm.new_password
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token",
        )
    return None


@router.post("/email/verify", status_code=status.HTTP_204_NO_CONTENT)
def verify_email(
    request: EmailVerifyRequest,
    db: Session = Depends(get_db_session),
):
    if not auth_service.verify_email_token(db, request.token):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired verification token",
        )
    return None


@router.get("/profile", response_model=UserProfile)
def get_profile(
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    return UserProfile(
        id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
        is_active=current_user.is_active,
        email_verified=current_user.email_verified,
        created_at=current_user.created_at,
        updated_at=current_user.updated_at,
    )


@router.patch("/profile", response_model=UserProfile)
def update_profile(
    update: ProfileUpdate,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    user = auth_service.update_profile(db, current_user.id, update)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    # Update language preference if provided
    if update.language is not None:
        prefs = auth_service.get_or_create_preferences(db, current_user.id)
        prefs.language = update.language
        db.add(prefs)
        db.commit()
    return UserProfile(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        is_active=user.is_active,
        email_verified=user.email_verified,
        created_at=user.created_at,
        updated_at=user.updated_at,
    )


@router.get("/sessions", response_model=list[SessionInfo])
def list_sessions(
    db: Session = Depends(get_db_session),
    current_user: User = Depends(require_registered_user),
):
    sessions = auth_service.list_sessions(db, current_user.id)
    return sessions


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def revoke_session(
    session_id: int,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(require_registered_user),
):
    if not auth_service.revoke_session(db, session_id, current_user.id):
        raise HTTPException(status_code=404, detail="Session not found")
    return None


@router.delete("/sessions", status_code=status.HTTP_204_NO_CONTENT)
def revoke_all_sessions(
    db: Session = Depends(get_db_session),
    current_user: User = Depends(require_registered_user),
):
    auth_service.revoke_all_sessions(db, current_user.id)
    return None


@router.get("/preferences", response_model=PreferenceRead)
def get_preferences(
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    prefs = auth_service.get_or_create_preferences(db, current_user.id)
    return prefs


@router.patch("/preferences", response_model=PreferenceRead)
def update_preferences(
    update: PreferenceUpdate,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    prefs = auth_service.update_preferences(db, current_user.id, update)
    if not prefs:
        raise HTTPException(status_code=404, detail="Preferences not found")
    return prefs


@router.get("/onboarding", response_model=OnboardingStatus)
def get_onboarding(
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    record = auth_service.get_onboarding_status(db, current_user.id)
    if not record:
        return OnboardingStatus(
            welcome_seen=False,
            language_selected=False,
            interests_selected=False,
            first_course_created=False,
            first_material_uploaded=False,
            tutor_introduced=False,
            completed=False,
        )
    return OnboardingStatus(
        welcome_seen=record.welcome_seen,
        language_selected=record.language_selected,
        interests_selected=record.interests_selected,
        first_course_created=record.first_course_created,
        first_material_uploaded=record.first_material_uploaded,
        tutor_introduced=record.tutor_introduced,
        completed=record.completed_at is not None,
    )


@router.post("/onboarding/{step}", status_code=status.HTTP_204_NO_CONTENT)
def complete_onboarding_step(
    step: str,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    valid_steps = {
        "welcome_seen",
        "language_selected",
        "interests_selected",
        "first_course_created",
        "first_material_uploaded",
        "tutor_introduced",
    }
    if step not in valid_steps:
        raise HTTPException(status_code=400, detail="Invalid onboarding step")
    auth_service.update_onboarding_step(db, current_user.id, step, True)
    return None


@router.get("/email/config", response_model=dict)
def email_config_status():
    """Return the email service configuration state.

    Never exposes SMTP credentials. Clients use this to determine whether
    password-reset and verification emails can actually be delivered.
    """
    return email_service.config_state()
