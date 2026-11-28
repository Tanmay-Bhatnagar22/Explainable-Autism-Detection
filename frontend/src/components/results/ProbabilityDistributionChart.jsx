export function ProbabilityDistributionChart({
  scores,
  orderedKeys,
  highlightedKey,
  title = "Score Distribution",
}) {
  const keys = orderedKeys || Object.keys(scores || {});

  return (
    <div className="space-y-2.5">
      <h3 className="text-xs font-semibold uppercase tracking-wide text-[#64748B]">
        {title}
      </h3>
      <ul className="space-y-2" aria-label={title}>
        {keys.map((key) => {
          const value = scores?.[key] ?? 0;
          const pct = (value * 100).toFixed(1);
          const isHighlighted = key === highlightedKey;

          return (
            <li key={key} className="space-y-1">
              <div className="flex items-center justify-between text-xs">
                <span
                  className={
                    isHighlighted
                      ? "font-semibold text-[#0F172A]"
                      : "font-medium text-[#475569]"
                  }
                >
                  {key}
                </span>
                <span className="tabular-nums font-medium text-[#0F172A]">
                  {pct}%
                </span>
              </div>
              <div
                className="h-2.5 w-full overflow-hidden rounded-full bg-[#E2E8F0]"
                role="progressbar"
                aria-label={`${key} example score`}
                aria-valuenow={Number(pct)}
                aria-valuemin={0}
                aria-valuemax={100}
              >
                <div
                  className={
                    isHighlighted
                      ? "h-full rounded-full bg-[#0F766E]"
                      : "h-full rounded-full bg-[#6366F1]/70"
                  }
                  style={{ width: `${Math.min(100, Math.max(0, value * 100))}%` }}
                />
              </div>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
