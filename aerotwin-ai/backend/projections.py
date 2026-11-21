from sqlalchemy import select
from backend.schema import metadata
from backend.operations_schema import define

define(metadata)
tables = metadata.tables


def project(c, s, action):
    session = s["session"]
    if action in ("restart", "initialize"):
        airport = tables["airports"]
        if not c.scalar(select(airport.c.id).limit(1)):
            c.execute(
                airport.insert().values(
                    id="SIM-AIRPORT", reference_name="Bhogapuram / fictional model"
                )
            )
            c.execute(
                tables["terminals"].insert().values(id="T1", airport="SIM-AIRPORT")
            )
        c.execute(
            tables["aircraft"].insert(),
            [
                dict(session=session, id=f["id"], type=f["aircraft"])
                for f in s["flights"]
            ],
        )
    v = s["vehicle"]
    projections = {
        "passenger_zones": [
            dict(id=k, occupancy=n, terminal="T1") for k, n in s["zones"].items()
        ],
        "baggage_systems": [dict(id=k, bags=n) for k, n in s["baggage"].items()],
        "ground_equipment": [
            dict(
                id=v["id"],
                task=v["task"]["flight"] if v["task"] else None,
                x=v["x"],
                z=v["z"],
            )
        ],
        "alerts": [
            {k: a[k] for k in ("id", "status", "resource", "severity")}
            for a in s["incidents"].values()
        ],
    }
    for name, rows in projections.items():
        table = tables[name]
        c.execute(table.delete().where(table.c.session == session))
        if rows:
            c.execute(table.insert(), [dict(session=session, **r) for r in rows])
    c.execute(
        tables["sensor_readings"].insert(),
        [
            dict(revision=s["revision"], id=k, value=v, unit="passengers")
            for k, v in s["zones"].items()
        ],
    )
    c.execute(
        tables["gate_assignments"].insert(),
        [
            dict(
                revision=s["revision"],
                id=g["id"],
                flight=g["occupant"] or g["reserved"],
                state=(
                    "occupied"
                    if g["occupant"]
                    else (
                        "reserved"
                        if g["reserved"]
                        else "buffer" if g["available_at"] > s["tick"] else "free"
                    )
                ),
            )
            for g in s["gates"]
        ],
    )
