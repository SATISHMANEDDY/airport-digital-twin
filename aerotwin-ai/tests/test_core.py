import os
import secrets
import tempfile
import time
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect
from backend.main import app
from simulator.engine import advance, initial, conflict


class MovementTests(unittest.TestCase):
    def test_seeded_schedules_preserve_exclusion_and_finish(self):
        for seed in (0, 1, 42, 111):
            s = initial(seed)
            reference = initial(seed)
            for t in range(450):
                advance(s)
                advance(reference)
                self.assertEqual(s, reference)
                assigned = [
                    g[k] for g in s["gates"] for k in ("occupant", "reserved") if g[k]
                ]
                self.assertEqual(len(set(assigned)), len(assigned))
                for g in s["gates"]:
                    if g["occupant"] or g["reserved"]:
                        f = next(
                            f
                            for f in s["flights"]
                            if f["id"] == (g["occupant"] or g["reserved"])
                        )
                        self.assertTrue(
                            f["aircraft"] == "TwinJet S" or g["wide_capable"]
                        )
                self.assertLessEqual(
                    sum(f["status"].startswith("Taxi") for f in s["flights"]), 1
                )
            self.assertTrue(all(f["status"] == "Departed" for f in s["flights"]))

    def test_request_conflict_preserves_assignment(self):
        s = initial()
        original = s["gates"][2].copy()
        conflict(s)
        self.assertEqual(s["alerts"][0]["resource"], "G3")
        self.assertEqual(s["gates"][2], original)
        conflict(s)
        self.assertFalse(s["alerts"])


class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.key = secrets.token_urlsafe(22)
        self.env = patch.dict(
            os.environ,
            {"OPERATOR_PASSWORD": self.key, "TWIN_DB": self.tmp.name + "/twin.db"},
        )
        self.env.start()
        self.client = TestClient(app).__enter__()

    def tearDown(self):
        self.client.__exit__(None, None, None)
        self.env.stop()
        self.tmp.cleanup()

    def login(self):
        self.assertEqual(
            self.client.post("/api/login", json={"password": self.key}).status_code, 200
        )

    def command(self, action, **data):
        r = self.client.post("/api/simulation", json={"action": action, **data})
        self.assertEqual(r.status_code, 200, r.text)
        return r.json()

    def test_auth_validation(self):
        self.assertEqual(self.client.get("/api/airport/state").status_code, 401)
        self.assertEqual(
            self.client.post("/api/login", json={"password": "wrong"}).status_code, 401
        )
        self.login()
        self.assertEqual(
            self.client.post(
                "/api/simulation", json={"action": "speed", "speed": 11}
            ).status_code,
            422,
        )
        self.assertEqual(
            self.client.post(
                "/api/simulation",
                headers={"origin": "https://example.org"},
                json={"action": "start"},
            ).status_code,
            403,
        )
        with self.assertRaises(WebSocketDisconnect):
            with self.client.websocket_connect(
                "/ws/airport", headers={"origin": "https://example.org"}
            ) as ws:
                ws.receive_json()

    def test_committed_frame_reaches_websocket(self):
        self.login()
        with self.client.websocket_connect(
            "/ws/airport", headers={"origin": "http://localhost:3000"}
        ) as ws:
            first = ws.receive_json()
            second = self.command("conflict")
            self.assertGreater(second["revision"], first["revision"])
            self.assertEqual(second, ws.receive_json())
            self.assertEqual(
                second, self.client.get("/api/replay/" + str(second["revision"])).json()
            )

    def test_pause_reset_and_restart_recovery(self):
        self.login()
        self.command("restart", seed=55)
        self.command("speed", speed=8)
        self.command("start")
        time.sleep(1.4)
        s = self.command("pause")
        self.assertGreater(s["tick"], 0)
        time.sleep(0.2)
        self.assertEqual(self.client.get("/api/airport/state").json(), s)
        self.client.__exit__(None, None, None)
        self.client = TestClient(app).__enter__()
        self.login()
        self.assertEqual(self.client.get("/api/airport/state").json(), s)

    def test_delay_persisted_in_flights_projection(self):
        from sqlalchemy import select
        from backend.schema import flights

        self.login()
        self.command("restart")
        s = self.command("delay", flight="SIM-100")
        with app.state.db.db.connect() as c:
            self.assertEqual(
                c.scalar(
                    select(flights.c.delay).where(
                        flights.c.session == s["session"], flights.c.id == "SIM-100"
                    )
                ),
                5,
            )


class AnalyticsTests(unittest.TestCase):
    def test_isolated_scenario_and_alerts(self):
        from simulator.experiments import experiment
        from copy import deepcopy

        s = dict(initial(), revision=1)
        old = deepcopy(s)
        result = experiment(s, "Demand surge", 150)
        self.assertEqual(s, old)
        self.assertGreater(
            result["scenario"]["queued passengers"],
            result["baseline"]["queued passengers"],
        )
        self.assertTrue(result["incidents"])

    def test_preset_incidents_and_lifecycle(self):
        from simulator.experiments import experiment
        from simulator.incidents import evaluate

        s = dict(initial(), revision=1)
        for kind, key in (
            ("Runway closure", "runway"),
            ("Demand surge", "demand"),
            ("Baggage fault", "belt"),
            ("Ground equipment fault", "tug"),
        ):
            result = experiment(s, kind, 2)
            self.assertIn(key, [i["id"] for i in result["incidents"]])
        s["zones"]["Security"] = 100
        s["flights"][0]["delay"] = 9
        conflict(s)
        evaluate(s)
        self.assertTrue(
            {"gate", "queue-Security", "delay-SIM-100"}.issubset(s["incidents"])
        )
        s["incidents"]["gate"]["status"] = "Acknowledged"
        evaluate(s)
        self.assertEqual(s["incidents"]["gate"]["status"], "Acknowledged")
        conflict(s)
        evaluate(s)
        self.assertNotIn("gate", s["incidents"])
