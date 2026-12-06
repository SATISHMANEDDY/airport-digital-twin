"use client";
import Analysis from "@/components/Analysis";
import dynamic from "next/dynamic";
import { useState, useEffect, useCallback } from "react";
import {
  Plane,
  RadioTower,
  Activity,
  TriangleAlert,
  Layers3,
  Sun,
  Moon,
  RotateCcw,
  Play,
  Pause,
  ScanLine,
} from "lucide-react";
import { api, request, ist, Twin } from "@/lib/twin";
const AirportScene = dynamic(() => import("@/components/AirportScene"), {
  ssr: false,
  loading: () => <p>Loading surface renderer…</p>,
});
const pages = [
  "Surface",
  "Overview",
  "Flights",
  "Gates",
  "Passengers",
  "Baggage",
  "Equipment",
  "Predictions",
  "Optimization",
  "Scenarios",
  "Incidents",
  "Replay",
  "Monitoring",
  "Settings",
  "Event history",
];
export default function Home() {
  const [s, setState] = useState<Twin | null>(null),
    [connected, connect] = useState(false),
    [auth, sign] = useState(false),
    [ready, loaded] = useState(false);
  const [role, setRole] = useState("operator");
  const [password, pass] = useState(""),
    [error, fail] = useState(""),
    [busy, pending] = useState(false);
  const [selected, select] = useState(""),
    [night, setNight] = useState(true),
    [stands, setStands] = useState(true),
    [aircraft, setAircraft] = useState(true),
    [filter, setFilter] = useState("All"),
    [reset, setReset] = useState(0),
    [query, search] = useState(""),
    [sort, order] = useState(false);
  const [volume, setVolume] = useState(9),
    [demand, setDemand] = useState(3);
  const [detail, details] = useState<{ time: string; message: string }[]>([]);
  const [tab, setTab] = useState("Surface"),
    [seed, setSeed] = useState(42);
  useEffect(() => {
    function restore() {
      const page = decodeURIComponent(window.location.hash.slice(1));
      setTab(pages.includes(page) ? page : "Surface");
    }
    restore();
    window.addEventListener("hashchange", restore);
    return () => window.removeEventListener("hashchange", restore);
  }, []);
  const update = useCallback(
    (v: Twin) =>
      setState((old) => (!old || v.revision >= old.revision ? v : old)),
    [],
  );
  useEffect(() => {
    request("/api/airport/state")
      .then((v) => {
        update(v);
        sign(true);
      })
      .catch(() => {})
      .finally(() => loaded(true));
  }, [update]);
  useEffect(() => {
    if (!auth) return;
    let closed = false,
      timer: ReturnType<typeof setTimeout>,
      socket: WebSocket;
    function open() {
      socket = new WebSocket(api.replace(/^http/, "ws") + "/ws/airport");
      socket.onmessage = (e) => {
        if (!closed) {
          update(JSON.parse(e.data));
          connect(true);
        }
      };
      socket.onclose = () => {
        if (closed) return;
        connect(false);
        request("/api/airport/state").catch((e) => {
          if (!closed && e.message.includes("Sign in")) {
            sign(false);
            setState(null);
          }
        });
        timer = setTimeout(open, 1600);
      };
    }
    open();
    return () => {
      closed = true;
      clearTimeout(timer);
      socket.close();
    };
  }, [auth, update]);
  useEffect(() => {
    if (!s || !selected.startsWith("SIM-")) {
      details([]);
      return;
    }
    let active = true;
    request("/api/flights/" + selected)
      .then((v) => {
        if (active) details(v.events);
      })
      .catch((e) => {
        if (active) fail(String(e));
      });
    return () => {
      active = false;
    };
  }, [selected, s?.revision]);
  async function command(action: string, extra: object = {}) {
    pending(true);
    fail("");
    try {
      update(await request("/api/simulation", { action, ...extra }));
    } catch (e) {
      fail(String(e));
    } finally {
      pending(false);
    }
  }
  const logo = (
    <div className="brand">
      <Plane size={23} /> AeroTwin <b>AI</b>
    </div>
  );
  if (!auth || !s)
    return (
      <main className="login">
        <section>
          {logo}
          <div className="eyebrow">BHOGAPURAM / SIMULATION LAB</div>
          <h1>Operator sign-in</h1>
          <p>
            Use the operator passphrase configured on your simulation server.
          </p>
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              pending(true);
              fail("");
              try {
                await request("/api/login", { password, role });
                update(await request("/api/airport/state"));
                pass("");
                sign(true);
              } catch (err) {
                fail(String(err));
              } finally {
                pending(false);
              }
            }}
          >
            <label>
              Role
              <select value={role} onChange={(e) => setRole(e.target.value)}>
                <option value="operator">Operator</option>
                <option value="administrator">Administrator</option>
              </select>
            </label>
            <label>
              Operator passphrase
              <input
                type="password"
                autoComplete="current-password"
                required
                value={password}
                onChange={(e) => pass(e.target.value)}
              />
            </label>
            <button className="primary" disabled={busy || !ready}>
              Open control room
            </button>
          </form>
          <small>SIMULATED DATA · Academic prototype</small>
          {error && <p role="alert">{error}</p>}
        </section>
      </main>
    );
  const f = s.flights.find((v) => v.id === selected),
    g = s.gates.find((v) => v.id === selected);
  const occupied = s.gates.filter((g) => g.occupant).length;
  const stats = [
    {
      label: "Aircraft on surface",
      v: s.flights.filter((f) => f.x !== null).length,
      icon: Plane,
    },
    {
      label: "Occupied stands",
      v: occupied + " / " + s.gates.length,
      icon: RadioTower,
    },
    {
      label: "Average delay",
      v:
        (s.flights.reduce((n, f) => n + f.delay, 0) / s.flights.length).toFixed(
          1,
        ) + " min",
      icon: Activity,
    },
    { label: "Active conflicts", v: s.alerts.length, icon: TriangleAlert },
  ];
  const controlsDisabled = busy || !connected;
  const flights = s.flights
    .filter((f) =>
      (f.id + " " + f.origin + " " + f.status)
        .toLowerCase()
        .includes(query.toLowerCase()),
    )
    .sort((a, b) => (sort ? b.delay - a.delay : a.id.localeCompare(b.id)));
  return (
    <main>
      <header>
        {logo}
        <div className="status">
          <i className={connected ? "live" : ""} />
          {connected ? "Stream connected" : "Reconnecting"}{" "}
          <span>SIMULATED DATA</span>
          <button
            onClick={async () => {
              try {
                await request("/api/logout", {});
                sign(false);
                setState(null);
                connect(false);
              } catch (e) {
                fail(String(e));
              }
            }}
          >
            Sign out
          </button>
        </div>
      </header>
      <div className="shell">
        <div className="eyebrow">
          BHOGAPURAM &nbsp; / &nbsp; OPERATIONS CONTROL
        </div>
        <div className="headline">
          <h1>Airfield operations</h1>
          <div className="clock">
            {ist(s.time)} <small>IST</small>
            <div>
              {s.running ? "Simulation running" : "Simulation paused"} ·{" "}
              {s.speed}×
            </div>
          </div>
        </div>
        <section className="stats">
          {stats.map(({ label, v, icon: Icon }) => (
            <article key={label}>
              <Icon size={18} />
              <small>{label}</small>
              <strong>{v}</strong>
            </article>
          ))}
        </section>
        <nav>
          {pages.map((t) => (
            <button
              key={t}
              className={tab === t ? "active" : ""}
              onClick={() => {
                setTab(t);
                window.location.hash = encodeURIComponent(t);
              }}
            >
              {t}
            </button>
          ))}
        </nav>
        <div className="workspace">
          <section className="panel">
            <div className="panelhead">
              <h2>
                {tab === "Surface" ? (
                  <>
                    <Layers3 size={18} /> Airport digital twin
                  </>
                ) : (
                  tab
                )}
              </h2>
              {tab === "Surface" && (
                <div>
                  <button
                    aria-label="Toggle day or night"
                    onClick={() => setNight(!night)}
                  >
                    {night ? <Sun size={16} /> : <Moon size={16} />}
                  </button>
                  <button
                    aria-label="Reset camera"
                    onClick={() => {
                      select("");
                      setReset((n) => n + 1);
                    }}
                  >
                    <ScanLine size={16} />
                  </button>
                </div>
              )}
            </div>
            {tab === "Surface" ? (
              <>
                <AirportScene
                  {...{
                    s,
                    selected,
                    select,
                    night,
                    stands,
                    aircraft,
                    filter,
                    reset,
                  }}
                />
                <div className="tools">
                  <label>
                    <input
                      type="checkbox"
                      checked={aircraft}
                      onChange={(e) => setAircraft(e.target.checked)}
                    />{" "}
                    Aircraft
                  </label>
                  <label>
                    <input
                      type="checkbox"
                      checked={stands}
                      onChange={(e) => setStands(e.target.checked)}
                    />{" "}
                    Stands
                  </label>
                  <label>
                    Status{" "}
                    <select
                      value={filter}
                      onChange={(e) => setFilter(e.target.value)}
                    >
                      {["All", "Taxi in", "Turnaround", "Taxi out"].map((a) => (
                        <option key={a}>{a}</option>
                      ))}
                    </select>
                  </label>
                </div>
                <small className="hint">
                  Drag to orbit · Right-drag to pan · Scroll to zoom · Select an
                  aircraft or stand to inspect it
                </small>
              </>
            ) : tab === "Flights" ? (
              <>
                <div className="tools">
                  <input
                    aria-label="Search flights"
                    placeholder="Search flight, origin or status"
                    value={query}
                    onChange={(e) => search(e.target.value)}
                  />
                  <button onClick={() => order(!sort)}>
                    Sort by {sort ? "flight ID" : "delay"}
                  </button>
                </div>
                <div className="table">
                  <table>
                    <thead>
                      <tr>
                        {["Flight", "Status", "Gate", "Delay"].map((x) => (
                          <th key={x}>{x}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {flights.map((f) => (
                        <tr key={f.id}>
                          <td>
                            <button onClick={() => select(f.id)}>{f.id}</button>
                          </td>
                          <td>{f.status}</td>
                          <td>{f.gate || "—"}</td>
                          <td>{f.delay} min</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  {!flights.length && <p>No matching flights.</p>}
                </div>
              </>
            ) : tab === "Gates" ? (
              <div className="gates">
                {s.gates.map((g) => (
                  <button key={g.id} onClick={() => select(g.id)}>
                    <b>{g.id}</b>
                    {s.alerts.some((a) => a.resource === g.id)
                      ? "Conflict · "
                      : ""}
                    {g.occupant ||
                      g.reserved ||
                      (s.tick < g.available_at ? "Buffer" : "Available")}
                  </button>
                ))}
              </div>
            ) : tab !== "Event history" ? (
              <Analysis tab={tab} s={s} />
            ) : (
              <div className="history">
                {[...s.events].reverse().map((v, i) => (
                  <p key={i}>
                    <time>{ist(v.time)}</time> {v.message} {v.resource}
                  </p>
                ))}
              </div>
            )}
          </section>
          <aside>
            <section className="panel compact">
              <div className="eyebrow">INSPECTOR</div>
              <h2>{selected || "Object details"}</h2>
              {f ? (
                <>
                  <p>
                    {f.airline} · {f.aircraft}
                  </p>
                  <p>
                    {f.origin} → {f.destination}
                  </p>
                  <p>
                    {f.status} · {f.gate || "Unassigned"} · {f.delay} min delay
                  </p>
                  <p>
                    Scheduled arrival ·{" "}
                    {ist(
                      new Date(
                        Date.parse(s.time) + (f.scheduled - s.tick) * 10000,
                      ).toISOString(),
                    )}{" "}
                    IST
                    <br />
                    Estimated departure ·{" "}
                    {ist(
                      new Date(
                        Date.parse(s.time) +
                          (f.estimated_departure - s.tick) * 10000,
                      ).toISOString(),
                    )}{" "}
                    IST
                  </p>
                  <button
                    disabled={controlsDisabled || f.status !== "Turnaround"}
                    onClick={() => command("delay", { flight: f.id })}
                  >
                    Delay turnaround 5 min
                  </button>
                  {detail.map((e, i) => (
                    <small key={i}>
                      {ist(e.time)} · {e.message}
                    </small>
                  ))}
                </>
              ) : g ? (
                <>
                  <p>
                    {g.wide_capable
                      ? "Standard and wide aircraft"
                      : "Standard aircraft"}{" "}
                    ·{" "}
                    {Math.round((100 * g.occupied_ticks) / Math.max(1, s.tick))}
                    % session utilization
                  </p>
                  <p>
                    {g.occupant
                      ? "Occupied by " + g.occupant
                      : g.reserved
                        ? "Reserved for " + g.reserved
                        : g.available_at > s.tick
                          ? "Turnaround buffer active"
                          : "Available for assignment"}
                  </p>
                </>
              ) : (
                <p>
                  {selected in s.zones
                    ? selected + " · " + s.zones[selected] + " passengers"
                    : selected === "TUG-1"
                      ? s.vehicle.task
                        ? "Serving " + s.vehicle.task.flight
                        : "Available ground unit"
                      : selected
                        ? "Fictional airfield structure."
                        : "Select an aircraft or gate on the surface, or use the flight and gate lists."}
                </p>
              )}
            </section>
            <section className="panel compact">
              <div className="eyebrow">SIMULATION</div>
              <h2>Clock controls</h2>
              <div className="tools">
                <button
                  className="primary"
                  disabled={controlsDisabled}
                  onClick={() => command(s.running ? "pause" : "start")}
                >
                  {s.running ? <Pause size={15} /> : <Play size={15} />}{" "}
                  {s.running ? "Pause" : "Start"}
                </button>
                <select
                  aria-label="Simulation speed"
                  disabled={controlsDisabled}
                  value={s.speed}
                  onChange={(e) =>
                    command("speed", { speed: Number(e.target.value) })
                  }
                >
                  {[1, 2, 4, 8].map((n) => (
                    <option key={n} value={n}>
                      {n}× speed
                    </option>
                  ))}
                </select>
              </div>
              <div className="tools">
                <label>
                  Seed{" "}
                  <input
                    type="number"
                    min="0"
                    max="999999"
                    value={seed}
                    onChange={(e) => setSeed(Number(e.target.value))}
                  />
                </label>
                <label>
                  Flights{" "}
                  <input
                    type="number"
                    min={4}
                    max={30}
                    value={volume}
                    onChange={(e) => setVolume(Number(e.target.value))}
                  />
                </label>
                <label>
                  Demand{" "}
                  <input
                    type="number"
                    min={1}
                    max={20}
                    value={demand}
                    onChange={(e) => setDemand(Number(e.target.value))}
                  />
                </label>
                <button
                  disabled={controlsDisabled}
                  onClick={() => command("restart", { seed, volume, demand })}
                >
                  <RotateCcw size={14} /> Restart
                </button>
              </div>
            </section>
            <section className="panel compact">
              <div className="eyebrow">INCIDENT CONTROL</div>
              <h2>Gate request conflict</h2>
              <p>
                {s.alerts[0]?.message ||
                  "Inject a competing request for fictional stand G3."}
              </p>
              <button
                disabled={controlsDisabled}
                onClick={() => command("conflict")}
              >
                {s.alerts.length ? "Withdraw request" : "Trigger conflict"}
              </button>
            </section>
          </aside>
        </div>
        {error && <p role="alert">{error}</p>}
        <footer>
          Alluri Sitarama Raju International Airport reference · Fictional
          geometry and operations <span>Frame {s.revision}</span>
        </footer>
      </div>
    </main>
  );
}
