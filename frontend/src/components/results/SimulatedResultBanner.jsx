import { FlaskConical } from "lucide-react";
import { Badge } from "../ui/Badge";

export function SimulatedResultBanner({ mode, message }) {
  return (
    <div
      role="status"
      className="rounded-md border border-[#FDE68A] bg-[#FFFBEB] p-3.5 text-xs text-[#78350F]"
    >
      <div className="flex flex-wrap items-center gap-2">
        <Badge variant="warning">
          <FlaskConical className="h-3 w-3" aria-hidden="true" />
          <span>Simulated Output · {mode === "mock" ? "Mock Mode" : mode}</span>
        </Badge>
      </div>
      <p className="mt-1.5 leading-relaxed">{message}</p>
    </div>
  );
}
