# Academic project report

## Problem and objective

Airport resources influence each other. A delayed turnaround can hold a gate while arriving aircraft wait, and reduced staffing can grow terminal queues. AeroTwin AI lets a student demonstrate these dependencies, quantify a disruption and inspect which events produced an outcome. All observations are **SIMULATED DATA**.

## Method and implementation

The prototype combines a deterministic surface dispatcher, relational state, a browser-rendered 3D scene, supervised regression, constraint-based allocation and isolated experiments. Model assumptions are small enough to verify with an ordinary laptop. The reference airport supplies the geographical identity; procedural geometry keeps the model independent of official infrastructure.

A transaction commits state before publication. The same revision identifies the displayed situation, a historical frame and the inputs to an analysis. Restarting the API reloads the last committed frame. Selecting a different experiment never moves the live clock. Machine learning estimates the total synthetic gate wait, while the solver suggests compatible stands. The operator owns the decision to approve a suggestion.

## Evidence and findings

Compare the fixed-median baseline with the fitted forest in MODEL.md. Use TESTING.md for measured latency and a reproducible browser demonstration. Passenger surge and checkpoint reduction produce observable queue growth under constrained capacity. A closure can delay new movements while the current movement clears. Effects depend on which frame is chosen, the seed and the experiment horizon.

## Limitations and research extensions

This prototype models one movement token and aggregate queue counts. Gate changes affect preferred dispatch, with first-available fallback if a stand becomes unusable. The optimizer handles a single allocation horizon. Actual aircraft separations, airline schedules, licensed sensor feeds, terminal floor plans and weather observations would require independent authorization, validation and a different operational model. No real-world performance claims follow from these synthetic results.

## Five-minute live demonstration

| Time | Operator action | Evidence to show |
|---|---|---|
| 0:00–0:35 | Sign in. Reset seed 42, nine flights, demand 3. Open Surface. | SIMULATED DATA, six modeled stands and the starting revision. |
| 0:35–1:10 | Start at 1×. Rotate and select a moving aircraft. Toggle day/night. | Backend timestamps advance; selected flight identifies its status and gate. |
| 1:10–1:50 | Restart if needed. Pause between ticks 5 and 19 with SIM-104 waiting. Predict its gate wait. | Estimate in minutes, model version and input sensitivities. |
| 1:50–2:25 | Open Optimization. Generate a suggestion and approve it while paused. | Compatible free gate, recorded operator decision and updated preferences. |
| 2:25–3:00 | In Flights select a turnaround flight and add five minutes. Open Incidents and acknowledge the delay. Inject/withdraw a G3 conflict. | Flight history, alert timestamp and severity, and unchanged physical stand exclusivity. |
| 3:00–3:40 | Run Demand surge for 120 ticks and inspect both columns. Discard. | Diverging queues with an unchanged source revision on the paused baseline. |
| 3:40–4:25 | Resume at 4×. Visit Passengers, Baggage and Equipment. Pause, then seek in Replay. | Stored sensor history, queue stages, tug task and earlier assignments. |
| 4:25–5:00 | Open Monitoring. With the clock paused, record the revision, restart the API, sign in again and compare. | Database read timing, persistent frame, testing report and limitations. |

For a Compose demo use `docker compose restart api`. Wait for health before signing in. The session cookie becomes invalid after an API restart. Run automated tests before a timed presentation so the audience can inspect the results.

## Viva questions

1. **What makes this a digital twin?** The backend maintains a resource model that advances through events. A committed frame updates the same aircraft and gate identities visible in the browser.
2. **Why WebSockets?** One persistent connection lets the backend send changing revisions. A new connection starts with a complete frame.
3. **Why a single worker?** One writer owns the clock and transaction order. Multiple workers would need a distributed clock or a dedicated simulation worker.
4. **How is a gate collision avoided?** Dispatch filters incompatible, occupied, reserved, conflicted and buffered stands. The movement token serializes travel on shared paths.
5. **How do two experiments stay comparable?** Both copy the same committed source state and seed and run for the same horizon. Only the specified disruption differs initially.
6. **Why split by simulated day?** Nearby observations can come from one aircraft waiting in a queue. Keeping entire days together reduces leakage.
7. **What does MAE mean here?** It is the average absolute difference in minutes between the predicted and observed synthetic waiting time.
8. **Can the optimizer act without approval?** It returns suggestions. A decision endpoint checks the revision and saves preferences only on operator approval.
9. **Why use PostgreSQL and snapshots?** Relational rows support constraints and inspection. Frames provide exact replay cuts across multiple resources, including several decisions at one clock tick.
10. **How does this reach AWS?** Terraform describes a small EC2 deployment. Compose runs the same application behind HTTPS, with S3 and CloudWatch supporting artifact storage and logs.

## Presentation outline

1. Problem, academic scope and airport reference.
2. Verified facts versus modeling assumptions.
3. System architecture and state ownership.
4. Surface geometry, interactions and event synchronization.
5. Flight lifecycle, gate rules and terminal resources.
6. Synthetic dataset, chronological evaluation and sensitivities.
7. OR-Tools allocation and human approval.
8. Live baseline versus isolated disruption.
9. Replay, security, measured test results and cost.
10. Demonstration findings, limitations and next validation steps.
