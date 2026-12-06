

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import json
from random import Random
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.dummy import DummyRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error
from backend.analytics.features import FEATURES, features
from simulator.engine import initial, advance


def dataset():
    rows = []
    for day in range(100):
        s = initial(day)
        rng = Random(day)
        s["settings"].update(
            weather=rng.choice([False, True]), closed_until=rng.randrange(30)
        )
        for f in s["flights"]:
            if f["status"] == "Scheduled":
                f["scheduled"] += rng.randrange(20)
        pending = {}
        for _ in range(380):
            for f in s["flights"]:
                if f["status"] == "Waiting" and s["tick"] % 9 == 0:
                    pending.setdefault(f["id"], []).append(features(s, f))
                if f["status"] == "Taxi in" and f["id"] in pending:
                    rows.extend([[day, *x, f["delay"]] for x in pending.pop(f["id"])])
            advance(s)
    return pd.DataFrame(rows, columns=["day", *FEATURES, "delay"]).dropna()


def scores(model, d):
    predicted = model.predict(d[FEATURES])
    return {
        "MAE_min": float(mean_absolute_error(d.delay, predicted)),
        "RMSE_min": float(np.sqrt(mean_squared_error(d.delay, predicted))),
    }


if __name__ == "__main__":
    data = dataset()
    data.to_csv(ROOT / "datasets/simulated-waits.csv", index=False)
    train, val, test = (
        data[data.day < 70],
        data[(data.day >= 70) & (data.day < 85)],
        data[data.day >= 85],
    )
    baseline = DummyRegressor(strategy="median").fit(train[FEATURES], train.delay)
    candidates = [
        RandomForestRegressor(
            n_estimators=48, max_depth=d, random_state=42, n_jobs=1
        ).fit(train[FEATURES], train.delay)
        for d in (5, 10)
    ]
    model = min(candidates, key=lambda m: scores(m, val)["MAE_min"])
    report = {
        "label": "SIMULATED DATA",
        "version": "surface-wait-1",
        "rows": len(data),
        "test_rows": len(test),
        "median_baseline": scores(baseline, test),
        "forest_test": scores(model, test),
        "depth": model.max_depth,
        "validation": scores(model, val),
        "train_days": "0–69",
        "validation_days": "70–84",
        "test_days": "85–99",
    }
    folder = ROOT / "ai-engine"
    joblib.dump(model, folder / "surface-wait.joblib", compress=3)
    (folder / "evaluation.json").write_text(json.dumps(report, indent=2))
    print(report)
