"""Anonymous demonstration sessions.

A demo session is an internally-created ``User`` row with ``role == "guest"``
plus a random, opaque session token. Only the SHA-256 hash of the token is
stored (in ``user_sessions.refresh_token_hash``), so a leaked database row
cannot be replayed as a browser session.

The browser receives the token in an HttpOnly cookie. Requests without a
registered-user bearer token are resolved through that cookie, which gives the
visitor an isolated workspace without registration, e-mail, or password.
"""

from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import get_password_hash
from app.models.auth import UserSession
from app.models.course import User
from app.services.auth import hash_token

DEMO_EMAIL_DOMAIN = "demo.aqvera.local"
DEMO_DISPLAY_NAME = "Guest Explorer"


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _session_expiry() -> datetime:
    return _utcnow() + timedelta(days=settings.DEMO_SESSION_TTL_DAYS)


def _default_user_agent() -> str:
    return "AQVERA demo session"


def create_demo_session(
    db: Session,
    *,
    user_agent: Optional[str] = None,
    ip_address: Optional[str] = None,
) -> tuple[User, str, UserSession]:
    """Create a new isolated demo identity and return (user, raw_token, session)."""
    raw_token = secrets.token_urlsafe(48)
    demo_user = User(
        email=f"demo+{secrets.token_hex(16)}@{DEMO_EMAIL_DOMAIN}",
        # A demo account can never authenticate with a password: the stored
        # hash is generated from an unguessable random secret that is discarded.
        password_hash=get_password_hash(secrets.token_urlsafe(32)),
        full_name=DEMO_DISPLAY_NAME,
        role="guest",
        is_active=True,
        email_verified=False,
    )
    db.add(demo_user)
    db.flush()

    session = UserSession(
        user_id=demo_user.id,
        refresh_token_hash=hash_token(raw_token),
        user_agent=(user_agent or _default_user_agent())[:512],
        ip_address=(ip_address or "")[:64] or None,
        expires_at=_session_expiry(),
    )
    db.add(session)
    db.commit()
    db.refresh(demo_user)
    db.refresh(session)
    return demo_user, raw_token, session


def _lookup_session(db: Session, raw_token: str) -> Optional[UserSession]:
    if not raw_token:
        return None
    return (
        db.query(UserSession)
        .filter(
            UserSession.refresh_token_hash == hash_token(raw_token),
            UserSession.revoked_at.is_(None),
        )
        .first()
    )


def resolve_demo_session(db: Session, raw_token: str) -> Optional[User]:
    """Return the active demo user for a cookie token, or None when invalid/expired."""
    resolved = resolve_demo_session_record(db, raw_token)
    return resolved[0] if resolved else None


def resolve_demo_session_record(
    db: Session, raw_token: str
) -> Optional[tuple[User, UserSession]]:
    """Return the active demo user and its session record for a cookie token."""
    session = _lookup_session(db, raw_token)
    if session is None:
        return None
    expires_at = session.expires_at
    if expires_at is not None and expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at is None or expires_at <= _utcnow():
        return None
    user = db.query(User).filter(User.id == session.user_id).first()
    if user is None or not user.is_active or user.role != "guest":
        return None
    return user, session


def touch_demo_session(db: Session, raw_token: str) -> Optional[UserSession]:
    """Extend a demo session when it is past the halfway point of its lifetime.

    This keeps an actively used demonstration workspace alive without issuing a
    new identity. Expired or revoked sessions are left untouched so that a new
    workspace can be created by the caller.
    """
    session = _lookup_session(db, raw_token)
    if session is None:
        return None
    expires_at = session.expires_at
    if expires_at is not None and expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    now = _utcnow()
    if expires_at is None or expires_at <= now:
        return None
    if expires_at - now < timedelta(days=settings.DEMO_SESSION_TTL_DAYS / 2):
        session.expires_at = _session_expiry()
        db.add(session)
        db.commit()
        db.refresh(session)
    return session


def revoke_demo_session(db: Session, raw_token: str) -> bool:
    session = _lookup_session(db, raw_token)
    if session is None:
        return False
    session.revoked_at = _utcnow()
    db.add(session)
    db.commit()
    return True


def deactivate_stale_demo_users(db: Session) -> int:
    """Apply the demo-data retention policy.

    Demo identities whose sessions have all been expired longer than the
    retention window are deactivated. Their data is not deleted automatically,
    because operators may need it for post-demonstration review. Deactivated
    identities can no longer authenticate or be resolved by the demo cookie.
    """
    cutoff = _utcnow() - timedelta(days=settings.DEMO_SESSION_RETENTION_DAYS)
    stale_users = (
        db.query(User)
        .filter(User.role == "guest", User.is_active.is_(True))
        .all()
    )
    deactivated = 0
    for user in stale_users:
        sessions = (
            db.query(UserSession)
            .filter(UserSession.user_id == user.id)
            .all()
        )
        if not sessions:
            continue
        latest_expiry = max(
            (
                s.expires_at.replace(tzinfo=timezone.utc)
                if s.expires_at is not None and s.expires_at.tzinfo is None
                else s.expires_at
            )
            or datetime.min.replace(tzinfo=timezone.utc)
            for s in sessions
        )
        if latest_expiry < cutoff:
            user.is_active = False
            db.add(user)
            deactivated += 1
    if deactivated:
        db.commit()
    return deactivated


def cookie_secure(request) -> bool:
    """Return whether the demo cookie must be marked Secure."""
    if settings.APP_ENV == "production":
        return True
    forwarded = request.headers.get("x-forwarded-proto", "")
    return forwarded.split(",")[0].strip().lower() == "https" or request.url.scheme == "https"


def cookie_same_site() -> str:
    value = settings.DEMO_SESSION_COOKIE_SAMESITE.lower()
    return value if value in {"lax", "strict", "none"} else "lax"
