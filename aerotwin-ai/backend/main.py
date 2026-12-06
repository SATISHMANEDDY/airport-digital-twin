import asyncio
import os
import secrets
import time
from collections import deque
from contextlib import asynccontextmanager, suppress
from copy import deepcopy
from uuid import uuid4
from typing import Literal
from fastapi import (
    FastAPI,
    Depends,
    HTTPException,
    Request,
    Response,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, SecretStr
from simulator.engine import initial, advance, conflict, event
from backend.store import Journal

origin = os.getenv("UI_ORIGIN", "http://localhost:3000")
sessions = {}
roles = {}
attempts = {}


class Login(BaseModel):
    role: Literal["operator", "administrator"] = "operator"
    password: SecretStr


class Control(BaseModel):
    action: Literal["start", "pause", "restart", "speed", "conflict", "delay"]
    volume: int = Field(default=9, ge=4, le=30)
    demand: int = Field(default=3, ge=1, le=20)
    speed: Literal[1, 2, 4, 8] = 1
    seed: int = Field(default=42, ge=0, le=999999)
    flight: str | None = None


def authorized(req: Request):
    if sessions.get(req.cookies.get("twin_session"), 0) < time.monotonic():
        raise HTTPException(401, "Sign in to the simulator")
    if req.method != "GET" and req.headers.get("origin", origin) != origin:
        raise HTTPException(403, "Origin rejected")


def commit(app, s, action, actor):
    from simulator.incidents import evaluate

    evaluate(s)
    s["revision"] = app.state.twin.get("revision", 0) + 1
    app.state.db.save(s, actor, action)
    app.state.twin = s


async def clock(app):
    while True:
        await asyncio.sleep(1 / app.state.twin["speed"])
        if app.state.twin["running"]:
            s = deepcopy(app.state.twin)
            advance(s)
            if all(f["status"] == "Departed" for f in s["flights"]):
                s["running"] = False
                event(s, "Schedule complete")
            commit(app, s, "tick", "simulator")


@asynccontextmanager
async def lifespan(app):
    if len(os.getenv("OPERATOR_PASSWORD", "")) < 12:
        raise RuntimeError("Set OPERATOR_PASSWORD to at least 12 characters")
    app.state.db = Journal()
    from backend.access import provision

    provision(app.state.db.db, "operator", os.environ["OPERATOR_PASSWORD"])
    if os.getenv("ADMIN_PASSWORD"):
        provision(app.state.db.db, "administrator", os.environ["ADMIN_PASSWORD"])
    sessions.clear()
    roles.clear()
    app.state.twin = app.state.db.latest() or {}
    if not app.state.twin:
        commit(app, dict(initial(), session=str(uuid4())), "initialize", "simulator")
    task = asyncio.create_task(clock(app))
    app.state.clock = task
    try:
        yield
    finally:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task
        app.state.db.db.dispose()


app = FastAPI(title="AeroTwin simulation API", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.get("/api/health")
async def health():
    if app.state.clock.done():
        raise HTTPException(503, "Simulation clock stopped")
    return {"status": "ok", "label": "SIMULATED DATA"}


@app.post("/api/login")
async def login(body: Login, req: Request, response: Response):
    if req.headers.get("origin", origin) != origin:
        raise HTTPException(403, "Origin rejected")
    key = req.client.host
    now = time.monotonic()
    recent = attempts.setdefault(key, deque())
    while recent and recent[0] < now - 60:
        recent.popleft()
    if len(recent) >= 8:
        raise HTTPException(429, "Retry in one minute")
    from backend.access import verify

    if (body.role == "administrator" and not os.getenv("ADMIN_PASSWORD")) or not verify(
        app.state.db.db, body.role, body.password.get_secret_value()
    ):
        recent.append(now)
        raise HTTPException(401, "Incorrect passphrase")
    token = secrets.token_urlsafe(32)
    sessions[token] = now + 28800
    roles[token] = body.role
    response.set_cookie(
        "twin_session",
        token,
        max_age=28800,
        httponly=True,
        samesite="strict",
        secure=origin.startswith("https:"),
    )
    return {"role": body.role}


@app.get("/api/airport/state", dependencies=[Depends(authorized)])
async def state():
    return app.state.twin


@app.get("/api/replay/{revision}", dependencies=[Depends(authorized)])
async def replay(revision: int):
    frame = app.state.db.frame(revision)
    if not frame:
        raise HTTPException(404, "Unknown revision")
    return frame


@app.post("/api/simulation", dependencies=[Depends(authorized)])
async def control(cmd: Control):
    s = deepcopy(app.state.twin)
    if cmd.action == "restart":
        s = dict(initial(cmd.seed, cmd.volume, cmd.demand), session=str(uuid4()))
    elif cmd.action in ("start", "pause"):
        s["running"] = cmd.action == "start"
    elif cmd.action == "speed":
        s["speed"] = cmd.speed
    elif cmd.action == "delay":
        f = next(
            (
                f
                for f in s["flights"]
                if f["id"] == cmd.flight and f["status"] == "Turnaround"
            ),
            None,
        )
        if not f:
            raise HTTPException(409, "Select a flight in turnaround")
        f["ready"] += 30
        f["delay"] += 5
        f["estimated_departure"] += 30
        event(s, "Turnaround extended by five minutes", f["id"])
    else:
        conflict(s)
    event(s, "Operator · " + cmd.action)
    commit(app, s, cmd.action, "operator")
    return s


@app.websocket("/ws/airport")
async def stream(ws: WebSocket):
    token = ws.cookies.get("twin_session")
    if ws.headers.get("origin") != origin or sessions.get(token, 0) < time.monotonic():
        await ws.close(code=1008)
        return
    await ws.accept()
    last = -1
    try:
        while sessions.get(token, 0) > time.monotonic():
            s = app.state.twin
            if s["revision"] != last:
                await ws.send_json(s)
                last = s["revision"]
            try:
                await asyncio.wait_for(ws.receive_text(), timeout=0.1)
            except asyncio.TimeoutError:
                continue
        await ws.close(code=1008)
    except WebSocketDisconnect:
        return


class Experiment(BaseModel):
    kind: Literal[
        "Runway closure",
        "Demand surge",
        "Checkpoint reduction",
        "Baggage fault",
        "Ground equipment fault",
        "Fewer gates",
        "Weather",
        "Delayed arrival",
    ]
    horizon: int = Field(default=180, ge=1, le=360)


@app.post("/api/scenarios", dependencies=[Depends(authorized)])
async def what_if(params: Experiment):
    from simulator.experiments import experiment

    try:
        return app.state.db.result(
            app.state.twin["revision"],
            "scenario",
            experiment(app.state.twin, params.kind, params.horizon),
        )
    except ValueError as e:
        raise HTTPException(409, str(e)) from e


@app.get("/api/flights", dependencies=[Depends(authorized)])
async def flight_list():
    return app.state.twin["flights"]


@app.get("/api/gates", dependencies=[Depends(authorized)])
async def gate_list():
    return app.state.twin["gates"]


@app.get("/api/metrics", dependencies=[Depends(authorized)])
async def metrics():
    from simulator.experiments import metrics as summarize

    return summarize(app.state.twin)


@app.get("/api/alerts", dependencies=[Depends(authorized)])
async def alerts():
    return list(app.state.twin["incidents"].values())


class Optimize(BaseModel):
    walk: int = Field(1, ge=0, le=20)
    change: int = Field(8, ge=0, le=100)


@app.post("/api/optimization/gates", dependencies=[Depends(authorized)])
async def optimize(params: Optimize):
    from backend.analytics.recommend import recommend

    s = app.state.twin
    return app.state.db.result(
        s["revision"],
        "recommendation",
        {
            "revision": s["revision"],
            "rows": recommend(s, params.change, params.walk),
            "weights": params.model_dump(),
            "label": s["label"],
        },
    )


class Approval(Optimize):
    revision: int
    approve: bool


@app.post("/api/optimization/decision", dependencies=[Depends(authorized)])
async def decide(params: Approval):
    from backend.analytics.recommend import recommend

    s = deepcopy(app.state.twin)
    if params.revision != s["revision"]:
        raise HTTPException(
            409, "Surface changed. Pause the clock and generate a fresh recommendation."
        )
    rows = recommend(s, params.change, params.walk)
    if params.approve:
        s["preferences"].update({r["flight"]: r["gate"] for r in rows})
    event(s, "Stand plan " + ("approved" if params.approve else "rejected"))
    commit(app, s, "approve stands" if params.approve else "reject stands", "operator")
    return s


class FlightSelection(BaseModel):
    flight: str


@app.post("/api/predictions/delay", dependencies=[Depends(authorized)])
async def predict(body: FlightSelection):
    import joblib
    import pandas as pd
    from pathlib import Path
    from backend.analytics.features import FEATURES, features

    s = app.state.twin
    f = next(
        (
            f
            for f in s["flights"]
            if f["id"] == body.flight and f["status"] == "Waiting"
        ),
        None,
    )
    if not f:
        raise HTTPException(409, "Select an arrival waiting for a gate")
    if not hasattr(app.state, "model"):
        path = Path("ai-engine/surface-wait.joblib")
        if not path.exists():
            raise HTTPException(503, "Run python ai-engine/train.py to train the model")
        app.state.model = joblib.load(path)
    model = app.state.model
    values = features(s, f)
    estimate = float(model.predict(pd.DataFrame([values], columns=FEATURES))[0])
    # Per-feature sensitivity relative to zero, holding the remaining current inputs fixed.
    changes = []
    for i, name in enumerate(FEATURES):
        adjusted = values.copy()
        adjusted[i] = 0
        delta = estimate - float(
            model.predict(pd.DataFrame([adjusted], columns=FEATURES))[0]
        )
        changes.append(
            {"feature": name, "value": values[i], "difference_min": round(delta, 2)}
        )
    return app.state.db.result(
        s["revision"],
        "prediction",
        {
            "flight": f["id"],
            "revision": s["revision"],
            "session": s["session"],
            "time": s["time"],
            "version": "surface-wait-1",
            "delay": round(estimate, 2),
            "influences": sorted(
                changes, key=lambda a: abs(a["difference_min"]), reverse=True
            )[:3],
            "label": s["label"],
        },
    )


class IncidentDecision(BaseModel):
    status: Literal["Acknowledged", "Resolved"]


@app.post("/api/alerts/{incident}/decision", dependencies=[Depends(authorized)])
async def mark_incident(incident: str, body: IncidentDecision):
    s = deepcopy(app.state.twin)
    if incident not in s["incidents"]:
        raise HTTPException(409, "Condition has cleared")
    s["incidents"][incident]["status"] = body.status
    event(s, body.status + " incident", incident)
    commit(app, s, "incident " + body.status, "operator")
    return s


class Thresholds(BaseModel):
    delay: int = Field(ge=1, le=100)
    queue: int = Field(ge=1, le=9999)


@app.post("/api/settings", dependencies=[Depends(authorized)])
async def settings(values: Thresholds, req: Request):
    if roles.get(req.cookies.get("twin_session")) != "administrator":
        raise HTTPException(403, "Administrator sign-in required")
    s = deepcopy(app.state.twin)
    s["thresholds"] = values.model_dump()
    event(s, "Updated incident thresholds")
    commit(app, s, "settings", "administrator")
    return s


@app.post("/api/logout", dependencies=[Depends(authorized)])
async def logout(req: Request, response: Response):
    token = req.cookies.get("twin_session")
    sessions.pop(token, None)
    roles.pop(token, None)
    response.delete_cookie("twin_session")
    return {"signed_out": True}


@app.get("/api/flights/{identifier}", dependencies=[Depends(authorized)])
async def flight_info(identifier: str):
    s = app.state.twin
    flight = next((f for f in s["flights"] if f["id"] == identifier), None)
    if not flight:
        raise HTTPException(404, "Unknown flight")
    return {
        "flight": flight,
        "events": app.state.db.history(s["session"], identifier),
        "label": s["label"],
    }


@app.get("/api/monitoring", dependencies=[Depends(authorized)])
async def monitoring():
    start = time.perf_counter()
    saved = app.state.db.latest()
    return {
        "database": app.state.db.db.dialect.name,
        "latest_revision": saved["revision"],
        "snapshot_read_ms": round((time.perf_counter() - start) * 1000, 2),
        "clock_healthy": not app.state.clock.done(),
        "cloudwatch": "Use the deployed EC2 log group when cloud infrastructure is active.",
    }


@app.get("/api/metrics/trends", dependencies=[Depends(authorized)])
async def trends():
    return app.state.db.trends(app.state.twin["session"])


@app.get("/api/gates/{identifier}", dependencies=[Depends(authorized)])
async def gate_info(identifier: str):
    gate = next((g for g in app.state.twin["gates"] if g["id"] == identifier), None)
    if gate is None:
        raise HTTPException(404, "Unknown gate")
    return {"gate": gate, "label": "SIMULATED DATA"}


@app.get("/api/events", dependencies=[Depends(authorized)])
async def events():
    s = app.state.twin
    return {"session": s["session"], "events": s["events"], "label": s["label"]}


@app.get("/api/replay-periods", dependencies=[Depends(authorized)])
async def periods():
    return app.state.db.periods()
