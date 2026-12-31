"""Brings the database to the newest version when the app starts.

Databases made before migrations existed have all the baseline tables but no
version stamp, so they are marked as "baseline" first and upgraded from there.
"""
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect

from app.config import settings

ROOT = Path(__file__).resolve().parents[1]
BASELINE = "0001"


def alembic_config(url: str | None = None) -> Config:
    config = Config()
    config.set_main_option("script_location", str(ROOT / "migrations"))
    config.set_main_option("sqlalchemy.url", (url or settings.database_url).replace("%", "%%"))
    return config


def upgrade_database(url: str | None = None) -> None:
    url = url or settings.database_url
    config = alembic_config(url)
    engine = create_engine(url)
    try:
        tables = set(inspect(engine).get_table_names())
    finally:
        engine.dispose()
    if "users" in tables and "alembic_version" not in tables:
        command.stamp(config, BASELINE)
    command.upgrade(config, "head")
