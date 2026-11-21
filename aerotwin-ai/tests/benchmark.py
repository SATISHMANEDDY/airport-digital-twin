"""Use an isolated temporary SQLite database. Never benchmark against a live session."""

import json, os, time, secrets, tempfile, sys, statistics
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fastapi.testclient import TestClient
from backend.main import app
from simulator.engine import initial, advance


def ms(duration):
    return round(duration * 1000, 3)


s = initial()
start = time.perf_counter()
for i in range(1000):
    advance(s)
    if i % 300 == 299:
        s = initial()
throughput = 1000 / (time.perf_counter() - start)
key = secrets.token_urlsafe(18)
with tempfile.TemporaryDirectory() as d, patch.dict(
    os.environ, {"DATABASE_URL": "", "TWIN_DB": d + "/db", "OPERATOR_PASSWORD": key}
), TestClient(app) as api:
    api.post("/api/login", json={"password": key}).raise_for_status()
    rest = []
    socket = []
    db = []
    with api.websocket_connect(
        "/ws/airport", headers={"origin": "http://localhost:3000"}
    ) as ws:
        ws.receive_json()
        for i in range(30):
            start = time.perf_counter()
            api.get("/api/airport/state").raise_for_status()
            rest.append(ms(time.perf_counter() - start))
            start = time.perf_counter()
            frame = api.post("/api/simulation", json={"action": "conflict"}).json()
            assert ws.receive_json()["revision"] == frame["revision"]
            socket.append(ms(time.perf_counter() - start))
            start = time.perf_counter()
            app.state.db.frame(frame["revision"])
            db.append(ms(time.perf_counter() - start))
    report = {
        "scenario": "Single local client, in-process ASGI, SQLite, 30 observations. WS includes command and durable commit.",
        "tick_transitions_per_sec": round(throughput),
        "REST_ms_median": statistics.median(rest),
        "command_to_WS_ms_median": statistics.median(socket),
        "frame_read_ms_median": statistics.median(db),
    }
    try:
        import resource

        report["Linux_peak_RSS_MiB"] = round(
            resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1
        )
    except ImportError:
        report["RSS"] = "unavailable"
    print(json.dumps(report, indent=2))
