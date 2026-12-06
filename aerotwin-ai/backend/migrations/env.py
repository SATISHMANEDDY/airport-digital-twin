import os
from alembic import context
from sqlalchemy import create_engine
from backend.schema import metadata


def migrate(c):
    context.configure(connection=c, target_metadata=metadata)
    with context.begin_transaction():
        context.run_migrations()


connection = context.config.attributes.get("connection")
if connection is not None:
    migrate(connection)
else:
    url = os.getenv("DATABASE_URL") or "sqlite:///" + os.getenv(
        "TWIN_DB", "aerotwin.sqlite3"
    )
    with create_engine(
        url.replace("postgresql://", "postgresql+psycopg://", 1)
    ).begin() as c:
        migrate(c)
