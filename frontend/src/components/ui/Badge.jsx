import { cn } from "../../lib/utils";

const VARIANTS = {
  default: "bg-[#F1F5F9] text-[#0F172A] border-[#E2E8F0]",
  primary: "bg-[#CCFBF1] text-[#0F766E] border-[#99F6E4]",
  accent: "bg-[#EEF2FF] text-[#4338CA] border-[#C7D2FE]",
  warning: "bg-[#FEF3C7] text-[#92400E] border-[#FDE68A]",
  danger: "bg-[#FEE2E2] text-[#991B1B] border-[#FECACA]",
};

export function Badge({ className, variant = "default", children, ...props }) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium",
        VARIANTS[variant] ?? VARIANTS.default,
        className
      )}
      {...props}
    >
      {children}
    </span>
  );
}
