from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from app.core.config import settings

_connect_args: dict = {}
if "sqlite" in settings.DATABASE_URL:
    _connect_args = {"check_same_thread": False}

if settings.database_is_postgres:
    # Encrypt connections to Supabase PostgreSQL (required by the pooler).
    _connect_args["sslmode"] = "require"

_engine_kwargs: dict = {"connect_args": _connect_args}

if settings.database_is_postgres:
    _engine_kwargs.update(
        {
            "pool_pre_ping": True,
            "pool_size": 10,
            "max_overflow": 20,
            "pool_timeout": 30,
        }
    )

engine = create_engine(settings.DATABASE_URL, **_engine_kwargs)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
