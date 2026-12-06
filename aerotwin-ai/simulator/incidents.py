def evaluate(s):
    active = {}

    def add(key, severity, resource, description, action):
        active[key] = (severity, resource, description, action)

    if s["alerts"]:
        add(
            "gate",
            "high",
            "G3",
            "Conflicting gate requests",
            "Review the second request before releasing it.",
        )
    for f in s["flights"]:
        if f["delay"] >= s["thresholds"]["delay"] and f["status"] != "Departed":
            add(
                "delay-" + f["id"],
                "amber",
                f["id"],
                "Delay threshold exceeded",
                "Review turnaround or allocate a free stand.",
            )
    for zone, count in s["zones"].items():
        if count >= s["thresholds"]["queue"]:
            add(
                "queue-" + zone,
                "amber",
                zone,
                "Passenger queue above threshold",
                "Compare a capacity-change scenario.",
            )
    opts = s["settings"]
    if not opts["belt"]:
        add(
            "belt",
            "high",
            "Sorting",
            "Conveyor unavailable",
            "Inspect sorting backlog.",
        )
    if not s["vehicle"]["available"]:
        add(
            "tug",
            "high",
            "TUG-1",
            "Ground unit unavailable",
            "Review equipment capacity.",
        )
    if opts["closed_until"] > s["tick"]:
        add(
            "runway",
            "high",
            "Runway",
            "Simulated closure active",
            "Hold new movements.",
        )
    if opts["demand"] > 5:
        add(
            "demand",
            "amber",
            "Check-in",
            "Passenger demand surge",
            "Inspect checkpoint capacity.",
        )
    records = s["incidents"]
    for k in list(records):
        if k not in active:
            del records[k]
    for key, (severity, resource, description, action) in active.items():
        if key not in records:
            records[key] = dict(
                id=key,
                severity=severity,
                resource=resource,
                description=description,
                action=action,
                time=s["time"],
                status="Open",
            )
