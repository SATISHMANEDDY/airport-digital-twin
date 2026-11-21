# Verification report · 20 November 2026

## Executed locally

| Check | Result |
|---|---|
| TypeScript compile and Next.js production build | Passed. Installed dependencies with npm, built production assets, served those assets to Chromium. |
| Python automated suite | Nine tests passed on SQLite and nine on a real PostgreSQL 18.7 instance. Same suite, two database configurations. |
| Simulation invariants | Four seeds × 450 ticks. Independent runs compared frame by frame. Exclusive occupancy/reservation, size compatibility, one taxi movement and schedule completion checked. |
| API, authentication and persistence | Authenticated requests, rejected cross-origin mutation/socket, role checks, threshold edit, logout, illegal speed, atomic projection, stored frame equality and simulated service restart checked. |
| Model and allocation | Trained, serialized and loaded a forest. API inference produced an estimate and three sensitivities. OR-Tools enforced eligible distinct stands; approval persisted preferences and a stale decision returned 409. |
| Scenario isolation | Demand surge changed terminal queues; an experiment preserved the live source frame. |
| Browser | Real headless Chromium, Next.js, FastAPI, WebSockets and PostgreSQL. Sign-in, WebGL scene, object picked by pointer, conflict/withdraw, start/pause, search, delay, camera reset, lighting, automatic WebGL-unavailable fallback, 2D surface, scenario comparison/discard, monitoring, prediction, plan rejection/approval and historical seek exercised. |
| Deployment assets | Local and cloud Compose configurations parsed with Compose v2.39.4. Terraform formatted and provider downloaded. Provider schema validation blocked by unavailable Unix-domain socket. Container startup and AWS remain unverified. |

## Performance

Academic targets for one local client: median state read under 100 ms, command-to-WebSocket under 250 ms, snapshot query under 20 ms, at least 30 visible frames/s and at least 100 pure simulation transitions/s. The renderer counter is measured from Three.js frames in headless software WebGL; repeat on the presentation laptop with its own GPU. Measurements do not establish a production service-level objective.

See benchmark.json for measured values and scope. The clock throughput microbenchmark excludes database commits and transport. The socket benchmark includes the command POST, durable commit and socket notification for 30 requests. REST and database tests run in process on a temporary SQLite database. Peak RSS is the benchmark Python process; it excludes browser, model inference and PostgreSQL memory. Browser tests used a real TCP connection and PostgreSQL. No WAN or multi-user load test was performed.

## Reproduce

From the project root with the virtual environment activated:

```bash
python -m pip install -r backend/requirements.txt httpx playwright
python -m unittest discover -s tests -v
python tests/benchmark.py
python -m playwright install chromium
```

The default unit suite uses temporary SQLite files when DATABASE_URL is unset. To exercise PostgreSQL, point DATABASE_URL at a dedicated empty **test** database. Tests generate test users, sessions and operational rows. To run the browser suite, start the FastAPI server with a private test passphrase, build/start the frontend at localhost:3000 and run `python tests/browser.py` with the same OPERATOR_PASSWORD in the test shell. Use a fresh database. Browser interactions intentionally change the test simulation. Set SCREENSHOT_DIR to choose where the resulting screenshot goes. CHROME_BIN can point to an already installed Chromium executable. A clean-host workflow is in .github/workflows/check.yml; remote GitHub Actions execution was not performed.

## Interpretation

A passing build verifies compilation. The browser run additionally confirms that the delivered renderer opens and can pick a real mesh. Frame counts vary by host and camera position. Verify Docker startup, cloud HTTPS, remote logs, backups and teardown on the intended infrastructure before presenting those parts as deployed.

### Local bench measurements

| Measurement | Observed value |
|---|---:|
| State GET, median | 1.56 ms |
| Command through committed WebSocket update, median | 98.97 ms |
| Indexed frame read, median | 0.51 ms |
| Pure engine transitions | 98,662/s |
| Peak Python benchmark memory | 79.8 MiB |
| Three.js renderer, sampled two-second interval | 59 FPS |
| Browser animation callbacks, separate 30-frame interval | 60 FPS |

The same run verified the automatic 2D fallback by starting a fresh signed-in page with WebGL context creation disabled. The screenshot is from the working 3D view.
