import { useEffect, useState } from "react";
import { getDashboardStats } from "../lib/api";
import { Card, CardHeader, StatTile, Badge } from "../components/ui/primitives.jsx";

const COLORS = ["#F2A93B", "#3FA7D6", "#6FCF97", "#E5636B", "#8B9099"];

export default function DashboardPage() {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getDashboardStats()
      .then((res) => setStats(res.data))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="font-mono text-sm text-muted">Loading dashboard...</div>;
  if (!stats) return <div className="font-mono text-sm text-red">Could not load dashboard stats. Is the backend running?</div>;

  const categoryData = Object.entries(stats.documents_by_category).map(([name, value]) => ({ name, value }));

  return (
    <div className="space-y-6">
      <div>
        <div className="font-mono text-[11px] text-amber tracking-widest mb-1">MOD-00 // OVERVIEW</div>
        <h1 className="font-display text-2xl font-bold">Operations Brain — Live Status</h1>
        <p className="text-muted text-sm mt-1 max-w-2xl">
          Snapshot across ingestion, the Expert Copilot, maintenance intelligence and compliance —
          all computed live from your SQLite database.
        </p>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <StatTile label="Documents Indexed" value={stats.documents_indexed} hint={`${stats.total_documents} total uploaded`} accent="amber" />
        <StatTile label="Knowledge Chunks" value={stats.total_chunks} hint="embedded in FAISS" accent="teal" />
        <StatTile label="Copilot Queries" value={stats.total_chat_queries} hint="questions answered" accent="teal" />
        <StatTile label="Critical Failure Patterns" value={stats.critical_patterns} hint={`${stats.failure_patterns} total patterns`} accent="red" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <Card className="lg:col-span-2">
          <CardHeader title="Documents by Category" badge={`${stats.total_documents} FILES`} />
          <div className="space-y-2">
            {categoryData.map((c, i) => (
              <div key={c.name} className="flex items-center gap-3">
                <span className="w-2.5 h-2.5" style={{ backgroundColor: COLORS[i % COLORS.length] }} />
                <span className="text-sm flex-1 capitalize">{c.name.replace(/_/g, " ")}</span>
                <span className="font-mono text-xs text-muted">{c.value}</span>
              </div>
            ))}
            {categoryData.length === 0 && (
              <div className="text-sm text-muted">No documents uploaded yet — head to Document Ingestion.</div>
            )}
          </div>
        </Card>

        <Card>
          <CardHeader title="Compliance Snapshot" badge={`${stats.compliance_reports} REPORTS`} />
          <div className="flex flex-col items-center justify-center h-full pb-2">
            <div className="font-display text-4xl font-bold text-amber">{stats.avg_compliance_score}%</div>
            <div className="text-xs text-muted mt-1">average compliance score</div>
          </div>
        </Card>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <Card>
          <CardHeader title="Maintenance Data" badge="LIVE" />
          <div className="grid grid-cols-2 gap-3 text-sm">
            <div>
              <div className="text-muted text-xs">Log entries</div>
              <div className="font-display text-lg font-semibold">{stats.maintenance_entries}</div>
            </div>
            <div>
              <div className="text-muted text-xs">Failure patterns</div>
              <div className="font-display text-lg font-semibold">{stats.failure_patterns}</div>
            </div>
          </div>
        </Card>
        <Card>
          <CardHeader title="Document Status" badge="PIPELINE" />
          <div className="flex flex-wrap gap-2">
            {Object.entries(stats.documents_by_status).map(([status, count]) => (
              <Badge key={status} tone={status === "indexed" ? "ok" : status === "failed" ? "crit" : "info"}>
                {status.toUpperCase()}: {count}
              </Badge>
            ))}
            {Object.keys(stats.documents_by_status).length === 0 && (
              <span className="text-sm text-muted">No documents yet.</span>
            )}
          </div>
        </Card>
      </div>
    </div>
  );
}
