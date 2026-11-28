import { EyeOff } from "lucide-react";

export function ExplanationUnavailableCard({ reason }) {
  return (
    <div className="rounded-md border border-[#E2E8F0] bg-[#F8FAFC] p-3.5 text-xs text-[#475569]">
      <div className="flex items-center gap-2 font-semibold text-[#0F172A]">
        <EyeOff className="h-4 w-4 text-[#64748B]" aria-hidden="true" />
        <span>Grad-CAM Unavailable</span>
      </div>
      <p className="mt-1 leading-relaxed">
        {reason || "Grad-CAM is not available in demo mode."}
      </p>
    </div>
  );
}
