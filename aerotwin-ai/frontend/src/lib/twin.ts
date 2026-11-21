export type Flight = {
  scheduled_departure: number;
  estimated_arrival: number;
  estimated_departure: number;
  wait_at_assignment?: number;
  id: string;
  airline: string;
  aircraft: string;
  origin: string;
  destination: string;
  status: string;
  gate: string | null;
  x: number | null;
  z: number | null;
  heading: number;
  delay: number;
  scheduled: number;
  arrival: number | null;
  departure: number | null;
};
export type Gate = {
  wide_capable: boolean;
  occupied_ticks: number;
  id: string;
  x: number;
  z: number;
  occupant: string | null;
  reserved: string | null;
  available_at: number;
};
export type Twin = {
  thresholds: { delay: number; queue: number };
  zones: Record<string, number>;
  baggage: Record<string, number>;
  vehicle: {
    x: number;
    z: number;
    available: boolean;
    task: { flight: string } | null;
  };
  incidents: Record<string, Incident>;
  label: string;
  revision: number;
  session: string;
  time: string;
  running: boolean;
  speed: number;
  tick: number;
  flights: Flight[];
  gates: Gate[];
  alerts: { resource: string; message: string; severity: string }[];
  events: { time: string; resource: string | null; message: string }[];
};
export const api = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
export async function request(path: string, body?: object) {
  const response = await fetch(api + path, {
    credentials: "include",
    cache: "no-store",
    method: body ? "POST" : "GET",
    headers: body ? { "Content-Type": "application/json" } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!response.ok)
    throw new Error((await response.json()).detail || response.statusText);
  return response.json();
}
export const ist = (iso: string) =>
  new Date(iso).toLocaleTimeString("en-GB", { timeZone: "Asia/Kolkata" });
export const gateColor = (s: Twin, g: Gate) =>
  s.alerts.some((a) => a.resource === g.id)
    ? "#ff666f"
    : g.occupant
      ? "#42cbd5"
      : g.reserved
        ? "#efbc67"
        : "#67d5a3";
export type SceneProps = {
  s: Twin;
  select: (id: string) => void;
  selected: string;
  night: boolean;
  aircraft: boolean;
  stands: boolean;
  filter: string;
  reset: number;
};
export type Incident = {
  id: string;
  severity: string;
  resource: string;
  description: string;
  action: string;
  time: string;
  status: string;
};
