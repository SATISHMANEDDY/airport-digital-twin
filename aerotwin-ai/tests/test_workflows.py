import os, secrets, tempfile, unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from backend.main import app, commit
from simulator.engine import advance
from copy import deepcopy


class WorkflowTests(unittest.TestCase):
    def test_plan_approval_prediction_and_roles(self):
        with tempfile.TemporaryDirectory() as d:
            key, admin = secrets.token_urlsafe(18), secrets.token_urlsafe(18)
            with patch.dict(
                os.environ,
                {
                    "TWIN_DB": d + "/test.db",
                    "OPERATOR_PASSWORD": key,
                    "ADMIN_PASSWORD": admin,
                },
            ), TestClient(app) as api:
                api.post("/api/login", json={"password": key}).raise_for_status()
                api.post(
                    "/api/simulation", json={"action": "restart"}
                ).raise_for_status()
                s = deepcopy(app.state.twin)
                for _ in range(7):
                    advance(s)
                commit(app, s, "fixture", "tests")
                plan = api.post("/api/optimization/gates", json={}).json()
                self.assertTrue(plan["rows"])
                gates = [r["gate"] for r in plan["rows"]]
                self.assertEqual(len(gates), len(set(gates)))
                for id in gates:
                    g = next(g for g in s["gates"] if g["id"] == id)
                    self.assertFalse(g["occupant"] or g["reserved"])
                approval = {"revision": plan["revision"], "approve": True}
                self.assertEqual(
                    api.post("/api/optimization/decision", json=approval).status_code,
                    200,
                )
                self.assertEqual(
                    api.post("/api/optimization/decision", json=approval).status_code,
                    409,
                )
                f = plan["rows"][0]["flight"]
                result = api.post("/api/predictions/delay", json={"flight": f}).json()
                self.assertGreaterEqual(result["delay"], 0)
                self.assertEqual(len(result["influences"]), 3)
                self.assertTrue(api.get("/api/flights/" + f).json()["events"])
                before = api.get("/api/airport/state").json()
                self.assertEqual(
                    api.post(
                        "/api/scenarios", json={"kind": "Runway closure"}
                    ).status_code,
                    200,
                )
                self.assertEqual(before, api.get("/api/airport/state").json())
                self.assertEqual(
                    api.post(
                        "/api/settings", json={"delay": 4, "queue": 10}
                    ).status_code,
                    403,
                )
                api.post(
                    "/api/login", json={"role": "administrator", "password": admin}
                ).raise_for_status()
                api.post(
                    "/api/settings", json={"delay": 4, "queue": 10}
                ).raise_for_status()
                api.post("/api/logout", json={}).raise_for_status()
                self.assertEqual(api.get("/api/airport/state").status_code, 401)
