import os
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy.engine import make_url

DATABASE_FILE = Path(__file__).resolve().parent.parent / "stockpilot.db"
DEFAULT_DATABASE_URL = f"sqlite:///{DATABASE_FILE.as_posix()}"


def normalize_database_url(value: str) -> str:
    """Select psycopg 3 explicitly for common Postgres connection URL formats."""
    value = value.strip()
    if value.startswith("postgres://"):
        return "postgresql+psycopg://" + value.removeprefix("postgres://")
    if value.startswith("postgresql://"):
        return "postgresql+psycopg://" + value.removeprefix("postgresql://")
    return value


DATABASE_URL = normalize_database_url(
    os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL)
)

database_url = make_url(DATABASE_URL)
if database_url.drivername.startswith("sqlite"):
    connect_args = {"check_same_thread": False}
else:
    # Supabase database connections should be encrypted in transit.
    connect_args = {"sslmode": "require"}

engine = create_engine(
    DATABASE_URL,
    connect_args=connect_args,
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
)


class Base(DeclarativeBase):
    pass


def get_database():
    database = SessionLocal()
    try:
        yield database
    finally:
        database.close()
