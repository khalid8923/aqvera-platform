from typing import Annotated, Optional
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from jose import jwt, JWTError
from app.db.session import SessionLocal, get_db
from app.services.auth import get_user_by_email
from app.models.course import User
from app.core.config import settings
from app.services import demo_session as demo_session_service

security = HTTPBearer(auto_error=False)

ALGORITHM = "HS256"


def get_db_session() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_user(
    request: Request,
    db: Session = Depends(get_db_session),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> User:
    """Resolve the current user from a registered-user bearer token or demo cookie.

    Registered users authenticate with a JWT bearer token. When demo mode is
    enabled, visitors without a bearer token are resolved through the opaque
    HttpOnly demo-session cookie. There is no shared fallback identity and no
    development-user bypass: a request with neither credential is rejected.
    """
    if credentials is not None:
        try:
            payload = jwt.decode(
                credentials.credentials,
                settings.SECRET_KEY,
                algorithms=[ALGORITHM],
            )
            if payload.get("type") != "access":
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token type")
            email: str = payload.get("sub")
            if email is None:
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
        except JWTError:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

        user = get_user_by_email(db, email)
        if user is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
        if not user.is_active:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User inactive")
        return user

    if settings.DEMO_MODE_ENABLED:
        raw_token = request.cookies.get(settings.DEMO_SESSION_COOKIE_NAME)
        if raw_token:
            demo_user = demo_session_service.resolve_demo_session(db, raw_token)
            if demo_user is not None:
                return demo_user

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication required",
        headers={"WWW-Authenticate": "Bearer"},
    )


def require_registered_user(
    current_user: User = Depends(get_current_user),
) -> User:
    """Require a real registered (non-guest) user. Guests are rejected with 403."""
    if getattr(current_user, "role", "student") == "guest":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This feature requires a registered account",
        )
    return current_user


def get_current_admin_user(
    current_user: User = Depends(get_current_user),
) -> User:
    """Require an admin-role user for content-management and platform APIs."""
    if getattr(current_user, "role", "student") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator privileges required",
        )
    return current_user

