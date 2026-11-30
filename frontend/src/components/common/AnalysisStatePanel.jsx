import { AlertCircle, CheckCircle2, Loader2, WifiOff } from "lucide-react";
import { Badge } from "../ui/Badge";

export function BackendAvailabilityIndicator({ status, available, branchLabel }) {
  if (status === "checking") {
    return (
      <Badge variant="default">
        <Loader2 className="h-3 w-3 animate-spin" aria-hidden="true" />
        <span>Checking {branchLabel} service…</span>
      </Badge>
    );
  }
  if (status === "offline") {
    return (
      <Badge variant="danger">
        <WifiOff className="h-3 w-3" aria-hidden="true" />
        <span>Backend unavailable</span>
      </Badge>
    );
  }
  if (available) {
    return (
      <Badge variant="primary">
        <CheckCircle2 className="h-3 w-3" aria-hidden="true" />
        <span>{branchLabel} demo route ready · Mock Mode</span>
      </Badge>
    );
  }
  return (
    <Badge variant="warning">
      <AlertCircle className="h-3 w-3" aria-hidden="true" />
      <span>{branchLabel} demo route unavailable</span>
    </Badge>
  );
}

export function AnalysisStatePanel({
  state,
  errorMessage,
  emptyTitle,
  emptyDescription,
  loadingMessage = "Validating media…",
  children,
}) {
  if (state === "loading") {
    return (
      <div
        role="status"
        aria-live="polite"
        className="flex flex-col items-center justify-center gap-2 rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] p-8 text-center"
      >
        <Loader2 className="h-6 w-6 animate-spin text-[#0F766E]" aria-hidden="true" />
        <p className="text-sm font-medium text-[#0F172A]">{loadingMessage}</p>
      </div>
    );
  }

  if (state === "error") {
    return (
      <div
        role="alert"
        className="flex items-start gap-2.5 rounded-lg border border-[#FECACA] bg-[#FEF2F2] p-4 text-sm text-[#991B1B]"
      >
        <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
        <span>{errorMessage || "Unable to process request."}</span>
      </div>
    );
  }

  if (state === "empty") {
    return (
      <div className="rounded-lg border border-dashed border-[#CBD5E1] bg-[#F8FAFC] p-6 text-center">
        <p className="text-sm font-medium text-[#0F172A]">{emptyTitle}</p>
        <p className="mt-1 text-xs text-[#64748B]">{emptyDescription}</p>
      </div>
    );
  }

  return children;
}
