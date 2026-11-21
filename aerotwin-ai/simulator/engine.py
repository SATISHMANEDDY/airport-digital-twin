"""Deterministic tabletop airport. One movement token protects the shared taxi lane."""

from datetime import datetime, timedelta, timezone
from random import Random
from math import atan2
from copy import deepcopy
from simulator.terminal import setup, process

LABEL = "SIMULATED DATA"
EPOCH = datetime(2026, 1, 1, 3, 30, tzinfo=timezone.utc)
GEOMETRY = [{"id": f"G{i+1}", "x": -20 + 8 * i, "z": 4} for i in range(6)]


def timestamp(tick):
    return (EPOCH + timedelta(seconds=10 * tick)).isoformat()


def initial(seed=42, volume=9, demand=3):
    state = dict(
        label=LABEL,
        seed=seed,
        tick=0,
        time=timestamp(0),
        running=False,
        speed=1,
        gates=deepcopy(GEOMETRY),
        flights=[],
        alerts=[],
        events=[],
        movement=None,
    )
    for gate in state["gates"]:
        gate.update(
            occupant=None,
            reserved=None,
            available_at=0,
            wide_capable=gate["id"] in ("G1", "G3", "G5", "G6"),
            occupied_ticks=0,
        )
    for i in range(volume):
        docked = i < 3
        gate = state["gates"][2 * i] if docked else None
        flight = dict(
            id=f"SIM-{100+i}",
            airline="Twin Air",
            aircraft="TwinJet W" if i % 4 == 0 else "TwinJet S",
            origin=f"Model City {1+i%3}",
            destination="Twin Terminal",
            status="Turnaround" if docked else "Scheduled",
            gate=gate["id"] if gate else None,
            x=gate["x"] if gate else None,
            z=4 if docked else None,
            heading=0,
            scheduled=0 if docked else 5 * (i - 3),
            arrival=0 if docked else None,
            departure=None,
            ready=12 + i * 4 + Random(seed + i).randrange(6),
            delay=0,
        )
        flight.update(
            scheduled_departure=flight["ready"] if docked else flight["scheduled"] + 45,
            estimated_arrival=flight["scheduled"],
            estimated_departure=flight["ready"] if docked else flight["scheduled"] + 45,
        )
        if gate:
            gate["occupant"] = flight["id"]
        state["flights"].append(flight)
    setup(state)
    state["requests"] = []
    state["settings"]["demand"] = demand
    event(state, "Session initialized")
    return state


def event(s, message, resource=None):
    s["sequence"] = s.get("sequence", 0) + 1
    s["events"].append(
        dict(
            sequence=s["sequence"],
            time=s["time"],
            tick=s["tick"],
            message=message,
            resource=resource,
            label=LABEL,
        )
    )
    s["events"] = s["events"][-40:]


def conflict(s):
    if s.get("requests"):
        s["requests"] = []
        s["alerts"] = []
        event(s, "Withdrawn competing request", "G3")
    else:
        start = s["tick"]
        requests = [
            dict(id="REQ-A", gate="G3", start=start, end=start + 12),
            dict(id="REQ-B", gate="G3", start=start + 4, end=start + 16),
        ]
        s["requests"] = requests
        first, second = requests
        if first["gate"] == second["gate"] and max(
            first["start"], second["start"]
        ) < min(first["end"], second["end"]):
            s["alerts"] = [
                dict(
                    resource=first["gate"],
                    severity="high",
                    time=s["time"],
                    message="Two synthetic stand requests overlap. Second request held.",
                )
            ]
        event(s, "Conflicting requests for G3", "G3")


def compatible(f, g):
    return f["aircraft"] == "TwinJet S" or g["wide_capable"]


def advance(s):
    s["tick"] += 1
    t = s["tick"]
    s["time"] = timestamp(t)
    process(s)
    for gate in s["gates"]:
        gate["occupied_ticks"] += int(bool(gate["occupant"]))
    for f in s["flights"]:
        if f["status"] == "Scheduled" and f["scheduled"] <= t:
            f["status"] = "Waiting"
            event(s, "Arrival requesting stand", f["id"])
        if f["status"] == "Waiting":
            f["estimated_arrival"] = t + 20
            f["estimated_departure"] = t + 45
            f["delay"] = max(0, (t - f["scheduled"]) * 10 // 60)
    move = s["movement"]
    if move is None:
        if t < s["settings"]["closed_until"] or (
            s["settings"]["weather"] and t % 4 != 0
        ):
            return
        incoming = next((f for f in s["flights"] if f["status"] == "Waiting"), None)
        free = next(
            (
                g
                for g in s["gates"][: s["settings"]["gates"]]
                if (incoming is None or compatible(incoming, g))
                and not g["occupant"]
                and not g["reserved"]
                and g["available_at"] <= t
                and not any(a["resource"] == g["id"] for a in s["alerts"])
            ),
            None,
        )
        departing = next(
            (
                f
                for f in s["flights"]
                if f["status"] == "Turnaround" and f["ready"] <= t
            ),
            None,
        )
        if incoming and free and incoming["id"] in s["preferences"]:
            preferred = s["preferences"][incoming["id"]]
            free = next(
                (
                    g
                    for g in s["gates"][: s["settings"]["gates"]]
                    if compatible(incoming, g)
                    and g["id"] == preferred
                    and not g["occupant"]
                    and not g["reserved"]
                    and g["available_at"] <= t
                    and not any(a["resource"] == preferred for a in s["alerts"])
                ),
                free,
            )
        f = departing or (incoming if free else None)
        if not f:
            return
        g = next(g for g in s["gates"] if g["id"] == f["gate"]) if departing else free
        route = [[-36, -12], [-28, -12], [-28, -3], [g["x"], -3], [g["x"], 4]]
        if departing:
            route.reverse()
        else:
            f["wait_at_assignment"] = f["delay"]
            g["reserved"] = f["id"]
            f["gate"] = g["id"]
        f["status"] = "Taxi out" if departing else "Taxi in"
        f["x"], f["z"] = route[0]
        move = s["movement"] = dict(id=f["id"], route=route, step=0)
        event(s, f["status"] + " · " + g["id"], f["id"])
    f = next(f for f in s["flights"] if f["id"] == move["id"])
    segment, offset = divmod(move["step"], 5)
    a, b = move["route"][segment : segment + 2]
    f["x"], f["z"] = [a[i] + (b[i] - a[i]) * (offset + 1) / 5 for i in range(2)]
    f["heading"] = atan2(b[0] - a[0], b[1] - a[1])
    move["step"] += 1
    if move["step"] == 20:
        g = next(g for g in s["gates"] if g["id"] == f["gate"])
        if f["status"] == "Taxi in":
            f.update(
                status="Turnaround",
                arrival=t,
                ready=t + 15 + Random(s["seed"] + t).randrange(12),
            )
            s["baggage"]["unloading"] += 12
            f["estimated_arrival"] = t
            f["estimated_departure"] = f["ready"] + 20
            g.update(occupant=f["id"], reserved=None)
        else:
            g.update(occupant=None, available_at=t + 4)
            f.update(status="Departed", departure=t, gate=None, x=None, z=None)
        event(s, f["status"], f["id"])
        s["movement"] = None
