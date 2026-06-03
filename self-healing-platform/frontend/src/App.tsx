import { useCallback, useEffect, useState } from "react";
import { fetchIncidents, fetchStats, type Incident, type Stats } from "./api";

const API = import.meta.env.VITE_API_URL || "http://localhost:8000";

function severityClass(s: string) {
  if (s === "critical") return "badge crit";
  if (s === "warning") return "badge warn";
  return "badge info";
}

function healedClass(h: string) {
  if (h === "yes") return "healed yes";
  if (h === "no") return "healed no";
  return "healed pending";
}

export default function App() {
  const [stats, setStats] = useState<Stats | null>(null);
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const refresh = useCallback(async () => {
    try {
      setError(null);
      const [s, list] = await Promise.all([fetchStats(), fetchIncidents()]);
      setStats(s);
      setIncidents(list);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Unknown error");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refresh();
    const id = setInterval(refresh, 5000);
    return () => clearInterval(id);
  }, [refresh]);

  return (
    <div className="layout">
      <header className="header">
        <div>
          <p className="eyebrow">SRE Demo · 100% Open Source</p>
          <h1>Self-Healing Kubernetes Platform</h1>
          <p className="sub">
            Pod crashes and unhealthy services trigger auto-restart, incident logs, and alerts.
          </p>
        </div>
        <button type="button" className="btn" onClick={refresh} disabled={loading}>
          Refresh
        </button>
      </header>

      {error && (
        <div className="alert">
          Cannot reach API at <span className="mono">{API}</span> — {error}. Run{" "}
          <code className="mono">docker compose up</code> or port-forward the backend.
        </div>
      )}

      <section className="stats">
        <StatCard label="Total incidents" value={stats?.total_incidents ?? "—"} />
        <StatCard label="Auto-healed" value={stats?.healed_count ?? "—"} accent />
        <StatCard label="Critical" value={stats?.critical_count ?? "—"} warn />
        <StatCard label="Last 24h" value={stats?.last_24h ?? "—"} />
      </section>

      <section className="panel">
        <h2>Incident log</h2>
        {incidents.length === 0 ? (
          <p className="empty">
            No incidents yet. Trigger a demo failure:{" "}
            <code className="mono">kubectl exec -n self-healing deploy/demo-app -- wget -qO- http://localhost:8080/crash</code>
          </p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Time</th>
                <th>Severity</th>
                <th>Resource</th>
                <th>Reason</th>
                <th>Action</th>
                <th>Healed</th>
              </tr>
            </thead>
            <tbody>
              {incidents.map((i) => (
                <tr key={i.id}>
                  <td className="mono">{new Date(i.created_at).toLocaleString()}</td>
                  <td>
                    <span className={severityClass(i.severity)}>{i.severity}</span>
                  </td>
                  <td>
                    <span className="mono">
                      {i.resource_type}/{i.resource_name}
                    </span>
                    <span className="ns">{i.namespace}</span>
                  </td>
                  <td>{i.reason}</td>
                  <td className="mono">{i.action_taken}</td>
                  <td>
                    <span className={healedClass(i.healed)}>{i.healed}</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>

      <footer className="footer">
        <span>Health checker · FastAPI · Kind · React</span>
      </footer>

      <style>{`
        .layout { max-width: 1100px; margin: 0 auto; padding: 2rem 1.5rem 3rem; }
        .header { display: flex; justify-content: space-between; align-items: flex-start; gap: 1rem; margin-bottom: 2rem; }
        .eyebrow { color: var(--accent); font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.12em; margin: 0 0 0.5rem; }
        h1 { margin: 0; font-size: 1.75rem; font-weight: 700; }
        .sub { color: var(--muted); margin: 0.5rem 0 0; max-width: 520px; }
        .btn { background: var(--accent); color: #0b0f14; border: none; padding: 0.6rem 1.2rem; border-radius: 8px; font-weight: 600; cursor: pointer; font-family: inherit; }
        .btn:disabled { opacity: 0.5; }
        .alert { background: #2a1a1a; border: 1px solid var(--crit); padding: 1rem; border-radius: 8px; margin-bottom: 1.5rem; color: #ffc9c9; }
        .stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap: 1rem; margin-bottom: 2rem; }
        .stat { background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 1.25rem; }
        .stat .label { color: var(--muted); font-size: 0.85rem; margin: 0; }
        .stat .value { font-size: 2rem; font-weight: 700; margin: 0.25rem 0 0; }
        .stat.accent .value { color: var(--accent); }
        .stat.warn .value { color: var(--warn); }
        .panel { background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 1.5rem; overflow-x: auto; }
        .panel h2 { margin: 0 0 1rem; font-size: 1.1rem; }
        .empty { color: var(--muted); }
        table { width: 100%; border-collapse: collapse; font-size: 0.9rem; }
        th, td { text-align: left; padding: 0.65rem 0.5rem; border-bottom: 1px solid var(--border); }
        th { color: var(--muted); font-weight: 600; font-size: 0.75rem; text-transform: uppercase; }
        .ns { display: block; color: var(--muted); font-size: 0.75rem; }
        .badge { padding: 0.2rem 0.5rem; border-radius: 4px; font-size: 0.75rem; font-weight: 600; text-transform: uppercase; }
        .badge.crit { background: #3a2020; color: var(--crit); }
        .badge.warn { background: #3a3218; color: var(--warn); }
        .badge.info { background: #1a2a3a; color: var(--healed); }
        .healed { font-size: 0.8rem; font-weight: 600; text-transform: uppercase; }
        .healed.yes { color: var(--accent); }
        .healed.no { color: var(--crit); }
        .healed.pending { color: var(--warn); }
        .footer { margin-top: 2rem; color: var(--muted); font-size: 0.8rem; text-align: center; }
      `}</style>
    </div>
  );
}

function StatCard({
  label,
  value,
  accent,
  warn,
}: {
  label: string;
  value: number | string;
  accent?: boolean;
  warn?: boolean;
}) {
  return (
    <div className={`stat${accent ? " accent" : ""}${warn ? " warn" : ""}`}>
      <p className="label">{label}</p>
      <p className="value">{value}</p>
    </div>
  );
}
