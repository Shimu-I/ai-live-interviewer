"""Brings the database to the newest version when the app starts.

Databases made before migrations existed have all the baseline tables but no
version stamp, so they are marked as "baseline" first and upgraded from there.
"""
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text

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
        stamped = False
        if "alembic_version" in tables:      # the table can be there and empty, which counts as no stamp
            with engine.connect() as db:
                stamped = db.execute(text("select count(*) from alembic_version")).scalar() > 0
    finally:
        engine.dispose()
    if "users" in tables and not stamped:
        command.stamp(config, BASELINE)
    command.upgrade(config, "head")
