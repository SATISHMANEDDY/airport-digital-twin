from copy import deepcopy
from simulator.engine import advance


def metrics(s):
    return {
        "completed departures": sum(f["status"] == "Departed" for f in s["flights"]),
        "waiting aircraft": sum(f["status"] == "Waiting" for f in s["flights"]),
        "total delay (min)": sum(f["delay"] for f in s["flights"]),
        "queued passengers": sum(s["zones"].values()),
        "loaded bags": s["baggage"]["loaded"],
    }


def experiment(source, kind, horizon):
    baseline = deepcopy(source)
    branch = deepcopy(source)
    opts = branch["settings"]
    if kind == "Runway closure":
        opts["closed_until"] = source["tick"] + 180
    elif kind == "Demand surge":
        opts["demand"] *= 3
    elif kind == "Checkpoint reduction":
        opts["capacity"] = 1
    elif kind == "Baggage fault":
        opts["belt"] = False
    elif kind == "Ground equipment fault":
        branch["vehicle"]["available"] = False
    elif kind == "Fewer gates":
        opts["gates"] = 3
    elif kind == "Weather":
        opts["weather"] = True
    elif kind == "Delayed arrival":
        f = next((f for f in branch["flights"] if f["status"] == "Scheduled"), None)
        if f is None:
            raise ValueError("Restart or select a snapshot with a scheduled arrival")
        f["scheduled"] += 30
    else:
        raise ValueError("Unknown experiment")
    for i in range(horizon):
        advance(baseline)
        advance(branch)
    from simulator.incidents import evaluate

    evaluate(branch)
    affected = [
        a["id"] for a, b in zip(branch["flights"], baseline["flights"]) if a != b
    ]
    return {
        "source_revision": source["revision"],
        "baseline": metrics(baseline),
        "scenario": metrics(branch),
        "incidents": list(branch["incidents"].values()),
        "affected": affected,
        "kind": kind,
        "ticks": horizon,
        "label": source["label"],
    }
