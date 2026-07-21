import clsx from "clsx";

export function Card({ className, children, ...props }) {
  return (
    <div className={clsx("bp-panel p-4", className)} {...props}>
      {children}
    </div>
  );
}

export function CardHeader({ title, badge, className }) {
  return (
    <div className={clsx("flex items-center justify-between mb-3", className)}>
      <h3 className="font-display font-semibold text-sm text-text">{title}</h3>
      {badge && (
        <span className="font-mono text-[10px] tracking-wide border border-borderBright text-muted px-2 py-0.5">
          {badge}
        </span>
      )}
    </div>
  );
}

export function Button({ className, variant = "default", size = "md", children, ...props }) {
  const base =
    "font-mono text-xs tracking-wide inline-flex items-center justify-center gap-2 transition-colors disabled:opacity-40 disabled:cursor-not-allowed";
  const variants = {
    default: "border border-amber text-amber hover:bg-amber hover:text-bg",
    ghost: "border border-borderBright text-muted hover:border-amber hover:text-amber",
    subtle: "border border-border text-muted hover:text-text",
    danger: "border border-red text-red hover:bg-red hover:text-bg",
  };
  const sizes = {
    sm: "px-2.5 py-1.5",
    md: "px-4 py-2",
    lg: "px-6 py-3 text-sm",
  };
  return (
    <button className={clsx(base, variants[variant], sizes[size], className)} {...props}>
      {children}
    </button>
  );
}

export function Badge({ tone = "neutral", children, className }) {
  const tones = {
    neutral: "text-muted border-borderBright",
    ok: "text-green border-green",
    watch: "text-amber border-amber",
    crit: "text-red border-red",
    info: "text-teal border-teal",
  };
  return (
    <span
      className={clsx(
        "font-mono text-[10px] tracking-wide px-2 py-0.5 border inline-block",
        tones[tone],
        className
      )}
    >
      {children}
    </span>
  );
}

export function StatTile({ label, value, hint, accent = "amber" }) {
  const accents = { amber: "text-amber", teal: "text-teal", green: "text-green", red: "text-red" };
  return (
    <Card className="flex flex-col justify-between min-h-[104px]">
      <div className="font-mono text-[10px] tracking-widest text-faint uppercase">{label}</div>
      <div className={clsx("font-display text-3xl font-bold mt-1", accents[accent])}>{value}</div>
      {hint && <div className="text-xs text-muted mt-1">{hint}</div>}
    </Card>
  );
}

export function EmptyState({ title, description, action }) {
  return (
    <Card className="flex flex-col items-center justify-center text-center py-14 gap-2">
      <div className="font-display text-base font-semibold text-text">{title}</div>
      <div className="text-sm text-muted max-w-sm">{description}</div>
      {action}
    </Card>
  );
}
