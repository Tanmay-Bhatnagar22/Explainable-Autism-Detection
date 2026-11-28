import { ShieldAlert } from "lucide-react";

export function ResearchDisclaimer({ className = "" }) {
  return (
    <aside
      aria-label="Research and clinical boundary disclaimer"
      className={`rounded-lg border border-[#E2E8F0] bg-white p-4 text-xs text-[#475569] shadow-xs ${className}`}
    >
      <div className="flex items-start gap-2.5">
        <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-[#0F766E]" aria-hidden="true" />
        <div className="space-y-1">
          <p className="font-semibold text-[#0F172A]">
            Research Demonstration Only — Not for Clinical Use
          </p>
          <p className="leading-relaxed">
            This interface demonstrates the workflow of an academic research notebook.
            Simulated scores, facial emotion categories, and illustrative temporal
            attention weights do not diagnose autism spectrum disorder or evaluate
            individual children. Do not upload real children&apos;s photographs or videos.
          </p>
        </div>
      </div>
    </aside>
  );
}
