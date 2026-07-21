import { NavLink } from "react-router-dom";
import { LayoutDashboard, FileStack, MessageSquareText, Wrench, ShieldCheck } from "lucide-react";

const NAV_ITEMS = [
  { id: "MOD-00", to: "/", label: "Dashboard", icon: LayoutDashboard },
  { id: "MOD-01", to: "/documents", label: "Document Ingestion", icon: FileStack },
  { id: "MOD-02", to: "/copilot", label: "Expert Copilot", icon: MessageSquareText },
  { id: "MOD-03", to: "/maintenance", label: "Maintenance & RCA", icon: Wrench },
  { id: "MOD-04", to: "/compliance", label: "Compliance", icon: ShieldCheck },
];

export default function Sidebar() {
  return (
    <aside className="w-60 shrink-0 border-r border-border bg-gradient-to-b from-[#14181E] to-[#12151A] py-5 hidden md:flex md:flex-col">
      <div className="px-5 mb-6 flex items-center gap-2.5">
        <div className="w-7 h-7 border border-amber rotate-45 flex items-center justify-center">
          <span className="-rotate-45 font-mono text-[11px] text-amber font-semibold">PM</span>
        </div>
        <div>
          <div className="font-display text-base font-bold leading-none">PLANTMIND</div>
          <div className="font-mono text-[9px] text-muted tracking-wide mt-1">INDUSTRIAL KNOWLEDGE AI</div>
        </div>
      </div>

      <div className="font-mono text-[10px] text-faint tracking-widest px-5 mb-2">MODULES</div>
      <nav className="flex flex-col">
        {NAV_ITEMS.map(({ id, to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === "/"}
            className={({ isActive }) =>
              `flex items-center gap-2.5 px-5 py-2.5 border-l-2 text-sm ${
                isActive
                  ? "border-amber bg-panel2 text-text"
                  : "border-transparent text-muted hover:bg-panel hover:text-text"
              }`
            }
          >
            {({ isActive }) => (
              <>
                <Icon size={15} className={isActive ? "text-amber" : "text-faint"} />
                <span className="flex flex-col">
                  <span className="font-mono text-[9px] text-amber tracking-wide">{id}</span>
                  <span>{label}</span>
                </span>
              </>
            )}
          </NavLink>
        ))}
      </nav>

      <div className="mt-auto px-5 pt-4 text-[10px] font-mono text-faint leading-relaxed">
        Hackathon MVP · ET AI Hackathon 2026
      </div>
    </aside>
  );
}
