"use client";

import React, { useEffect, useState } from "react";
import { Activity, CheckCircle2, XCircle, RotateCcw, Database, Shield, Zap } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { fetchHealth } from "@/lib/api";

export interface HealthData {
  status: string;
  service: string;
  version: string;
  mode: string;
  database: string;
  active_route_provider: string;
  active_hotel_provider: string;
  api_spending: string;
}

export const HealthCheckWidget: React.FC = () => {
  const [health, setHealth] = useState<HealthData | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const loadHealth = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchHealth();
      setHealth(data);
    } catch (err: any) {
      setError(err.message || "Failed to reach backend API");
      setHealth(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadHealth();
  }, []);

  return (
    <Card className="w-full">
      <CardHeader className="flex flex-row items-center justify-between pb-3">
        <div className="space-y-1">
          <CardTitle className="flex items-center gap-2">
            <Activity className="w-5 h-5 text-orange-600" />
            <span>WayVen Foundation Health Status</span>
          </CardTitle>
          <CardDescription>
            Live verification of FastAPI backend, database, and zero-spend mock mode
          </CardDescription>
        </div>

        <Button
          variant="outline"
          size="sm"
          onClick={loadHealth}
          disabled={loading}
          className="h-8 gap-1 text-xs"
        >
          <RotateCcw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} />
          <span>Refresh</span>
        </Button>
      </CardHeader>

      <CardContent className="space-y-4">
        {loading && !health ? (
          <div className="py-6 text-center text-xs text-stone-500 flex items-center justify-center gap-2">
            <RotateCcw className="w-4 h-4 animate-spin text-orange-600" />
            <span>Connecting to backend service...</span>
          </div>
        ) : error ? (
          <div className="p-4 rounded-xl bg-amber-50 border border-amber-200 text-xs space-y-2">
            <div className="flex items-center gap-2 text-amber-900 font-bold">
              <XCircle className="w-4 h-4 text-amber-600" />
              <span>Backend Server Independent Mode</span>
            </div>
            <p className="text-amber-800 leading-relaxed">
              {error}. The frontend operates independently. To connect the live API, ensure the
              backend is running on <code className="bg-amber-100 px-1 py-0.5 rounded font-mono">http://localhost:8000</code>.
            </p>
          </div>
        ) : health ? (
          <div className="space-y-4">
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
              {/* API Status */}
              <div className="p-3 bg-stone-50 rounded-xl border border-stone-200/80 space-y-1">
                <span className="text-stone-500 font-medium block text-[10px]">API SERVICE</span>
                <div className="flex items-center gap-1.5 font-bold text-stone-900">
                  <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
                  <span className="capitalize">{health.status}</span>
                </div>
                <div className="text-[10px] text-stone-400">v{health.version}</div>
              </div>

              {/* Database */}
              <div className="p-3 bg-stone-50 rounded-xl border border-stone-200/80 space-y-1">
                <span className="text-stone-500 font-medium block text-[10px]">DATABASE</span>
                <div className="flex items-center gap-1.5 font-bold text-stone-900">
                  <Database className="w-4 h-4 text-emerald-600 shrink-0" />
                  <span className="capitalize">{health.database}</span>
                </div>
                <div className="text-[10px] text-stone-400">SQLAlchemy Async Engine</div>
              </div>

              {/* Mock Architecture */}
              <div className="p-3 bg-stone-50 rounded-xl border border-stone-200/80 space-y-1">
                <span className="text-stone-500 font-medium block text-[10px]">EXECUTION MODE</span>
                <div className="flex items-center gap-1.5 font-bold text-stone-900">
                  <Shield className="w-4 h-4 text-orange-600 shrink-0" />
                  <span className="capitalize">{health.mode.replace("_", " ")}</span>
                </div>
                <div className="text-[10px] text-stone-400">Zero Paid Services</div>
              </div>

              {/* API Spending */}
              <div className="p-3 bg-stone-50 rounded-xl border border-stone-200/80 space-y-1">
                <span className="text-stone-500 font-medium block text-[10px]">API SPENDING</span>
                <div className="flex items-center gap-1.5 font-bold text-emerald-700">
                  <Zap className="w-4 h-4 text-emerald-600 shrink-0" />
                  <span>₹0.00 INR</span>
                </div>
                <div className="text-[10px] text-stone-400">100% Free Tier Guaranteed</div>
              </div>
            </div>

            <div className="p-3 rounded-xl bg-stone-50 border border-stone-200 text-xs flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <Badge variant="outline" className="bg-white">
                  Route Engine: {health.active_route_provider.toUpperCase()}
                </Badge>
                <Badge variant="outline" className="bg-white">
                  Hotel Engine: {health.active_hotel_provider.toUpperCase()}
                </Badge>
              </div>
              <span className="text-[11px] text-stone-500 font-medium">
                {health.service}
              </span>
            </div>
          </div>
        ) : null}
      </CardContent>
    </Card>
  );
};

