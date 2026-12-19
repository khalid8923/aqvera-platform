from pydantic_settings import BaseSettings
from typing import List, Optional


class Settings(BaseSettings):
    APP_NAME: str = "AQVERA"
    APP_ENV: str = "development"
    DEBUG: bool = True
    HOST: str = "127.0.0.1"
    PORT: int = 8000
    DATABASE_URL: str = "sqlite:///./aqvera.db"
    SECRET_KEY: str = "dev-secret-change-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    CORS_ORIGINS: List[str] = ["http://localhost:3000"]

    # --- Anonymous demonstration mode ---
    # AUTH_DISABLED_TEMPORARILY: student-facing routes run under an isolated
    # demo identity. Registered accounts, admin routes, and the original auth
    # implementation remain intact and can be re-enabled by the product owner.
    DEMO_MODE_ENABLED: bool = True
    DEMO_SESSION_TTL_DAYS: int = 30
    DEMO_SESSION_RETENTION_DAYS: int = 60
    DEMO_SESSION_COOKIE_NAME: str = "aqvera_demo_session"
    DEMO_SESSION_COOKIE_SAMESITE: str = "lax"

    # --- Email / SMTP Configuration ---
    SMTP_HOST: Optional[str] = None
    SMTP_PORT: Optional[int] = None
    SMTP_USER: Optional[str] = None
    SMTP_PASS: Optional[str] = None
    SMTP_FROM: Optional[str] = None
    SMTP_USE_TLS: bool = True

    @property
    def email_configured(self) -> bool:
        """Return True if SMTP is fully configured."""
        return all(
            [
                self.SMTP_HOST,
                self.SMTP_PORT,
                self.SMTP_USER,
                self.SMTP_PASS,
                self.SMTP_FROM,
            ]
        )

    # --- Google OAuth 2.0 / OpenID Connect Configuration ---
    # Identity provider linkage for "Continue with Google". Disabled by default.
    # The project owner must enter GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET
    # manually (never committed). GOOGLE_CLIENT_SECRET is server-side only.
    GOOGLE_OAUTH_ENABLED: bool = False
    GOOGLE_CLIENT_ID: Optional[str] = None
    GOOGLE_CLIENT_SECRET: Optional[str] = None

    @property
    def google_oauth_configured(self) -> bool:
        """Return True if Google OAuth client credentials are configured."""
        return bool(self.GOOGLE_OAUTH_ENABLED and self.GOOGLE_CLIENT_ID and self.GOOGLE_CLIENT_SECRET)

    # --- Supabase (PostgreSQL + Storage) Configuration ---
    # When DATABASE_URL points to PostgreSQL (Supabase), the app runs against
    # Supabase. When unset or SQLite, it runs against the local SQLite file.
    SUPABASE_URL: Optional[str] = None
    SUPABASE_SERVICE_ROLE_KEY: Optional[str] = None
    SUPABASE_ANON_KEY: Optional[str] = None
    SUPABASE_STORAGE_BUCKET: str = "materials"

    @property
    def supabase_configured(self) -> bool:
        """Return True if Supabase URL and service role key are configured."""
        return bool(self.SUPABASE_URL and self.SUPABASE_SERVICE_ROLE_KEY)

    @property
    def database_is_postgres(self) -> bool:
        """Return True when the configured database is PostgreSQL."""
        return self.DATABASE_URL.startswith("postgresql") or self.DATABASE_URL.startswith("postgres")

    model_config = {
        "env_file": ".env",
        "extra": "ignore",
    }


settings = Settings()
