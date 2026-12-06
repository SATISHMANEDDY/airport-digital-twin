"use client";
import { useEffect, useState } from "react";
import {
  ResponsiveContainer,
  LineChart,
  Line,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
} from "recharts";
import { Twin, Incident, request, ist } from "@/lib/twin";
type Comparison = {
  baseline: Record<string, number>;
  scenario: Record<string, number>;
  affected: string[];
  source_revision: number;
  incidents: Incident[];
};
type Plan = {
  revision: number;
  rows: { flight: string; gate: string; reason: string }[];
  weights: { walk: number; change: number };
};
type Prediction = {
  session: string;
  flight: string;
  delay: number;
  time: string;
  version: string;
  influences: { feature: string; difference_min: number }[];
};
export default function Analysis({ s, tab }: { s: Twin; tab: string }) {
  const [periods, listPeriods] = useState<
    {
      session: string;
      first: number;
      last: number;
      start: string;
      end: string;
    }[]
  >([]);
  const [period, selectPeriod] = useState(""),
    [anchor, keep] = useState<Twin | null>(null);
  const range = periods.find((p) => p.session === period);
  const upper = range
    ? range.session === s.session
      ? s.revision
      : range.last
    : s.revision;
  const lower = range?.first || 1;
  useEffect(() => {
    if (tab !== "Replay") return;
    let active = true;
    request("/api/replay-periods")
      .then((r) => {
        if (active) listPeriods(r);
      })
      .catch((e) => {
        if (active) fail(String(e));
      });
    return () => {
      active = false;
    };
  }, [tab, s.session]);
  const [trend, history] = useState<Record<string, number>[]>([]);
  useEffect(() => {
    if (tab !== "Passengers") return;
    let active = true;
    request("/api/metrics/trends")
      .then((r) => {
        if (active) history(r);
      })
      .catch((e) => {
        if (active) fail(String(e));
      });
    return () => {
      active = false;
    };
  }, [s.revision, tab]);
  const [monitor, report] = useState<Record<
      string,
      string | number | boolean
    > | null>(null),
    [queue, queueLimit] = useState(s.thresholds.queue),
    [delay, delayLimit] = useState(s.thresholds.delay);
  const [error, fail] = useState(""),
    [busy, loading] = useState(false),
    [kind, choose] = useState("Demand surge"),
    [horizon, duration] = useState(120);
  const [comparison, compare] = useState<Comparison | null>(null),
    [plan, setPlan] = useState<Plan | null>(null),
    [prediction, predict] = useState<Prediction | null>(null),
    [weight, weigh] = useState(1),
    [change, penalty] = useState(8);
  const [revision, seek] = useState(s.revision),
    [frame, show] = useState<Twin | null>(null),
    [playing, play] = useState(false),
    [speed, pace] = useState(1);
  useEffect(() => {
    if (tab !== "Replay") return;
    let active = true;
    request("/api/replay/" + revision)
      .then((r) => {
        if (active) show(r);
      })
      .catch((e) => {
        if (active) fail(String(e));
      });
    return () => {
      active = false;
    };
  }, [revision, tab]);
  useEffect(() => {
    if (tab !== "Replay" || !playing) return;
    if (revision >= upper) {
      play(false);
      return;
    }
    const id = setTimeout(() => seek((r) => r + 1), 1000 / speed);
    return () => clearTimeout(id);
  }, [tab, playing, revision, upper, speed]);
  async function run(fn: () => Promise<void>) {
    fail("");
    loading(true);
    try {
      await fn();
    } catch (e) {
      fail(String(e));
    } finally {
      loading(false);
    }
  }
  const waiting = s.flights.filter((f) => f.status === "Waiting");
  const [flight, setFlight] = useState("");
  const flightId = waiting.some((f) => f.id === flight)
    ? flight
    : waiting[0]?.id;
  const outcome =
    prediction?.session === s.session
      ? s.flights.find((f) => f.id === prediction.flight)
      : null;
  return (
    <section className="analysis">
      {tab === "Monitoring" && (
        <>
          <button
            disabled={busy}
            onClick={() =>
              run(async () => report(await request("/api/monitoring")))
            }
          >
            Check services
          </button>
          {monitor &&
            Object.entries(monitor).map(([k, v]) => (
              <p key={k}>
                {k} · {String(v)}
              </p>
            ))}
        </>
      )}
      {tab === "Settings" && (
        <>
          <p>
            Current thresholds · {s.thresholds.delay} minutes and{" "}
            {s.thresholds.queue} passengers. Administrator access required to
            edit.
          </p>
          <label>
            Delay minutes
            <input
              type="number"
              value={delay}
              onChange={(e) => delayLimit(Number(e.target.value))}
            />
          </label>
          <label>
            Queue size
            <input
              type="number"
              value={queue}
              onChange={(e) => queueLimit(Number(e.target.value))}
            />
          </label>
          <button
            onClick={() =>
              run(async () => {
                await request("/api/settings", { delay, queue });
              })
            }
          >
            Save thresholds
          </button>
        </>
      )}
      {tab === "Scenarios" && (
        <>
          <p>
            Fork this frame and advance two copies using the same clock and
            seed. The live surface keeps its own timeline.
          </p>
          <label>
            Disruption
            <select value={kind} onChange={(e) => choose(e.target.value)}>
              {[
                "Demand surge",
                "Runway closure",
                "Checkpoint reduction",
                "Delayed arrival",
                "Baggage fault",
                "Ground equipment fault",
                "Fewer gates",
                "Weather",
              ].map((k) => (
                <option key={k}>{k}</option>
              ))}
            </select>
          </label>
          <label>
            Horizon in 10-second ticks
            <input
              type="number"
              min={1}
              max={360}
              value={horizon}
              onChange={(e) => duration(Number(e.target.value))}
            />
          </label>
          <button
            disabled={busy}
            onClick={() =>
              run(async () =>
                compare(await request("/api/scenarios", { kind, horizon })),
              )
            }
          >
            Run comparison
          </button>
          {comparison && (
            <>
              <h2>Comparison from frame {comparison.source_revision}</h2>
              <table>
                <thead>
                  <tr>
                    <th>Metric</th>
                    <th>Baseline</th>
                    <th>Scenario</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.keys(comparison.baseline).map((k) => (
                    <tr key={k}>
                      <td>{k}</td>
                      <td>{comparison.baseline[k]}</td>
                      <td>{comparison.scenario[k]}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <p>
                Affected flights · {comparison.affected.join(", ") || "None"}
              </p>
              {comparison.incidents.map((i) => (
                <p key={i.id}>
                  {i.resource} · {i.action}
                </p>
              ))}
              <button onClick={() => compare(null)}>Discard result</button>
            </>
          )}
        </>
      )}
      {tab === "Predictions" && (
        <>
          <p>
            Estimate total gate waiting time for an arrival currently in the
            queue. Trained on simulated schedules.
          </p>
          <label>
            Waiting arrival
            <select
              value={flightId || ""}
              onChange={(e) => setFlight(e.target.value)}
            >
              {!waiting.length && <option>No waiting arrivals</option>}
              {waiting.map((f) => (
                <option key={f.id}>{f.id}</option>
              ))}
            </select>
          </label>
          <button
            disabled={busy || !flightId}
            onClick={() =>
              run(async () =>
                predict(
                  await request("/api/predictions/delay", { flight: flightId }),
                ),
              )
            }
          >
            Predict delay
          </button>
          {prediction && (
            <>
              <h2>
                {prediction.flight} · {prediction.delay} min
              </h2>
              <p>
                {prediction.version} · {ist(prediction.time)} IST
              </p>
              {prediction.influences.map((i) => (
                <p key={i.feature}>
                  {i.feature} · {i.difference_min} min versus setting that input
                  to zero
                </p>
              ))}
              <p>
                Recorded wait at taxi-in ·{" "}
                {outcome &&
                ["Taxi in", "Turnaround", "Taxi out", "Departed"].includes(
                  outcome.status,
                )
                  ? (outcome.wait_at_assignment ?? outcome.delay) + " min"
                  : "Awaiting outcome"}
              </p>
            </>
          )}
        </>
      )}
      {tab === "Optimization" && (
        <>
          <p>
            Pause the clock while reviewing a plan. Approval sets preferred
            stands for the dispatcher. Occupancy changes when the aircraft
            reaches its stand.
          </p>
          <label>
            Walking-distance weight
            <input
              type="number"
              min="0"
              max="20"
              value={weight}
              onChange={(e) => weigh(Number(e.target.value))}
            />
          </label>
          <label>
            Gate-change penalty
            <input
              type="number"
              min="0"
              max="100"
              value={change}
              onChange={(e) => penalty(Number(e.target.value))}
            />
          </label>
          <button
            disabled={busy}
            onClick={() =>
              run(async () =>
                setPlan(
                  await request("/api/optimization/gates", {
                    walk: weight,
                    change,
                  }),
                ),
              )
            }
          >
            Recommend stands
          </button>
          {plan && (
            <>
              <h2>Frame {plan.revision}</h2>
              {!plan.rows.length && (
                <p>No eligible arrival and stand pair at this frame.</p>
              )}
              {plan.rows.map((r) => (
                <p key={r.flight}>
                  {r.flight} → {r.gate} · {r.reason}
                </p>
              ))}
              {!!plan.rows.length && (
                <div className="tools">
                  {[true, false].map((ok) => (
                    <button
                      key={String(ok)}
                      disabled={busy}
                      onClick={() =>
                        run(async () => {
                          await request("/api/optimization/decision", {
                            ...plan.weights,
                            revision: plan.revision,
                            approve: ok,
                          });
                          setPlan(null);
                        })
                      }
                    >
                      {ok ? "Approve" : "Reject"}
                    </button>
                  ))}
                </div>
              )}
            </>
          )}
        </>
      )}
      {tab === "Replay" && (
        <>
          <label>
            Historical period
            <select
              value={period}
              onChange={(e) => {
                selectPeriod(e.target.value);
                seek(
                  periods.find((p) => p.session === e.target.value)?.first || 1,
                );
                play(false);
                keep(null);
              }}
            >
              <option value="">All sessions</option>
              {periods.map((p) => (
                <option key={p.session} value={p.session}>
                  {p.start.slice(0, 10)} · {ist(p.start)}–{ist(p.end)} IST ·{" "}
                  {p.session.slice(0, 8)}
                </option>
              ))}
            </select>
          </label>
          <label>
            Stored frame {revision}
            <input
              type="range"
              min={lower}
              max={upper}
              value={revision}
              onChange={(e) => seek(Number(e.target.value))}
            />
          </label>
          <div className="tools">
            <button onClick={() => play(!playing)}>
              {playing ? "Pause replay" : "Play replay"}
            </button>
            <select
              aria-label="Replay speed"
              value={speed}
              onChange={(e) => pace(Number(e.target.value))}
            >
              {[1, 2, 4, 8].map((n) => (
                <option key={n} value={n}>
                  {n}×
                </option>
              ))}
            </select>
          </div>
          {frame && (
            <>
              <button onClick={() => keep(frame)}>
                Use frame {frame.revision} for comparison
              </button>
              {anchor && (
                <p>
                  Boarding queue change since frame {anchor.revision} ·{" "}
                  {frame.zones.Boarding - anchor.zones.Boarding} passengers.
                  Loaded bag change ·{" "}
                  {frame.baggage.loaded - anchor.baggage.loaded}.
                </p>
              )}
              <h2>
                {ist(frame.time)} IST · Frame {frame.revision}
              </h2>
              <p>
                {frame.flights.filter((f) => f.x !== null).length} aircraft on
                surface · {Object.keys(frame.incidents).length} recorded
                conditions
              </p>
              {frame.gates.map((g) => (
                <p key={g.id}>
                  {g.id} · {g.occupant || g.reserved || "Available"}
                </p>
              ))}
              {Object.values(frame.incidents).map((i) => (
                <p key={i.id}>
                  {i.description} · {i.resource}
                </p>
              ))}
            </>
          )}
        </>
      )}
      {tab === "Overview" && (
        <>
          <h2>Current operating picture</h2>
          <p>
            {s.flights.filter((f) => f.status === "Waiting").length} arrivals
            waiting · {s.flights.filter((f) => f.status === "Departed").length}{" "}
            completed departures
          </p>
          <p>
            {
              Object.values(s.incidents).filter((i) => i.status === "Open")
                .length
            }{" "}
            open incidents · {s.gates.filter((g) => g.reserved).length} reserved
            stands
          </p>
          <h2>Latest movement</h2>
          <p>
            {[...s.events].reverse().find((e) => e.resource?.startsWith("SIM-"))
              ?.message || "Waiting for the first aircraft movement"}
          </p>
        </>
      )}
      {tab === "Passengers" && (
        <>
          <h2>Terminal occupancy</h2>
          {Object.entries(s.zones).map(([k, v]) => (
            <div key={k} className="meter">
              <span>{k}</span>
              <meter
                min={0}
                max={Math.max(s.thresholds.queue * 2, v)}
                value={v}
              />
              <b>{v}</b>
            </div>
          ))}
          <h2>Queue history</h2>
          <p>Last 90 committed frames in this simulation session.</p>
          <div style={{ height: 230 }}>
            <ResponsiveContainer>
              <LineChart data={trend}>
                <CartesianGrid stroke="#26394b" />
                <XAxis dataKey="tick" />
                <YAxis />
                <Tooltip contentStyle={{ background: "#182735" }} />
                <Legend />
                {Object.keys(s.zones).map((k, i) => (
                  <Line
                    key={k}
                    dataKey={k}
                    stroke={["#67ddcd", "#e6b667", "#80a8f0"][i]}
                    dot={trend.length === 1}
                    isAnimationActive={false}
                  />
                ))}
              </LineChart>
            </ResponsiveContainer>
          </div>
        </>
      )}
      {tab === "Baggage" && (
        <>
          <h2>Bag processing</h2>
          {Object.entries(s.baggage).map(([k, v]) => (
            <p key={k}>
              {k} · {v} bags
            </p>
          ))}
        </>
      )}
      {tab === "Equipment" && (
        <>
          <h2>Ground service</h2>
          <p>
            TUG-1 ·{" "}
            {s.vehicle.available
              ? s.vehicle.task
                ? "Serving " + s.vehicle.task.flight
                : "Available"
              : "Unavailable"}
          </p>
          <p>
            Service road coordinates · {s.vehicle.x}, {s.vehicle.z}
          </p>
        </>
      )}
      {tab === "Incidents" && (
        <>
          {!Object.keys(s.incidents).length && (
            <p>No active conditions in this frame.</p>
          )}
          {Object.values(s.incidents).map((i) => (
            <article
              className={
                i.severity === "high" ? "incident-high" : "incident-amber"
              }
              key={i.id}
            >
              <h2>{i.description}</h2>
              <p>
                {i.severity} · {i.resource} · {ist(i.time)} IST · {i.status}
              </p>
              <p>{i.action}</p>
              <div className="tools">
                {["Acknowledged", "Resolved"].map((status) => (
                  <button
                    key={status}
                    disabled={
                      busy || i.status === "Resolved" || i.status === status
                    }
                    onClick={() =>
                      run(async () => {
                        await request("/api/alerts/" + i.id + "/decision", {
                          status,
                        });
                      })
                    }
                  >
                    {status === "Resolved" ? "Resolve" : "Acknowledge"}
                  </button>
                ))}
              </div>
            </article>
          ))}
        </>
      )}
      {error && <p role="alert">{error}</p>}
    </section>
  );
}
