import { Badge } from "../ui/Badge";

export function ResultSummaryCard({
  branchLabel,
  prediction,
  modelScore,
  subtitle,
}) {
  const pct = (modelScore * 100).toFixed(1);

  return (
    <div className="rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="text-xs font-medium uppercase tracking-wide text-[#64748B]">
          {branchLabel}
        </span>
        <Badge variant="accent">Example Label</Badge>
      </div>
      <div className="mt-2 flex items-baseline justify-between gap-4">
        <p className="text-2xl font-bold text-[#0F172A]">{prediction}</p>
        <div className="text-right">
          <span className="text-xs text-[#64748B]">Model score</span>
          <p className="text-lg font-semibold tabular-nums text-[#0F766E]">
            {pct}%
          </p>
        </div>
      </div>
      {subtitle && (
        <p className="mt-2 text-xs text-[#64748B]">{subtitle}</p>
      )}
    </div>
  );
}
