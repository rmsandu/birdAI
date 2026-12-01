from collections.abc import Generator
from pathlib import Path

from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker

from birdai.config import DATABASE_URL


def normalize_database_url(database_url: str) -> str:
    """Normalize Postgres URLs to use the psycopg v3 SQLAlchemy driver."""
    if database_url.startswith("postgres://"):
        return "postgresql+psycopg://" + database_url[len("postgres://") :]
    if database_url.startswith("postgresql://"):
        return "postgresql+psycopg://" + database_url[len("postgresql://") :]
    return database_url


def build_engine(database_url: str = DATABASE_URL) -> Engine:
    """Create a SQLAlchemy engine configured for SQLite or PostgreSQL."""
    normalized_url = normalize_database_url(database_url)
    connect_args: dict = {}
    engine_kwargs: dict = {}

    if normalized_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
        if "///" in normalized_url:
            db_path = normalized_url.split("///", 1)[1]
            if db_path and db_path != ":memory:":
                Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    else:
        # Guard against idle disconnects on serverless Postgres (Neon/Supabase/Cloud SQL)
        engine_kwargs["pool_pre_ping"] = True

    created_engine = create_engine(
        normalized_url,
        connect_args=connect_args,
        **engine_kwargs,
    )

    if normalized_url.startswith("sqlite"):
        @event.listens_for(created_engine, "connect")
        def set_sqlite_pragma(dbapi_connection, connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return created_engine


engine = build_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db(target_engine=None):
    from birdai.db import models  # noqa: F401

    bind_engine = target_engine or engine
    Base.metadata.create_all(bind=bind_engine)
    # Lightweight additive column migration for existing SQLite/SQL databases
    inspector = inspect(bind_engine)
    if "observations" in inspector.get_table_names():
        cols = {c["name"] for c in inspector.get_columns("observations")}
        if "video_path" not in cols:
            with bind_engine.begin() as conn:
                conn.execute(text("ALTER TABLE observations ADD COLUMN video_path VARCHAR(512)"))
