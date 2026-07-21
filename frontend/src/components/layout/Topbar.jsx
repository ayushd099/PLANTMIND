import { useEffect, useState } from "react";
import { getDashboardStats } from "../../lib/api";

export default function Topbar() {
  const [stats, setStats] = useState(null);

  useEffect(() => {
    getDashboardStats()
      .then((res) => setStats(res.data))
      .catch(() => setStats(null));
  }, []);

  return (
    <div className="flex items-center justify-between px-6 py-3.5 border-b border-border bg-gradient-to-b from-[#14181E] to-[#12151A]">
      <div className="font-mono text-[11px] text-muted tracking-wide">
        UNIFIED ASSET &amp; OPERATIONS BRAIN — LIVE INSTANCE
      </div>
      <div className="flex gap-5 font-mono text-[11px] text-muted">
        <span>
          <i className="inline-block w-1.5 h-1.5 rounded-full bg-green mr-1.5 shadow-[0_0_6px_#6FCF97]" />
          {stats ? `${stats.total_documents} DOCS INDEXED` : "…"}
        </span>
        <span>
          <i className="inline-block w-1.5 h-1.5 rounded-full bg-teal mr-1.5 shadow-[0_0_6px_#3FA7D6]" />
          {stats ? `${stats.total_chat_queries} COPILOT QUERIES` : "…"}
        </span>
        <span>
          <i
            className={`inline-block w-1.5 h-1.5 rounded-full mr-1.5 ${
              stats?.critical_patterns ? "bg-red shadow-[0_0_6px_#E5636B]" : "bg-green shadow-[0_0_6px_#6FCF97]"
            }`}
          />
          {stats ? `${stats.critical_patterns} CRITICAL PATTERNS` : "…"}
        </span>
      </div>
    </div>
  );
}
