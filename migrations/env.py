from alembic import context
from sqlalchemy import create_engine, pool

from app import models  # noqa: F401  (registers every table)
from app.database import Base

config = context.config
url = config.get_main_option("sqlalchemy.url")
engine = create_engine(url, poolclass=pool.NullPool)

with engine.connect() as connection:
    # render_as_batch: SQLite can't alter columns in place, so Alembic copies the table.
    context.configure(connection=connection, target_metadata=Base.metadata, render_as_batch=True)
    with context.begin_transaction():
        context.run_migrations()
