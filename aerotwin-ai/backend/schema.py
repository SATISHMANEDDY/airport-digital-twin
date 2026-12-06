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
users = Table(
    "users",
    metadata,
    Column("role", String, primary_key=True),
    Column("salt", String, nullable=False),
    Column("digest", String, nullable=False),
)
event_rows = Table(
    "flight_events",
    metadata,
    Column("session", ForeignKey("simulation_sessions.id"), primary_key=True),
    Column("sequence", Integer, primary_key=True),
    Column("revision", ForeignKey("frames.revision"), nullable=False),
    Column("time", String, nullable=False),
    Column("resource", String),
    Column("message", String, nullable=False),
)
Index("by_flight", event_rows.c.session, event_rows.c.resource, event_rows.c.sequence)
results = Table(
    "analysis_results",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("revision", ForeignKey("frames.revision"), nullable=False),
    Column("kind", String, nullable=False),
    Column("payload", Text, nullable=False),
)
