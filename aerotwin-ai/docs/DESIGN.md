# Design and operating contract

## Reference and assumptions

The Prime Minister's Office identifies Alluri Sitarama Raju International Airport at Bhogapuram, Andhra Pradesh, and records its inauguration on 1 August 2026. The project uses the name and regional reference. Source: [PIB official photo record](https://www.pib.gov.in/ShowAlbum.aspx?albumid=227001&lang=1&reg=48).

All coordinates, six stands, model runway markings, terminal dimensions, airlines, aircraft classes, service roads, passenger counts, schedules and sensors are fictional. The epoch represents a repeatable laboratory clock. It does not describe airport activity on that date. No airport credentials, restricted plans or official feeds are used.

## Walk through one movement

A digital twin here means a model whose displayed objects reflect a separately maintained operational state. In simulator/engine.py an arrival requests a stand. The dispatcher checks size compatibility, occupancy, buffer expiry, active requests and the taxi movement token. It reserves the stand, advances along a four-segment polyline, then records occupancy at arrival. Only one aircraft moves on the shared surface at a time. During departure the stand stays protected until the movement finishes, followed by four ticks of buffer. This conservative simplification trades throughput for an easily auditable demonstration.

FastAPI accepts an authenticated command. One process serializes changes and commits flight rows, gate rows, sensor values, source events, audit and a revisioned frame in one database transaction. After commit, a WebSocket listener sends the latest revision to each connected browser. A slow client can skip intermediate frames. Replay retains each committed frame. A fresh WebSocket sends a complete current frame on connection.

React Three Fiber turns React descriptions of meshes, materials and lights into a Three.js scene. Three.js uses the browser GPU to project that scene through a camera. Only the backend chooses where an aircraft is going. The client eases between received coordinates and angles. Camera orbit, layer visibility, day/night lighting and selection are local display preferences. A packet delay can affect smoothness but cannot assign a stand.

```mermaid
flowchart TD
  A["Operator or clock"] --> B["FastAPI and simulation"]
  B --> C["Transactional journal"]
  C --> D["Committed frame"]
  D --> E["WebSocket"]
  E --> F["Dashboard and 3D"]
  C --> G["Historical replay"]
  D --> H["Isolated scenario copies"]
  D --> I["Prediction and optimization"]
```

## Data ownership

```mermaid
erDiagram
  AIRPORTS ||--o{ TERMINALS : contains
  TERMINALS ||--o{ PASSENGER_ZONES : hosts
  SIMULATION_SESSIONS ||--o{ FLIGHTS : schedules
  SIMULATION_SESSIONS ||--o{ GATES : models
  SIMULATION_SESSIONS ||--o{ FRAMES : records
  FRAMES ||--o{ SENSOR_READINGS : samples
  FRAMES ||--o{ FLIGHT_EVENTS : orders
  FRAMES ||--o{ GATE_ASSIGNMENTS : snapshots
  FRAMES ||--|| OPERATIONS : audits
  FRAMES ||--o{ ANALYSIS_RESULTS : anchors
```

Current aircraft, passenger zones, bags, equipment and alerts have separate projections. Per-session flight IDs are scoped by session. A new session can reuse SIM-100. Frames carry a global increasing revision, simulated UTC timestamp and per-session tick. Several operator decisions can share a tick. Revision is the replay cursor. The UI formats UTC in Asia/Kolkata. Results of scenario runs, predictions and stand suggestions share an analysis-results table with a kind discriminator and source revision. Replay stores complete frames for simplicity; larger deployments would need retention, checkpointing and incremental events.

## Operational definitions

- Waiting delay is elapsed whole minutes from the synthetic arrival slot until taxi-in starts. The manual delay button extends turnaround and adds five minutes to the flight delay display. The prediction target freezes at taxi assignment.
- Gate utilization is occupied ticks divided by elapsed session ticks. A reservation and a turnaround buffer each keep a gate unavailable without counting as occupancy.
- Each tick adds seeded passengers, moves people between check-in, security and boarding using capacity limits, and transfers bags between queues. Unloading follows incoming stand arrival. The tug has a backend-assigned flight task and moves along the service road. Bags and passengers are modeled as counts.
- An injected G3 conflict represents two competing requests. Both aircraft never occupy the same gate. Clearing the request releases the hold. Separate threshold and equipment conditions are evaluated from state, keyed by resource and deduplicated. Acknowledgment and resolution are operator decisions; the previous frames retain their history.
- Experiments deep-copy a committed frame twice, apply the disruption to one copy, advance both for an equal number of ticks, and compare metrics and affected flights. Runway closure lasts 180 ticks (30 simulated minutes); active movements are allowed to clear. Discard removes the displayed result. The research audit retains the result record.
- OR-Tools chooses a one-to-one match among presently eligible stands and waiting flights. Conflicts, aircraft size and buffers are hard constraints. The objective rewards service and older requests and penalizes transfer distance and preference changes. Approval sets dispatch preferences. Rechecking against a revision prevents an old suggestion from overwriting a later decision.

## API guide

All operational routes require the HTTP-only session cookie. Login, health and the schema are public. The frontend sends cookies with requests. The WebSocket handshake checks both origin and session. See [complete request schema](openapi.json) and the interactive /docs page.

| Route | Contract |
|---|---|
| POST /api/login and /api/logout | Sign in with role and passphrase, or revoke the session |
| GET /api/airport/state | Complete current frame including flights, gates, positions, resources and thresholds |
| POST /api/simulation | action = start, pause, speed, restart, conflict or delay. Restart accepts seed, volume and demand |
| GET /api/flights and /api/flights/{id} | Current flights or detail with ordered event history for the session |
| GET /api/gates and /api/gates/{id} | Gate capability, occupancy, reservation and buffer |
| GET /api/replay-periods | Session IDs, UTC time bounds and first/last revisions for the period selector |
| GET /api/events and /api/replay/{revision} | Latest 40 event summaries or an exact persisted snapshot |
| GET /api/metrics and /api/metrics/trends | Branch-comparable metrics and last 90 frames of passenger samples |
| POST /api/scenarios | kind and horizon (1–360 ticks); returns two sets of metrics, incidents and affected flights |
| POST /api/predictions/delay | Waiting flight ID; returns estimate, model version, simulated timestamp and feature sensitivities |
| POST /api/optimization/gates and /api/optimization/decision | Compute a stand plan, then approve or reject it using its revision and weights |
| GET /api/alerts and POST /api/alerts/{id}/decision | Read conditions, mark Acknowledged or Resolved |
| POST /api/settings | Administrator-only delay and queue thresholds |
| GET /api/monitoring | Actual database dialect, latest saved revision, snapshot read latency and clock health |
| WS /ws/airport | Authenticated full-frame stream, revision ordered, best-effort latest delivery |

Typical errors are 401 for missing/expired session, 403 for disallowed role/origin, 404 for unknown resource, 409 for invalid operational state and 422 for malformed input. One Uvicorn worker is required. Credentials are hashed using salted scrypt. Generate unique secrets and serve public deployments through HTTPS. Operator and administrator accounts represent shared laboratory roles. In-memory sessions expire after eight hours and are invalidated at server restart. Login attempts are throttled per client address. For a larger deployment, use individual identities, SSO, shared session storage, proxy-aware limits, database backups and retention.
