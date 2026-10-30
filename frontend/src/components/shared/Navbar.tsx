"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { ShieldCheck, Menu, X } from "lucide-react";
import { DemoBadge } from "./DemoBadge";
import { WayvenLogo } from "./WayvenLogo";

const NAV_LINKS = [
  { label: "Trip Planner", href: "/" },
  { label: "Featured Corridors", href: "/corridors" },
  { label: "Expressway Rules", href: "/expressway-rules" },
  { label: "System Health", href: "/system-health" },
];

export const Navbar: React.FC = () => {
  const pathname = usePathname();
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <header className="sticky top-0 z-50 w-full border-b border-[#DCE5DC] bg-[#FAFAF6]/95 backdrop-blur shadow-sm supports-[backdrop-filter]:bg-[#FAFAF6]/85">
      <div className="container mx-auto px-4 h-16 flex items-center justify-between">
        {/* Brand Logo & Tagline */}
        <div className="flex items-center gap-3">
          <WayvenLogo variant="full" iconSize={38} />
        </div>

        {/* Desktop Nav */}
        <nav className="hidden md:flex items-center gap-1 text-sm font-medium">
          {NAV_LINKS.map(({ label, href }) => {
            const isActive =
              href === "/"
                ? pathname === "/" || pathname === "/trip-results"
                : pathname === href;
            return (
              <Link
                key={href}
                href={href}
                className={`px-3.5 py-1.5 rounded-lg transition-all ${
                  isActive
                    ? "text-[#176B52] bg-[#E7F0E8] font-semibold shadow-xs"
                    : "text-[#202923] hover:text-[#176B52] hover:bg-[#F4F8F3]"
                }`}
              >
                {label}
              </Link>
            );
          })}
        </nav>

        {/* Right Side Badges */}
        <div className="hidden md:flex items-center gap-3">
          <DemoBadge
            label="Zero-Spend Mock Mode"
            className="bg-[#E7F0E8] text-[#124E4A] border-[#DCE5DC]"
          />
          <div className="hidden sm:flex items-center gap-1.5 text-xs font-medium text-[#176B52] bg-[#F4F8F3] px-2.5 py-1 rounded-md border border-[#DCE5DC]">
            <ShieldCheck className="w-3.5 h-3.5 text-[#176B52]" />
            <span>₹0 API Spend Active</span>
          </div>
        </div>

        {/* Mobile hamburger */}
        <button
          type="button"
          className="md:hidden text-[#202923] hover:text-[#176B52] transition-colors p-2"
          onClick={() => setMobileOpen((v) => !v)}
          aria-label="Toggle menu"
        >
          {mobileOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
        </button>
      </div>

      {/* Mobile dropdown */}
      {mobileOpen && (
        <div className="md:hidden bg-[#FAFAF6] border-t border-[#DCE5DC] px-4 pb-4 pt-2 space-y-1 shadow-md">
          {NAV_LINKS.map(({ label, href }) => {
            const isActive =
              href === "/"
                ? pathname === "/" || pathname === "/trip-results"
                : pathname === href;
            return (
              <Link
                key={href}
                href={href}
                onClick={() => setMobileOpen(false)}
                className={`block px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
                  isActive
                    ? "text-[#176B52] bg-[#E7F0E8] font-semibold"
                    : "text-[#202923] hover:text-[#176B52] hover:bg-[#F4F8F3]"
                }`}
              >
                {label}
              </Link>
            );
          })}
          <div className="pt-2 flex flex-col gap-2">
            <DemoBadge
              label="Zero-Spend Mock Mode"
              className="bg-[#E7F0E8] text-[#124E4A] border-[#DCE5DC] self-start"
            />
            <div className="flex items-center gap-1.5 text-xs font-medium text-[#176B52] bg-[#F4F8F3] px-2.5 py-1.5 rounded-md border border-[#DCE5DC] self-start">
              <ShieldCheck className="w-3.5 h-3.5" />
              <span>₹0 API Spend Active</span>
            </div>
          </div>
        </div>
      )}
    </header>
  );
};
