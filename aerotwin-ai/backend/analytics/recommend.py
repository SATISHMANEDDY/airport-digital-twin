from simulator.engine import compatible
from ortools.sat.python import cp_model


def recommend(s, change, walk):
    waiting = [f for f in s["flights"] if f["status"] == "Waiting"]
    eligible = [
        g
        for g in s["gates"][: s["settings"]["gates"]]
        if not g["occupant"]
        and not g["reserved"]
        and g["available_at"] <= s["tick"]
        and all(a["resource"] != g["id"] for a in s["alerts"])
    ]
    if not eligible or not waiting:
        return []
    model = cp_model.CpModel()
    picks = {}
    costs = []
    for i, f in enumerate(waiting):
        for j, g in enumerate(eligible):
            p = picks[i, j] = model.new_bool_var(f["id"] + g["id"])
            if not compatible(f, g):
                model.add(p == 0)
            # More waiting time gives a higher priority when multiple flights compete.
            cost = walk * abs(g["x"]) + change * int(
                s["preferences"].get(f["id"], g["id"]) != g["id"]
            )
            costs.append(
                p * (cost - 10000 - min(1000, s["tick"] - f["scheduled"]) * 10)
            )
        model.add(sum(picks[i, j] for j in range(len(eligible))) <= 1)
    for j in range(len(eligible)):
        model.add(sum(picks[i, j] for i in range(len(waiting))) <= 1)
    model.minimize(sum(costs))
    solver = cp_model.CpSolver()
    solver.parameters.num_search_workers = 1
    status = solver.solve(model)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return []
    return [
        {
            "flight": waiting[i]["id"],
            "gate": eligible[j]["id"],
            "reason": "Free, outside its turnaround buffer, without an active conflict. Objective uses queue wait, walking distance and preference-change penalty.",
        }
        for (i, j), p in picks.items()
        if solver.value(p)
    ]
