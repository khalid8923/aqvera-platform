from pydantic_settings import BaseSettings
from typing import List, Optional


class Settings(BaseSettings):
    APP_NAME: str = "AQVERA"
    APP_ENV: str = "development"
    DEBUG: bool = True
    HOST: str = "127.0.0.1"
    PORT: int = 8001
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

    # --- Docker sandbox execution configuration ---
    # These are read from environment variables when present, otherwise sensible
    # educational defaults are used. All values are configurable without code changes.
    DOCKER_BASE_URL: str = "auto"  # "auto", a unix socket path, or a TCP URL
    DOCKER_EXECUTION_NETWORK: str = "none"
    DOCKER_CONTAINER_USER: str = "65534:65534"
    DOCKER_READONLY_ROOTFS: bool = True
    DOCKER_DROP_ALL_CAPABILITIES: bool = True
    DOCKER_NO_NEW_PRIVILEGES: bool = True
    DOCKER_TMPFS_SIZE_MB: int = 16
    DOCKER_MEMORY_LIMIT_MB: int = 256
    DOCKER_CPU_LIMIT: str = "0.5"
    DOCKER_PIDS_LIMIT: int = 64
    DOCKER_MAX_OUTPUT_BYTES: int = 32768
    DOCKER_MAX_INPUT_BYTES: int = 65536
    DOCKER_MAX_FILES_PER_JOB: int = 16
    DOCKER_MAX_CONCURRENT_PER_USER: int = 3
    DOCKER_MAX_CONCURRENT_GLOBAL: int = 20
    DOCKER_MAX_EXECUTION_SECONDS: int = 30
    DOCKER_MAX_COMPILATION_SECONDS: int = 60
    DOCKER_JOB_RETENTION_DAYS: int = 7
    # Version-pinned execution images keyed by language id. Do not pull arbitrary
    # images at runtime; images must be prebuilt and available locally.
    DOCKER_IMAGES: dict = {
        "python": "python:3.14-slim",
        "javascript": "node:22-alpine",
        "typescript": "node:22-alpine",
        "cpp": "gcc:13",
        "java": "eclipse-temurin:21-jdk",
        "rust": "rust:1.80-slim",
        # sql, html, css are not executed server-side; no image required.
    }
    # Language execution toolchain definitions. compile_cmd/run_cmd are fixed
    # argument arrays executed directly (never through a shell). Placeholders:
    #   {entry_file}, {output}, {workdir}, {main_class}
    DOCKER_LANGUAGE_COMMANDS: dict = {
        "python": {
            "compile_available": False,
            "extensions": [".py"],
            "entry_files": ["main.py", "app.py", "solution.py"],
            "run_cmd": ["python", "-I", "{entry_file}"],
            "timeout_seconds": 30,
            "memory_mb": 256,
            "cpu_cores": 0.5,
            "max_pids": 64,
            "is_executable": True,
        },
        "javascript": {
            "compile_available": False,
            "extensions": [".js", ".mjs"],
            "entry_files": ["main.js", "index.js", "app.js", "solution.js"],
            "run_cmd": ["node", "{entry_file}"],
            "timeout_seconds": 30,
            "memory_mb": 256,
            "cpu_cores": 0.5,
            "max_pids": 64,
            "is_executable": True,
        },
        "typescript": {
            "compile_available": True,
            "extensions": [".ts", ".tsx"],
            "entry_files": ["main.ts", "index.ts", "app.ts", "solution.ts"],
            "compile_cmd": ["tsc", "{entry_file}", "--outDir", "{workdir}"],
            "run_cmd": ["node", "{entry_file}.js"],
            "timeout_seconds": 30,
            "memory_mb": 256,
            "cpu_cores": 0.5,
            "max_pids": 64,
            "is_executable": True,
        },
        "cpp": {
            "compile_available": True,
            "extensions": [".cpp", ".cc", ".cxx"],
            "entry_files": ["main.cpp", "solution.cpp", "app.cpp"],
            "compile_cmd": ["g++", "-std=c++17", "-O2", "-o", "{output}", "{entry_file}"],
            "run_cmd": ["{output}"],
            "timeout_seconds": 30,
            "memory_mb": 256,
            "cpu_cores": 0.5,
            "max_pids": 64,
            "is_executable": True,
        },
        "java": {
            "compile_available": True,
            "extensions": [".java"],
            "entry_files": ["Main.java", "Solution.java"],
            "compile_cmd": ["javac", "{entry_file}"],
            "run_cmd": ["java", "{main_class}"],
            "timeout_seconds": 30,
            "memory_mb": 512,
            "cpu_cores": 0.5,
            "max_pids": 64,
            "is_executable": True,
        },
        "rust": {
            "compile_available": True,
            "extensions": [".rs"],
            "entry_files": ["main.rs", "solution.rs"],
            "compile_cmd": ["rustc", "--edition", "2021", "-o", "{output}", "{entry_file}"],
            "run_cmd": ["{output}"],
            "timeout_seconds": 60,
            "memory_mb": 512,
            "cpu_cores": 1.0,
            "max_pids": 64,
            "is_executable": True,
        },
        "sql": {
            "compile_available": False,
            "extensions": [".sql"],
            "entry_files": ["main.sql", "query.sql"],
            "run_cmd": [],
            "timeout_seconds": 0,
            "memory_mb": 0,
            "cpu_cores": 0,
            "max_pids": 0,
            "is_executable": False,
        },
        "html": {
            "compile_available": False,
            "extensions": [".html", ".htm"],
            "entry_files": ["index.html", "main.html"],
            "run_cmd": [],
            "timeout_seconds": 0,
            "memory_mb": 0,
            "cpu_cores": 0,
            "max_pids": 0,
            "is_executable": False,
        },
        "css": {
            "compile_available": False,
            "extensions": [".css"],
            "entry_files": ["main.css", "style.css"],
            "run_cmd": [],
            "timeout_seconds": 0,
            "memory_mb": 0,
            "cpu_cores": 0,
            "max_pids": 0,
            "is_executable": False,
        },
    }

    model_config = {
        "env_file": ".env",
        "extra": "ignore",
    }


settings = Settings()
