const API = import.meta.env.VITE_API_URL || "http://localhost:8000";

export type Stats = {
  total_incidents: number;
  healed_count: number;
  critical_count: number;
  last_24h: number;
};

export type Incident = {
  id: number;
  created_at: string;
  resource_type: string;
  resource_name: string;
  namespace: string;
  severity: string;
  reason: string;
  message: string;
  action_taken: string;
  healed: string;
  cluster: string;
};

export async function fetchStats(): Promise<Stats> {
  const r = await fetch(`${API}/api/stats`);
  if (!r.ok) throw new Error("Failed to load stats");
  return r.json();
}

export async function fetchIncidents(): Promise<Incident[]> {
  const r = await fetch(`${API}/api/incidents?limit=100`);
  if (!r.ok) throw new Error("Failed to load incidents");
  return r.json();
}
