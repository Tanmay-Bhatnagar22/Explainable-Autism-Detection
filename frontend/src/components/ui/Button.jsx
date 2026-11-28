import { cn } from "../../lib/utils";

const VARIANTS = {
  primary:
    "bg-[#0F766E] text-white hover:bg-[#0D655E] border-transparent shadow-xs",
  secondary:
    "bg-white text-[#0F172A] border-[#CBD5E1] hover:bg-[#F8FAFC] shadow-xs",
  ghost: "bg-transparent text-[#0F172A] border-transparent hover:bg-[#F1F5F9]",
};

const SIZES = {
  sm: "h-8 px-3 text-xs",
  md: "h-9 px-4 text-sm",
  lg: "h-10 px-5 text-sm",
};

export function Button({
  className,
  variant = "primary",
  size = "md",
  type = "button",
  children,
  ...props
}) {
  return (
    <button
      type={type}
      className={cn(
        "inline-flex items-center justify-center gap-2 rounded-md border font-medium transition-colors disabled:pointer-events-none disabled:opacity-50 cursor-pointer",
        VARIANTS[variant] ?? VARIANTS.primary,
        SIZES[size] ?? SIZES.md,
        className
      )}
      {...props}
    >
      {children}
    </button>
  );
}
