# AeroTwin AI

**An Intelligent Cloud-Based Digital Twin for Real-Time Airport Operational Monitoring, Predictive Analytics, and Resource Optimization**

A runnable, single-airport academic control room. Select a 3D aircraft, pause its authoritative clock, inspect a delay, compare an experiment, and replay a committed frame. The React application receives the same simulation used by the machine learning and optimization APIs. Every operation and measurement is **SIMULATED DATA**.

![Actual control room running against FastAPI](docs/control-room.png)

## Start on Windows with Docker Desktop

1. Extract the whole ZIP. Open PowerShell in the extracted folder containing `docker-compose.yml`. Start Docker Desktop in Linux container mode. Install Python 3 if the Windows `py` launcher is unavailable.
2. Run these commands once.

```powershell
py -3 scripts/setup_env.py
notepad .env
docker compose up --build -d --wait
docker compose ps
Invoke-RestMethod http://localhost:8000/api/health
```

3. Copy the value after `OPERATOR_PASSWORD=` from your private .env file. Open http://localhost:3000 and select **Operator**. Paste the passphrase into the sign-in form.
4. Click **Start**. The synthetic clock advances ten seconds per tick. At 1×, each tick takes approximately one wall-clock second. Choose **Flights**, select SIM-100, and extend turnaround by five minutes. Open **Incidents** to acknowledge the resulting alert.
5. To try a prediction quickly, restart with nine flights and seed 42. Start at 1×, open **Predictions**, and pause when a waiting flight appears (around tick 5). Predict the wait, then open **Optimization**. Generate a plan and approve or reject it.
6. Stop the containers with `docker compose down`. Run `docker compose up -d --wait` to resume the saved session. The database uses a named volume. A simulation restart begins a new seeded session and preserves earlier frames.

The database port stays inside Compose. Your existing Windows PostgreSQL on port 5432 can keep running.

## Run from source without Docker

Use Python 3.12 and Node.js 22 LTS. From the extracted root, in PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r backend/requirements.txt httpx
.\.venv\Scripts\python scripts/setup_env.py
notepad .env
.\.venv\Scripts\python -m uvicorn backend.main:app --env-file .env --host 127.0.0.1 --port 8000
```

If .env already exists, reuse it. Without DATABASE_URL, the source-mode backend creates aerotwin.sqlite3 for quick local exercises. For your installed PostgreSQL, create a dedicated database owned by your demo account, then add a URL to .env before starting. Format: `DATABASE_URL=postgresql://USER:URL_ENCODED_PASSWORD@localhost:5432/DATABASE`. Schema migrations run at startup. Use a separate empty database for tests.

Open a second PowerShell window in the extracted root:

```powershell
cd frontend
npm ci
npm run dev -- --hostname 127.0.0.1
```

Open **http://localhost:3000**. The configured browser origin matters. Using the numeric address in the browser needs a corresponding UI_ORIGIN and API URL.

On Linux/macOS use `python3 -m venv .venv`, `source .venv/bin/activate`, and `python` in place of the Windows interpreter path. With the environment active, use the same npm commands.

## Verification

```powershell
.\.venv\Scripts\python -m unittest discover -s tests -v
.\.venv\Scripts\python tests/benchmark.py
cd frontend
npm ci
npm run check
npm run build
```

The backend serves OpenAPI at http://localhost:8000/docs. See [testing](docs/TESTING.md) for browser verification and measured results.

## Repository guide

| Directory | Purpose |
|---|---|
| frontend/src/app | App Router page, responsive console, sign-in, control panel |
| frontend/src/components | Three.js geometry, smooth camera, 2D map, experiments, trends and replay |
| frontend/src/lib | Typed browser contract and authenticated API helper |
| backend | FastAPI, role checks, journal, relational projections, Alembic migrations |
| simulator | Seeded aircraft dispatch, service road, queues, bags, incidents and isolated experiments |
| ai-engine and datasets | Reproducible training program, synthetic CSV, model artifact, measured evaluation |
| backend/analytics | Shared features for training/inference and OR-Tools gate solver |
| tests and scripts | Automated checks, local credentials, benchmarks and EC2 startup |
| infrastructure | Terraform, Caddy HTTPS and CloudWatch Compose overlay |

[Architecture and database](docs/DESIGN.md) · [Model report](docs/MODEL.md) · [AWS guide](docs/AWS.md) · [Development tracker](docs/DEVELOPMENT_PROGRESS.md) · [Project report, demo and viva](docs/ACADEMIC.md)

## Common setup issues

| Symptom | Fix |
|---|---|
| dockerDesktopLinuxEngine pipe missing | Open Docker Desktop and wait for Engine running. Verify with docker info. Source mode works independently. |
| Database password authentication fails with an existing volume | Restore its original POSTGRES_PASSWORD in .env or rotate the database role password using an authorized database session. |
| Login returns a network error | Test /api/health, compare the browser hostname to UI_ORIGIN and NEXT_PUBLIC_API_URL, and rebuild the frontend after changing its public API URL. |
| No aircraft moving | Check Stream connected and Start. The schedule ends after the final departure. Restart creates another schedule. |
| No gate plans or predictions | An arrival must be waiting. Pause while another aircraft is taxiing and a later arrival is queued. |
| Expired recommendation | Pause, regenerate the plan, and decide against that revision. |
| WebGL initialization fails | The fallback shows a synchronized 2D surface. Check browser hardware acceleration to return to 3D. |
| Port 3000 or 8000 is in use | Stop the other development server or update port bindings and both browser origins consistently. |
