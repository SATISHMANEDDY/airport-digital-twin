"""Commit operational rows, replay frame and operator audit in one transaction."""

import json
import os
from sqlalchemy import create_engine, select, func
from alembic.config import Config
from alembic import command
from backend.projections import project, tables
from backend.schema import (
    sessions_table,
    frames,
    audit,
    flights,
    gates,
    event_rows,
    results,
)


class Journal:
    def __init__(self):
        url = os.getenv("DATABASE_URL") or "sqlite:///" + os.getenv(
            "TWIN_DB", "aerotwin.sqlite3"
        )
        self.db = create_engine(
            url.replace("postgresql://", "postgresql+psycopg://", 1)
        )
        with self.db.begin() as c:
            cfg = Config("alembic.ini")
            cfg.attributes["connection"] = c
            command.upgrade(cfg, "head")

    def latest(self):
        with self.db.connect() as c:
            payload = c.scalar(
                select(frames.c.payload).order_by(frames.c.revision.desc()).limit(1)
            )
        return json.loads(payload) if payload else None

    def save(self, s, actor, action):
        session = s["session"]
        with self.db.begin() as c:
            if action in ("initialize", "restart"):
                c.execute(sessions_table.insert().values(id=session, seed=s["seed"]))
            for table, rows in ((flights, s["flights"]), (gates, s["gates"])):
                c.execute(table.delete().where(table.c.session == session))
                c.execute(
                    table.insert(),
                    [
                        dict(
                            session=session,
                            **{k: r[k] for k in table.c.keys() if k != "session"}
                        )
                        for r in rows
                    ],
                )
            c.execute(
                frames.insert().values(
                    revision=s["revision"],
                    session=session,
                    tick=s["tick"],
                    time_utc=s["time"],
                    payload=json.dumps(s),
                )
            )
            project(c, s, action)
            last = (
                c.scalar(
                    select(func.max(event_rows.c.sequence)).where(
                        event_rows.c.session == session
                    )
                )
                or 0
            )
            entries = [
                dict(
                    session=session,
                    revision=s["revision"],
                    **{k: e[k] for k in ("sequence", "time", "resource", "message")}
                )
                for e in s["events"]
                if e.get("sequence", 0) > last
            ]
            if entries:
                c.execute(event_rows.insert(), entries)
            c.execute(
                audit.insert().values(
                    revision=s["revision"], actor=actor, action=action
                )
            )

    def frame(self, revision):
        with self.db.connect() as c:
            payload = c.scalar(
                select(frames.c.payload).where(frames.c.revision == revision)
            )
        return json.loads(payload) if payload else None

    def result(self, revision, kind, data):
        with self.db.begin() as c:
            c.execute(
                results.insert().values(
                    revision=revision, kind=kind, payload=json.dumps(data)
                )
            )
        return data

    def history(self, session, resource):
        with self.db.connect() as c:
            query = (
                select(event_rows)
                .where(
                    event_rows.c.session == session, event_rows.c.resource == resource
                )
                .order_by(event_rows.c.sequence)
            )
            return [dict(r) for r in c.execute(query).mappings()]

    def trends(self, session):
        with self.db.connect() as c:
            selected = (
                select(frames.c.revision)
                .where(frames.c.session == session)
                .order_by(frames.c.revision.desc())
                .limit(90)
            )
            sensor = tables["sensor_readings"]
            q = (
                select(frames.c.tick, sensor.c.id, sensor.c.value)
                .join(sensor, sensor.c.revision == frames.c.revision)
                .where(frames.c.revision.in_(selected))
                .order_by(frames.c.revision)
            )
            ticks = {}
            for tick, resource, value in c.execute(q):
                ticks.setdefault(tick, {"tick": tick})[resource] = value
            return list(ticks.values())

    def periods(self):
        with self.db.connect() as c:
            q = (
                select(
                    frames.c.session,
                    func.min(frames.c.revision).label("first"),
                    func.max(frames.c.revision).label("last"),
                    func.min(frames.c.time_utc).label("start"),
                    func.max(frames.c.time_utc).label("end"),
                )
                .group_by(frames.c.session)
                .order_by(func.max(frames.c.revision).desc())
            )
            return [dict(r) for r in c.execute(q).mappings()]
