"use client";

import React from "react";
import Link from "next/link";
import { ArrowLeft } from "lucide-react";
import { HealthCheckWidget } from "@/components/shared/HealthCheckWidget";
import { Button } from "@/components/ui/button";

export default function HealthPage() {
  return (
    <div className="container mx-auto px-4 max-w-4xl py-10 space-y-6">
      <div className="flex items-center justify-between">
        <Link href="/">
          <Button variant="ghost" size="sm" className="gap-1.5 text-xs">
            <ArrowLeft className="w-3.5 h-3.5" />
            <span>Back to Wayven Planner</span>
          </Button>
        </Link>
        <span className="text-xs font-semibold text-stone-500">System Diagnostics</span>
      </div>

      <div className="space-y-2">
        <h1 className="text-2xl sm:text-3xl font-black text-stone-900 tracking-tight">
          System Foundation Health &amp; Diagnostics
        </h1>
        <p className="text-stone-600 text-xs sm:text-sm leading-relaxed">
          Independent health check probe verifying Next.js frontend state, FastAPI REST API,
          asynchronous database connectivity, and zero-spend mock mode enforcement.
        </p>
      </div>

      <HealthCheckWidget />
    </div>
  );
}
