from sqlalchemy import (
    MetaData,
    Table,
    Column,
    Integer,
    Float,
    String,
    Text,
    ForeignKey,
    CheckConstraint,
    UniqueConstraint,
    Index,
)

metadata = MetaData()
sessions_table = Table(
    "simulation_sessions",
    metadata,
    Column("id", String, primary_key=True),
    Column("seed", Integer, nullable=False),
)
frames = Table(
    "frames",
    metadata,
    Column("revision", Integer, primary_key=True, autoincrement=False),
    Column("session", ForeignKey("simulation_sessions.id"), nullable=False),
    Column("tick", Integer, nullable=False),
    Column("time_utc", String, nullable=False),
    Column("payload", Text, nullable=False),
)
Index("by_session", frames.c.session, frames.c.tick, frames.c.revision)
audit = Table(
    "operations",
    metadata,
    Column("revision", ForeignKey("frames.revision"), primary_key=True),
    Column("actor", String, nullable=False),
    Column("action", String, nullable=False),
)
flights = Table(
    "flights",
    metadata,
    Column("session", ForeignKey("simulation_sessions.id"), primary_key=True),
    Column("id", String, primary_key=True),
    Column("status", String, nullable=False),
    Column("gate", String),
    Column("scheduled", Integer, nullable=False),
    Column("arrival", Integer),
    Column("departure", Integer),
    Column("delay", Integer, nullable=False),
    Column("x", Float),
    Column("z", Float),
    CheckConstraint("delay >= 0"),
)
gates = Table(
    "gates",
    metadata,
    Column("session", ForeignKey("simulation_sessions.id"), primary_key=True),
    Column("id", String, primary_key=True),
    Column("occupant", String),
    Column("reserved", String),
    Column("available_at", Integer, nullable=False),
    UniqueConstraint("session", "occupant"),
    UniqueConstraint("session", "reserved"),
)

from alembic import op

revision = "0001"
down_revision = None


def upgrade():
    metadata.create_all(op.get_bind())


def downgrade():
    metadata.drop_all(op.get_bind())
