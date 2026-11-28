import { FlaskConical } from "lucide-react";

export function DemoModeBanner() {
  return (
    <div
      role="status"
      aria-label="Demonstration mode notice"
      className="border-b border-[#FDE68A] bg-[#FFFBEB] text-[#78350F]"
    >
      <div className="mx-auto flex max-w-6xl items-start gap-2.5 px-4 py-2.5 text-xs sm:items-center sm:px-6 lg:px-8 sm:text-sm">
        <FlaskConical className="mt-0.5 h-4 w-4 shrink-0 text-[#B45309] sm:mt-0" aria-hidden="true" />
        <p className="leading-snug">
          <span className="font-semibold">Demo Mode Active:</span>{" "}
          Predictions are fixed simulated examples and are{" "}
          <span className="font-medium">not derived from uploaded media</span>. This
          local research prototype is not a medical diagnostic or screening tool.
        </p>
      </div>
    </div>
  );
}
