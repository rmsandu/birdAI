from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect, text

from birdai.db.session import build_engine, normalize_database_url


@pytest.mark.parametrize(
    ("raw_url", "expected_url"),
    [
        (
            "postgres://user:pass@db.example.com:5432/birdai",
            "postgresql+psycopg://user:pass@db.example.com:5432/birdai",
        ),
        (
            "postgresql://user:pass@db.example.com:5432/birdai?sslmode=require",
            "postgresql+psycopg://user:pass@db.example.com:5432/birdai?sslmode=require",
        ),
        (
            "postgresql+psycopg://user:pass@db.example.com:5432/birdai",
            "postgresql+psycopg://user:pass@db.example.com:5432/birdai",
        ),
        ("sqlite:///./data/birdai.db", "sqlite:///./data/birdai.db"),
        ("sqlite:///:memory:", "sqlite:///:memory:"),
    ],
)
def test_normalize_database_url(raw_url: str, expected_url: str):
    assert normalize_database_url(raw_url) == expected_url


def test_build_engine_sqlite_enables_foreign_keys_and_creates_parent_dir(tmp_path):
    db_file = tmp_path / "nested" / "birdai.db"
    engine = build_engine(f"sqlite:///{db_file}")
    try:
        assert db_file.parent.exists()
        with engine.connect() as conn:
            fk_enabled = conn.execute(text("PRAGMA foreign_keys")).scalar()
        assert fk_enabled == 1
    finally:
        engine.dispose()


def test_build_engine_postgres_uses_psycopg_and_pool_pre_ping():
    engine = build_engine("postgres://user:pass@localhost:5432/birdai")
    try:
        assert engine.url.drivername == "postgresql+psycopg"
        assert engine.pool._pre_ping is True
    finally:
        engine.dispose()


def test_alembic_upgrade_and_downgrade_roundtrip(tmp_path):
    repo_root = Path(__file__).resolve().parent.parent
    db_file = tmp_path / "migrated.db"
    db_url = f"sqlite:///{db_file}"

    alembic_cfg = Config(str(repo_root / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(repo_root / "migrations"))
    alembic_cfg.set_main_option("sqlalchemy.url", db_url)

    command.upgrade(alembic_cfg, "head")

    engine = build_engine(db_url)
    try:
        inspector = inspect(engine)
        tables = set(inspector.get_table_names())
        assert {"users", "observations", "alembic_version"}.issubset(tables)

        obs_cols = {col["name"] for col in inspector.get_columns("observations")}
        assert {"id", "user_id", "video_path", "candidates_json"}.issubset(obs_cols)
    finally:
        engine.dispose()

    command.downgrade(alembic_cfg, "base")

    engine = build_engine(db_url)
    try:
        inspector = inspect(engine)
        tables = set(inspector.get_table_names())
        assert "users" not in tables
        assert "observations" not in tables
    finally:
        engine.dispose()
