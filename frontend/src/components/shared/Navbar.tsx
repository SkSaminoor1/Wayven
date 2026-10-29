import React from "react";
import Link from "next/link";
import { Compass, ShieldCheck } from "lucide-react";
import { DemoBadge } from "./DemoBadge";

export const Navbar: React.FC = () => {
  return (
    <header className="sticky top-0 z-50 w-full border-b border-stone-200 bg-white/95 backdrop-blur supports-[backdrop-filter]:bg-white/80">
      <div className="container mx-auto px-4 h-16 flex items-center justify-between">
        <Link href="/" className="flex items-center gap-2.5 group">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-amber-600 to-orange-500 flex items-center justify-center text-white shadow-md shadow-orange-500/20 group-hover:scale-105 transition-transform">
            <Compass className="w-6 h-6 animate-spin-slow" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="font-extrabold text-xl tracking-tight text-stone-900">
                Way<span className="text-orange-600">Ven</span>
              </span>
              <span className="text-[10px] font-bold uppercase tracking-wider bg-orange-100 text-orange-800 px-1.5 py-0.5 rounded">
                India
              </span>
            </div>
            <p className="text-[11px] text-stone-500 font-medium">
              Cars & Motorcycle Road-Trip Architecture
            </p>
          </div>
        </Link>

        <nav className="hidden md:flex items-center gap-6 text-sm font-medium text-stone-600">
          <Link href="/#planner" className="hover:text-orange-600 transition-colors">
            Trip Planner
          </Link>
          <Link href="/#corridors" className="hover:text-orange-600 transition-colors">
            Featured Corridors
          </Link>
          <Link href="/#rules" className="hover:text-orange-600 transition-colors">
            Expressway Rules
          </Link>
          <Link href="/health" className="hover:text-orange-600 transition-colors">
            System Health
          </Link>
        </nav>

        <div className="flex items-center gap-3">
          <DemoBadge label="Zero-Spend Mock Mode" />
          <div className="hidden sm:flex items-center gap-1.5 text-xs text-emerald-700 bg-emerald-50 px-2.5 py-1 rounded-md border border-emerald-200">
            <ShieldCheck className="w-3.5 h-3.5 text-emerald-600" />
            <span>₹0 API Spend Active</span>
          </div>
        </div>
      </div>
    </header>
  );
};

