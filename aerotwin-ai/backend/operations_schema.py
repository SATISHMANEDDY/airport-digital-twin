"""Relational operational projections added by migration 0003."""

from sqlalchemy import Table, Column, Integer, Float, String, ForeignKey, Index


def define(m):
    def session():
        return Column("session", ForeignKey("simulation_sessions.id"), primary_key=True)

    def name():
        return Column("id", String, primary_key=True)

    def count(key):
        return Column(key, Integer, nullable=False)

    Table("airports", m, name(), Column("reference_name", String, nullable=False))
    Table(
        "terminals",
        m,
        name(),
        Column("airport", ForeignKey("airports.id"), nullable=False),
    )
    Table("aircraft", m, session(), name(), Column("type", String, nullable=False))
    Table(
        "passenger_zones",
        m,
        session(),
        name(),
        Column("terminal", ForeignKey("terminals.id"), nullable=False),
        count("occupancy"),
    )
    Table("baggage_systems", m, session(), name(), count("bags"))
    Table(
        "ground_equipment",
        m,
        session(),
        name(),
        Column("task", String),
        Column("x", Float),
        Column("z", Float),
    )
    Table(
        "alerts",
        m,
        session(),
        name(),
        Column("status", String),
        Column("resource", String),
        Column("severity", String),
    )
    sensor = Table(
        "sensor_readings",
        m,
        Column("revision", ForeignKey("frames.revision"), primary_key=True),
        name(),
        count("value"),
        Column("unit", String),
    )
    Index("sensor_history", sensor.c.id, sensor.c.revision)
    Table(
        "gate_assignments",
        m,
        Column("revision", ForeignKey("frames.revision"), primary_key=True),
        name(),
        Column("flight", String),
        Column("state", String),
    )
