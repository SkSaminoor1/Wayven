"use client";

import React, { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { Compass, MapPin, Clock, Route, ArrowRight, RotateCcw } from "lucide-react";
import { fetchFeaturedCorridors } from "@/lib/api";
import { CorridorPreset, VehicleProfile } from "@/lib/types";
import { DemoBadge } from "@/components/shared/DemoBadge";
import { POPULAR_HUBS } from "@/lib/hubs";

// Static fallback corridors in case the API is unavailable
const FALLBACK_CORRIDORS: CorridorPreset[] = [
  {
    id: "mumbai-goa-nh66",
    title: "Mumbai → Goa (NH-66 Coastal)",
    description:
      "The iconic west-coast ride hugging the Arabian Sea through Alibaug, Ratnagiri and the Konkan ghats. 2-wheelers must take scenic NH-66; expressway prohibited.",
    origin: { lat: 18.922, lng: 72.8347, name: "Mumbai, Maharashtra" },
    destination: { lat: 15.4909, lng: 73.8278, name: "Panaji, Goa" },
    distance_km: 585,
    duration_hours: 13,
    recommended_days_car: 1,
    recommended_days_bike: 2,
    polyline: [[18.922, 72.8347], [15.4909, 73.8278]],
  },
  {
    id: "delhi-manali-nh3",
    title: "Delhi → Manali (Himalayan Trail)",
    description:
      "Cross the Beas river, climb the Rohtang Pass and navigate the dramatic Kullu Valley. High altitude demands acclimatisation stops at Mandi and Bhuntar.",
    origin: { lat: 28.6139, lng: 77.209, name: "New Delhi" },
    destination: { lat: 32.2396, lng: 77.1887, name: "Manali, Himachal Pradesh" },
    distance_km: 536,
    duration_hours: 14,
    recommended_days_car: 2,
    recommended_days_bike: 3,
    polyline: [[28.6139, 77.209], [32.2396, 77.1887]],
  },
  {
    id: "bengaluru-ooty-bandipur",
    title: "Bengaluru → Ooty (Bandipur & Nilgiris)",
    description:
      "Traverse the Bandipur Tiger Reserve night curfew (9 PM–6 AM), climb the Nilgiri ghat section and arrive at the Queen of Hill Stations.",
    origin: { lat: 12.9716, lng: 77.5946, name: "Bengaluru, Karnataka" },
    destination: { lat: 11.4102, lng: 76.695, name: "Ooty, Tamil Nadu" },
    distance_km: 268,
    duration_hours: 6.5,
    recommended_days_car: 1,
    recommended_days_bike: 1,
    polyline: [[12.9716, 77.5946], [11.4102, 76.695]],
  },
  {
    id: "delhi-jaipur-nh48",
    title: "Delhi → Jaipur (NH-48 Heritage)",
    description:
      "Sprint down the Delhi-Mumbai Expressway bypass to the Pink City. Fast, flat, well-serviced with NHAI rest areas and COCO fuel pumps every 80 km.",
    origin: { lat: 28.6139, lng: 77.209, name: "New Delhi" },
    destination: { lat: 26.9124, lng: 75.7873, name: "Jaipur, Rajasthan" },
    distance_km: 282,
    duration_hours: 4.5,
    recommended_days_car: 1,
    recommended_days_bike: 1,
    polyline: [[28.6139, 77.209], [26.9124, 75.7873]],
  },
];

const HUB_KEY: Record<string, string> = {
  "Mumbai, Maharashtra": "mumbai",
  "Panaji, Goa": "goa",
  "New Delhi": "delhi",
  "Manali, Himachal Pradesh": "manali",
  "Bengaluru, Karnataka": "bengaluru",
  "Ooty, Tamil Nadu": "ooty",
  "Jaipur, Rajasthan": "jaipur",
};

function findKey(name?: string): string | undefined {
  if (!name) return undefined;
  return HUB_KEY[name];
}

export default function CorridorsPage() {
  const router = useRouter();
  const [corridors, setCorridors] = useState<CorridorPreset[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchFeaturedCorridors()
      .then((data) => {
        setCorridors(data.length > 0 ? data : FALLBACK_CORRIDORS);
      })
      .catch(() => {
        setCorridors(FALLBACK_CORRIDORS);
        setError("Backend unavailable — showing local corridor data.");
      })
      .finally(() => setLoading(false));
  }, []);

  const handlePlanCorridor = (corridor: CorridorPreset, vehicleCat: "car" | "motorcycle") => {
    const origKey = findKey(corridor.origin.name) ?? "mumbai";
    const destKey = findKey(corridor.destination.name) ?? "goa";
    const vehicle: VehicleProfile =
      vehicleCat === "motorcycle"
        ? {
            category: "motorcycle",
            subtype: "adventure",
            fuel_type: "petrol",
            mileage_kmpl: 32,
            tank_range_km: 340,
            ground_clearance_mm: 210,
          }
        : {
            category: "car",
            subtype: "suv",
            fuel_type: "diesel",
            mileage_kmpl: 16,
            tank_range_km: 550,
            ground_clearance_mm: 200,
          };

    const d = new Date();
    d.setDate(d.getDate() + 7);
    const startDate = d.toISOString().slice(0, 10);

    sessionStorage.setItem(
      "wayven_form_config",
      JSON.stringify({ originKey: origKey, destKey, vehicle, startDate })
    );
    router.push("/");
  };

  return (
    <div className="min-h-screen bg-stone-50">
      {/* Page Hero */}
      <div className="bg-slate-950 border-b border-slate-800 py-10">
        <div className="container mx-auto px-4 max-w-5xl">
          <div className="flex items-center gap-2 mb-2">
            <DemoBadge label="Curated Corridors" className="bg-white/10 text-white/80 border-white/20" />
          </div>
          <h1 className="text-2xl sm:text-3xl font-black text-white">Featured Indian Road-Trip Corridors</h1>
          <p className="text-slate-400 text-sm mt-1 max-w-xl">
            Handpicked routes covering coastal highways, Himalayan trails, ghat sections and heritage roads. Click any corridor to pre-fill the planner.
          </p>
        </div>
      </div>

      <div className="container mx-auto px-4 max-w-5xl py-10 space-y-5">
        {error && (
          <div className="p-3 bg-amber-50 border border-amber-200 rounded-xl text-xs text-amber-900">
            {error}
          </div>
        )}

        {loading ? (
          <div className="space-y-4 animate-pulse">
            {[0, 1, 2, 3].map((i) => (
              <div key={i} className="h-40 bg-stone-200 rounded-2xl" />
            ))}
          </div>
        ) : (
          corridors.map((corridor) => (
            <div
              key={corridor.id}
              className="bg-white rounded-2xl border border-stone-200 shadow-sm overflow-hidden"
            >
              <div className="p-5 sm:p-6 space-y-4">
                <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
                  <div className="space-y-1">
                    <h2 className="font-extrabold text-stone-900 text-lg">{corridor.title}</h2>
                    <p className="text-stone-500 text-sm leading-relaxed">{corridor.description}</p>
                  </div>
                  <div className="shrink-0 flex flex-col gap-1 text-right text-xs font-semibold text-stone-600">
                    <span className="flex items-center gap-1 justify-end">
                      <Route className="w-3.5 h-3.5 text-[#176B52]" />
                      {corridor.distance_km} km
                    </span>
                    <span className="flex items-center gap-1 justify-end">
                      <Clock className="w-3.5 h-3.5 text-[#176B52]" />
                      ~{corridor.duration_hours}h drive
                    </span>
                    <span className="flex items-center gap-1 justify-end text-emerald-700">
                      🚗 {corridor.recommended_days_car}d &nbsp;|&nbsp; 🏍️ {corridor.recommended_days_bike}d
                    </span>
                  </div>
                </div>

                <div className="flex flex-wrap gap-2 pt-1 border-t border-stone-100">
                  <div className="flex items-center gap-1 text-xs text-stone-500">
                    <MapPin className="w-3 h-3 text-emerald-600" />
                    {corridor.origin.name}
                  </div>
                  <span className="text-stone-300">→</span>
                  <div className="flex items-center gap-1 text-xs text-stone-500">
                    <MapPin className="w-3 h-3 text-red-500" />
                    {corridor.destination.name}
                  </div>
                  <div className="ml-auto flex gap-2">
                    <button
                      type="button"
                      onClick={() => handlePlanCorridor(corridor, "motorcycle")}
                      className="px-3 py-1.5 text-xs font-bold text-[#176B52] bg-[#E7F0E8] hover:bg-[#DCE5DC] border border-[#DCE5DC] rounded-lg flex items-center gap-1 transition-colors"
                    >
                      🏍️ Plan Bike Trip
                      <ArrowRight className="w-3 h-3" />
                    </button>
                    <button
                      type="button"
                      onClick={() => handlePlanCorridor(corridor, "car")}
                      className="px-3 py-1.5 text-xs font-bold text-stone-700 bg-stone-50 hover:bg-stone-100 border border-stone-200 rounded-lg flex items-center gap-1 transition-colors"
                    >
                      🚗 Plan Car Trip
                      <ArrowRight className="w-3 h-3" />
                    </button>
                  </div>
                </div>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
