FEATURES = [
    "queue_ahead",
    "occupied_stands",
    "taxi_busy",
    "weather_hold",
    "closure_remaining",
    "elapsed_wait",
    "next_turnaround",
]


def features(s, f):
    waiting = [a["id"] for a in s["flights"] if a["status"] == "Waiting"]
    return [
        waiting.index(f["id"]),
        sum(bool(g["occupant"] or g["reserved"]) for g in s["gates"]),
        int(bool(s["movement"])),
        int(s["settings"]["weather"]),
        max(0, s["settings"]["closed_until"] - s["tick"]),
        s["tick"] - f["scheduled"],
        min(
            [
                max(0, a["ready"] - s["tick"])
                for a in s["flights"]
                if a["status"] == "Turnaround"
            ]
            or [0]
        ),
    ]
