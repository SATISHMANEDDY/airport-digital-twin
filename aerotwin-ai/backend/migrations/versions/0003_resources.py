from alembic import op
from sqlalchemy import MetaData
from backend.operations_schema import define

revision = "0003"
down_revision = "0002"


def tables():
    m = MetaData()
    m.reflect(op.get_bind(), only=["simulation_sessions", "frames"])
    define(m)
    return [
        t for t in m.sorted_tables if t.name not in ("simulation_sessions", "frames")
    ]


def upgrade():
    for t in tables():
        t.create(op.get_bind())


def downgrade():
    for t in reversed(tables()):
        t.drop(op.get_bind())
