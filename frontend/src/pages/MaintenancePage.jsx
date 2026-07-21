import { useEffect, useState } from "react";
import { getMaintenanceSummary, listDocuments, analyzeMaintenanceDoc } from "../lib/api";
import { Card, CardHeader, Badge, Button, EmptyState } from "../components/ui/primitives.jsx";
import { Gauge, RefreshCcw } from "lucide-react";

const SEVERITY_TONE = { critical: "crit", high: "crit", medium: "watch", low: "ok" };

export default function MaintenancePage() {
  const [summary, setSummary] = useState(null);
  const [maintenanceDocs, setMaintenanceDocs] = useState([]);
  const [selected, setSelected] = useState(null);
  const [analyzing, setAnalyzing] = useState(false);

  const refresh = () => getMaintenanceSummary().then((res) => setSummary(res.data));

  useEffect(() => {
    refresh();
    listDocuments("maintenance_log").then((res) => setMaintenanceDocs(res.data.documents));
  }, []);

  const runAnalysis = async (docId) => {
    setAnalyzing(true);
    try {
      await analyzeMaintenanceDoc(docId);
      await refresh();
    } finally {
      setAnalyzing(false);
    }
  };

  if (!summary) return <div className="font-mono text-sm text-muted">Loading...</div>;

  return (
    <div className="space-y-6">
      <div className="flex items-start justify-between flex-wrap gap-3">
        <div>
          <div className="font-mono text-[11px] text-amber tracking-widest mb-1">MOD-03 // MAINTENANCE INTELLIGENCE &amp; RCA</div>
          <h1 className="font-display text-2xl font-bold">Recurring Failures &amp; Root-Cause Analysis</h1>
          <p className="text-muted text-sm mt-1 max-w-2xl">
            Detects repeat failures per equipment from uploaded maintenance logs, scores severity,
            and generates an AI-assisted root cause + recommendation.
          </p>
        </div>
        {maintenanceDocs.length > 0 && (
          <div className="flex items-center gap-2">
            <select
              value={selected || ""}
              onChange={(e) => setSelected(e.target.value)}
              className="bg-panel2 border border-borderBright text-sm px-3 py-2 text-text"
            >
              <option value="" disabled>
                Select maintenance log...
              </option>
              {maintenanceDocs.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.filename}
                </option>
              ))}
            </select>
            <Button onClick={() => selected && runAnalysis(selected)} disabled={!selected || analyzing}>
              <RefreshCcw size={13} className={analyzing ? "animate-spin" : ""} />
              {analyzing ? "ANALYZING..." : "RUN ANALYSIS"}
            </Button>
          </div>
        )}
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <Card>
          <div className="font-mono text-[10px] text-faint tracking-widest">LOG ENTRIES</div>
          <div className="font-display text-2xl font-bold mt-1">{summary.total_log_entries}</div>
        </Card>
        <Card>
          <div className="font-mono text-[10px] text-faint tracking-widest">EQUIPMENT TRACKED</div>
          <div className="font-display text-2xl font-bold mt-1">{summary.total_equipment}</div>
        </Card>
        <Card>
          <div className="font-mono text-[10px] text-faint tracking-widest">PATTERNS DETECTED</div>
          <div className="font-display text-2xl font-bold mt-1 text-amber">{summary.total_patterns}</div>
        </Card>
        <Card>
          <div className="font-mono text-[10px] text-faint tracking-widest">TOTAL DOWNTIME</div>
          <div className="font-display text-2xl font-bold mt-1">{summary.total_downtime_hours}h</div>
        </Card>
      </div>

      <Card>
        <CardHeader title="Detected Failure Patterns" badge={`${summary.patterns.length} PATTERNS`} />
        {summary.patterns.length === 0 ? (
          <EmptyState
            title="No patterns yet"
            description="Upload a maintenance-log CSV (category: Maintenance Log) on the Document Ingestion page, then run analysis here."
          />
        ) : (
          <div className="space-y-3">
            {summary.patterns.map((p) => (
              <div key={p.id} className="border border-border p-3.5">
                <div className="flex items-center justify-between flex-wrap gap-2">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-teal text-sm">{p.equipment_id}</span>
                    <span className="text-sm font-medium">{p.equipment_name}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge tone={SEVERITY_TONE[p.severity]}>{p.severity.toUpperCase()}</Badge>
                    {p.ai_generated && <Badge tone="info">AI-RCA</Badge>}
                  </div>
                </div>
                <div className="text-xs text-muted mt-1.5 flex gap-4 font-mono">
                  <span>{p.failure_type}</span>
                  <span>{p.occurrence_count}x occurrences</span>
                  <span>~{p.avg_days_between_failures}d between</span>
                  <span>{p.total_downtime_hours}h downtime</span>
                </div>
                <div className="mt-3 grid md:grid-cols-2 gap-3">
                  <div>
                    <div className="font-mono text-[9px] text-amber tracking-wide mb-1">ROOT CAUSE</div>
                    <div className="text-xs text-text leading-relaxed">{p.root_cause}</div>
                  </div>
                  <div>
                    <div className="font-mono text-[9px] text-amber tracking-wide mb-1">RECOMMENDATION</div>
                    <div className="text-xs text-text leading-relaxed">{p.recommendation}</div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}
