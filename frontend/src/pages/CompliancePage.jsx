import { useEffect, useState } from "react";
import { listDocuments, runComplianceEvaluation, listComplianceReports } from "../lib/api";
import { Card, CardHeader, Badge, Button, EmptyState } from "../components/ui/primitives.jsx";
import { ShieldCheck, ShieldAlert, PlayCircle } from "lucide-react";

const SEVERITY_TONE = { critical: "crit", high: "crit", medium: "watch", low: "neutral" };

export default function CompliancePage() {
  const [sopDocs, setSopDocs] = useState([]);
  const [reports, setReports] = useState([]);
  const [selected, setSelected] = useState(null);
  const [activeReport, setActiveReport] = useState(null);
  const [running, setRunning] = useState(false);

  const refreshReports = () => listComplianceReports().then((res) => setReports(res.data));

  useEffect(() => {
    listDocuments("sop_safety").then((res) => setSopDocs(res.data.documents));
    refreshReports();
  }, []);

  const run = async () => {
    if (!selected) return;
    setRunning(true);
    try {
      const res = await runComplianceEvaluation(selected);
      setActiveReport(res.data);
      refreshReports();
    } finally {
      setRunning(false);
    }
  };

  const scoreTone = (score) => (score >= 80 ? "ok" : score >= 50 ? "watch" : "crit");

  return (
    <div className="space-y-6">
      <div>
        <div className="font-mono text-[11px] text-amber tracking-widest mb-1">MOD-04 // QUALITY &amp; COMPLIANCE INTELLIGENCE</div>
        <h1 className="font-display text-2xl font-bold">SOP Compliance Scoring</h1>
        <p className="text-muted text-sm mt-1 max-w-2xl">
          Compares an uploaded SOP/safety document against a predefined industrial-safety
          checklist using rule-based matching, then asks Gemini to summarize the gaps.
        </p>
      </div>

      <Card>
        <CardHeader title="Run New Evaluation" />
        <div className="flex flex-wrap gap-3 items-center">
          <select
            value={selected || ""}
            onChange={(e) => setSelected(e.target.value)}
            className="bg-panel2 border border-borderBright text-sm px-3 py-2 text-text flex-1 min-w-[240px]"
          >
            <option value="" disabled>
              Select an SOP / safety document...
            </option>
            {sopDocs.map((d) => (
              <option key={d.id} value={d.id}>
                {d.filename}
              </option>
            ))}
          </select>
          <Button onClick={run} disabled={!selected || running}>
            <PlayCircle size={13} />
            {running ? "EVALUATING..." : "RUN EVALUATION"}
          </Button>
        </div>
        {sopDocs.length === 0 && (
          <div className="text-xs text-muted mt-3">
            No SOP/safety documents uploaded yet. Upload one on the Document Ingestion page with category "SOP / Safety Document".
          </div>
        )}
      </Card>

      {activeReport && (
        <Card>
          <CardHeader title="Latest Evaluation Result" badge={`${activeReport.compliance_score}%`} />
          <ReportBody report={activeReport} />
        </Card>
      )}

      <Card>
        <CardHeader title="Past Compliance Reports" badge={`${reports.length} REPORTS`} />
        {reports.length === 0 ? (
          <EmptyState title="No reports yet" description="Run your first evaluation above." />
        ) : (
          <div className="space-y-4 divide-y divide-border">
            {reports.map((r) => (
              <div key={r.id} className={r.id === reports[0].id ? "" : "pt-4"}>
                <div className="flex items-center justify-between mb-2">
                  <div className="flex items-center gap-2 text-sm">
                    {r.compliance_score >= 80 ? (
                      <ShieldCheck size={15} className="text-green" />
                    ) : (
                      <ShieldAlert size={15} className="text-amber" />
                    )}
                    <span className="font-mono text-xs text-muted">{r.checklist_name}</span>
                  </div>
                  <Badge tone={scoreTone(r.compliance_score)}>{r.compliance_score}%</Badge>
                </div>
                <ReportBody report={r} compact />
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}

function ReportBody({ report, compact }) {
  return (
    <div className={compact ? "" : "space-y-4"}>
      <div className="grid grid-cols-3 gap-3 text-center mb-4">
        <div>
          <div className="font-display text-xl font-bold">{report.total_items}</div>
          <div className="text-[10px] font-mono text-faint">TOTAL ITEMS</div>
        </div>
        <div>
          <div className="font-display text-xl font-bold text-green">{report.items_present}</div>
          <div className="text-[10px] font-mono text-faint">PRESENT</div>
        </div>
        <div>
          <div className="font-display text-xl font-bold text-red">{report.items_missing}</div>
          <div className="text-[10px] font-mono text-faint">MISSING</div>
        </div>
      </div>

      <div className="bg-panel2 border border-borderBright p-3 mb-4">
        <div className="font-mono text-[9px] text-teal tracking-wide mb-1.5">AI SUMMARY</div>
        <div className="text-xs leading-relaxed text-text">{report.ai_summary}</div>
      </div>

      <div className="space-y-1.5">
        {report.items
          .filter((i) => !i.is_present)
          .map((item, idx) => (
            <div key={idx} className="flex items-start gap-2 text-xs border-l-2 border-red pl-2.5 py-1">
              <Badge tone={SEVERITY_TONE[item.severity_if_missing]}>{item.severity_if_missing.toUpperCase()}</Badge>
              <span className="flex-1">
                <span className="text-faint">[{item.category}]</span> {item.requirement}
              </span>
            </div>
          ))}
      </div>
    </div>
  );
}
