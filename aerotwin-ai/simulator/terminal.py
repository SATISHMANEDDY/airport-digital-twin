from random import Random


def setup(s):
    s["zones"] = {"Check-in": 0, "Security": 0, "Boarding": 0}
    s["baggage"] = {
        "intake": 0,
        "sorting": 0,
        "loading": 0,
        "loaded": 0,
        "unloading": 0,
        "transfer": 0,
    }
    s["vehicle"] = {"id": "TUG-1", "x": -33, "z": 20, "task": None, "available": True}
    s["settings"] = {
        "demand": 3,
        "capacity": 4,
        "belt": True,
        "weather": False,
        "closed_until": 0,
        "gates": 6,
    }
    s["preferences"] = {}
    s["incidents"] = {}
    s["thresholds"] = {"delay": 5, "queue": 30}


def process(s):
    opts, z, b, v = s["settings"], s["zones"], s["baggage"], s["vehicle"]
    arrivals = Random(s["seed"] + 31 * s["tick"]).randint(0, opts["demand"] * 2)
    departing = sum(f["status"] == "Turnaround" for f in s["flights"])
    z["Boarding"] -= min(z["Boarding"], departing * 2)
    for source, dest, capacity in (
        ("Security", "Boarding", opts["capacity"]),
        ("Check-in", "Security", 5),
    ):
        count = min(z[source], capacity)
        z[source] -= count
        z[dest] += count
    z["Check-in"] += arrivals
    unload = min(b["unloading"], 3 if v["available"] else 0)
    b["unloading"] -= unload
    b["transfer"] += unload
    transferred = min(b["transfer"], 2 if opts["belt"] else 0)
    b["transfer"] -= transferred
    b["intake"] += arrivals + transferred
    for source, dest, capacity in (
        ("loading", "loaded", departing * 2 if v["available"] else 0),
        ("sorting", "loading", 5),
        ("intake", "sorting", 5),
    ):
        count = min(b[source], capacity if opts["belt"] else 0)
        b[source] -= count
        b[dest] += count
    if v["available"]:
        if v["task"] is None:
            active = [f for f in s["flights"] if f["status"] == "Turnaround"]
            if active:
                g = next(
                    g
                    for g in s["gates"]
                    if g["id"] == active[s["tick"] % len(active)]["gate"]
                )
                v["task"] = {
                    "flight": g["occupant"],
                    "target": g["x"],
                    "returning": False,
                }
        if v["task"]:
            task = v["task"]
            delta = task["target"] - v["x"]
            v["x"] += max(-2, min(2, delta))
            if v["x"] == task["target"]:
                if task["returning"]:
                    v["task"] = None
                else:
                    task.update(target=-33, returning=True)
