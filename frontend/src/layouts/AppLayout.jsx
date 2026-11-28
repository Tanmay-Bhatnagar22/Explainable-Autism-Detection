import { useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import {
  Activity,
  BarChart3,
  BrainCircuit,
  Home,
  Info,
  Menu,
  Smile,
  X,
} from "lucide-react";
import { DemoModeBanner } from "../components/common/DemoModeBanner";
import { ResearchDisclaimer } from "../components/common/ResearchDisclaimer";
import { BackendStatusBadge } from "../components/common/BackendStatusBadge";

const NAV_ITEMS = [
  { to: "/", label: "Home", icon: Home, end: true },
  { to: "/facial", label: "Facial Analysis", icon: Smile },
  { to: "/behavioral", label: "Behavioural Analysis", icon: Activity },
  { to: "/research", label: "Research", icon: BarChart3 },
  { to: "/about", label: "About", icon: Info },
];

export function AppLayout() {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const navLinkClass = ({ isActive }) =>
    [
      "inline-flex items-center gap-2 rounded-md px-3 py-2 text-sm font-medium transition-colors",
      isActive
        ? "bg-[#CCFBF1] text-[#0F766E]"
        : "text-[#475569] hover:bg-[#F1F5F9] hover:text-[#0F172A]",
    ].join(" ");

  return (
    <div className="flex min-h-screen flex-col bg-[#F8FAFC] text-[#0F172A]">
      <DemoModeBanner />

      <header className="sticky top-0 z-30 border-b border-[#E2E8F0] bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3 sm:px-6 lg:px-8">
          <NavLink
            to="/"
            className="flex items-center gap-2.5 text-[#0F172A] no-underline"
            onClick={() => setMobileMenuOpen(false)}
          >
            <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-[#0F766E] text-white">
              <BrainCircuit className="h-5 w-5" aria-hidden="true" />
            </span>
            <div className="leading-tight">
              <span className="block text-sm font-semibold sm:text-base">
                Explainable Autism Detection
              </span>
              <span className="block text-xs text-[#64748B]">
                Local Research Prototype
              </span>
            </div>
          </NavLink>

          <nav aria-label="Primary navigation" className="hidden items-center gap-1 md:flex">
            {NAV_ITEMS.map(({ to, label, icon: Icon, end }) => (
              <NavLink
                key={to}
                to={to}
                end={end}
                className={navLinkClass}
              >
                <Icon className="h-4 w-4" aria-hidden="true" />
                <span>{label}</span>
              </NavLink>
            ))}
          </nav>

          <div className="flex items-center gap-3">
            <div className="hidden sm:block">
              <BackendStatusBadge />
            </div>
            <button
              type="button"
              className="inline-flex items-center justify-center rounded-md border border-[#E2E8F0] p-2 text-[#475569] hover:bg-[#F1F5F9] md:hidden cursor-pointer"
              aria-expanded={mobileMenuOpen}
              aria-controls="mobile-navigation"
              aria-label={mobileMenuOpen ? "Close navigation menu" : "Open navigation menu"}
              onClick={() => setMobileMenuOpen((open) => !open)}
            >
              {mobileMenuOpen ? (
                <X className="h-5 w-5" aria-hidden="true" />
              ) : (
                <Menu className="h-5 w-5" aria-hidden="true" />
              )}
            </button>
          </div>
        </div>

        {mobileMenuOpen && (
          <nav
            id="mobile-navigation"
            aria-label="Mobile navigation"
            className="border-t border-[#E2E8F0] bg-white px-4 py-3 md:hidden"
          >
            <div className="flex flex-col gap-1">
              {NAV_ITEMS.map(({ to, label, icon: Icon, end }) => (
                <NavLink
                  key={to}
                  to={to}
                  end={end}
                  className={navLinkClass}
                  onClick={() => setMobileMenuOpen(false)}
                >
                  <Icon className="h-4 w-4" aria-hidden="true" />
                  <span>{label}</span>
                </NavLink>
              ))}
            </div>
            <div className="mt-3 border-t border-[#F1F5F9] pt-3 sm:hidden">
              <BackendStatusBadge />
            </div>
          </nav>
        )}
      </header>

      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-8 sm:px-6 lg:px-8">
        <Outlet />
      </main>

      <footer className="border-t border-[#E2E8F0] bg-[#F8FAFC] py-6">
        <div className="mx-auto flex max-w-6xl flex-col gap-4 px-4 sm:px-6 lg:px-8">
          <ResearchDisclaimer />
          <div className="flex flex-col justify-between gap-2 text-xs text-[#64748B] sm:flex-row sm:items-center">
            <p>
              Explainable Multimodal Deep Learning Framework · Local Mock-First MVP
            </p>
            <p>Loopback-only research demonstration · No external inference</p>
          </div>
        </div>
      </footer>
    </div>
  );
}
