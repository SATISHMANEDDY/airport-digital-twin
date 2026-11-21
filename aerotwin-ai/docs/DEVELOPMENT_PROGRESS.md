# AeroTwin AI development progress · 20 November 2026

Current milestone: integrated local academic demonstration. Stage 17 remains IN PROGRESS. The input ZIP had three files: a README and two frontend components. It had a six-stand scene, orbit controls, a local selection readout and a preset conflict switch. The implementation retained that interaction design and fictional runway/stands, replaced static aircraft and metrics with committed frames, and added the complete project scaffolding.

## Reproduction commands

Run from the project root unless specified. These codes are used in the stage record. Dependency installation and expected startup behavior are in README.md.

- **UI** — in frontend: `npm ci`, `npm run check`, `npm run build`, `npm start -- --hostname 127.0.0.1`.
- **API** — `python -m pip install -r backend/requirements.txt httpx`, `python -m uvicorn backend.main:app --env-file .env`. Verified equivalent API startup with exported environment variables. One worker.
- **T** — `python -m unittest discover -s tests -v`. Executed on SQLite and PostgreSQL. See TESTING.md.
- **B** — `python tests/browser.py` with both services running and matching OPERATOR_PASSWORD. Browser run captures docs/control-room.png.
- **M** — `python ai-engine/train.py`. Generates synthetic CSV, trained artifact and evaluation.json.
- **P** — `python tests/benchmark.py`. Results recorded in benchmark.json.
- **C** — `docker compose config --quiet` and `docker compose -f docker-compose.yml -f infrastructure/cloud-compose.yml config --quiet`. Executed with the standalone Compose CLI.
- **I** — in infrastructure/terraform: `terraform fmt`, `terraform init -backend=false`, `terraform validate`. Validation attempted. No apply.

## Stage record

| Stage / status | Files created or changed | Implemented behavior | Executed checks and remaining work |
|---|---|---|---|
| 1 · TESTED | README.md, frontend/package.json, package-lock.json, tsconfig.json, .env.example | Structured monorepo, pinned frontend dependency tree and private env bootstrap | UI/API. Clean Windows install remains a host-specific retest. |
| 2 · TESTED | frontend/src/app/{layout.tsx,page.tsx,style.css}, frontend/src/lib/twin.ts | Authenticated metrics, inspector, navigation and controls | UI/B. Check narrow screens on physical devices. |
| 3 · TESTED | frontend/src/components/AirportScene.tsx | Procedural terminal, runway, taxiway, tower, gates, aircraft, vehicle; lighting, selection, focus and layers | UI/B. See screenshot and measured renderer data. |
| 4 · TESTED | backend/{schema.py,store.py,operations_schema.py,projections.py}, backend/migrations, alembic.ini | PostgreSQL/SQLite migrations, historical frames, normalized state and audit | API/T on both engines. Production retention and restore drill pending. |
| 5 · TESTED | simulator/{engine.py,terminal.py} | Deterministic clock, seed, volume, demand, aircraft lifecycle and constraints | T/P. Single shared taxi token limits concurrency intentionally. |
| 6 · TESTED | backend/main.py, frontend/src/app/page.tsx | Session-checked WebSocket, revision ordering and reconnect | T/B. Single-process latest-frame delivery. |
| 7 · TESTED | simulator/engine.py, frontend/src/app/page.tsx | Flight search, sort, delay, gate detail, usage and ordered history | T/B. Fictional one-terminal schedule. |
| 8 · TESTED | simulator/terminal.py, frontend/src/components/{Analysis.tsx,AirportScene.tsx} | Queue counters/trends, baggage stages, live vehicle task and position | T/B exercise queue divergence, passenger trends, baggage and equipment panels. Equipment trajectories lack exhaustive checks. |
| 9 · TESTED | ai-engine/train.py, backend/analytics/features.py, ai-engine/evaluation.json, datasets/simulated-waits.csv | Seeded generation, day-group split, tuned forest, baseline, persisted inference | M/T/B. Synthetic-only evaluation. |
| 10 · TESTED | backend/analytics/recommend.py, backend/main.py, frontend/src/components/Analysis.tsx | Size/buffer/conflict eligibility, configurable weights, revision-checked human decision | T/B. Single-horizon dispatch preferences. |
| 11 · TESTED | simulator/incidents.py, simulator/engine.py, backend/main.py | Per-resource incident lifecycle, display/actions, configurable thresholds and audit | T covers seven required conditions and incident deduplication. B covers visible conflict handling. |
| 12 · TESTED | simulator/experiments.py, frontend/src/components/Analysis.tsx | Paired branches from one revision, eight disruptions, affected flights, operator guidance and discard | T/B cover isolated branches and demand/closure examples. |
| 13 · TESTED | backend/store.py, backend/main.py, frontend/src/components/Analysis.tsx | Exact revision lookup, chronological slider, pause, speed and incident inspection | T/B check snapshot equality and seeking. Session periods, revision seeking and a selectable comparison frame are available. |
| 14 · TESTED | backend/access.py, backend/main.py, scripts/setup_env.py | Scrypt, role permissions, secret generation, throttling, origin checks and socket authentication | T/B. Shared lab accounts; individual enterprise identity integration pending. |
| 15 · IMPLEMENTED | Dockerfiles in frontend and backend, docker-compose.yml, .dockerignore | Private PostgreSQL volume, loopback bindings, health checks and ordered startup | C passed. Docker Engine unavailable for image execution here. |
| 16 · TESTED | tests/{test_core.py,test_workflows.py,browser.py,benchmark.py}, .github/workflows/check.yml | Regression, integration and local performance checks | T/B/P. Remote CI and multi-client stress tests pending. |
| 17 · IN PROGRESS | infrastructure/terraform/main.tf, infrastructure/{Caddyfile,cloud-compose.yml}, scripts/cloud_start.sh, docs/AWS.md | EC2/SSM, S3, CloudWatch, HTTPS proxy, cost estimate, rollback and teardown procedure | C/I. Terraform provider socket blocked. AWS approval, DNS, deployment and external health check pending. |
| 18 · TESTED | docs/{DESIGN.md,MODEL.md,TESTING.md,AWS.md,ACADEMIC.md,openapi.json,control-room.png} | Architecture, ER diagram, API contract, model report, test evidence, viva, presentation and demo script | Checked against local implementation. Cloud screenshots await deployment. |

## Integration contracts and next actions

Backend frame revisions are monotonically increasing across sessions. Mutations commit before publication. Store UTC and format IST at the display boundary. The app uses one FastAPI process, one database and one Next.js server. Redis and managed IoT ingestion are outside this release.

Validate on the presentation laptop using README.md. Rehearse the script in ACADEMIC.md with a fresh seed. Before a cloud handoff, execute the Compose stack on Docker Engine, validate Terraform with a provider-capable host, obtain deployment approval, then verify public HTTPS, database backup/restore and CloudWatch receipt. Additional scope includes interval reservation optimization, deeper baggage staffing models, durable user-specific authorization, date-based replay search and larger-load testing.
