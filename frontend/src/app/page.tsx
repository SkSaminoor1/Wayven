"use client";

import React, { useState, useEffect } from "react";
import {
  Compass,
  MapPin,
  Calendar,
  Sparkles,
  ArrowRight,
  ShieldCheck,
  Fuel,
  Clock,
  IndianRupee,
  AlertTriangle,
  RotateCcw,
  Users,
  BedDouble,
  Sliders,
  Map as MapIcon,
  Mountain,
  SlidersHorizontal,
} from "lucide-react";
import { VehicleSelector } from "@/components/planner/VehicleSelector";
import { PaceSelector } from "@/components/planner/PaceSelector";
import { AdvisoryBanner } from "@/components/planner/AdvisoryBanner";
import { DaySplitTimeline } from "@/components/planner/DaySplitTimeline";
import { CostSummaryCard } from "@/components/planner/CostSummaryCard";
import { ChecklistDrawer } from "@/components/planner/ChecklistDrawer";
import { SchematicRouteVisualizer } from "@/components/planner/SchematicRouteVisualizer";
import { TripMap } from "@/components/map/TripMap";
import { DemoBadge } from "@/components/shared/DemoBadge";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { planTrip, recalculateTripCost } from "@/lib/api";
import {
  TripPlanRequest,
  TripPlanResponse,
  VehicleProfile,
  TravelPace,
  GeoPoint,
  HotelStay,
} from "@/lib/types";
import { formatKm, formatDuration, formatCurrencyINR } from "@/lib/utils";

// Pre-configured Indian Hubs
const POPULAR_HUBS: Record<string, GeoPoint> = {
  mumbai: { lat: 18.922, lng: 72.8347, name: "Mumbai, Maharashtra" },
  goa: { lat: 15.4909, lng: 73.8278, name: "Panaji, Goa" },
  delhi: { lat: 28.6139, lng: 77.209, name: "New Delhi" },
  manali: { lat: 32.2396, lng: 77.1887, name: "Manali, Himachal Pradesh" },
  bengaluru: { lat: 12.9716, lng: 77.5946, name: "Bengaluru, Karnataka" },
  ooty: { lat: 11.4102, lng: 76.695, name: "Ooty, Tamil Nadu" },
  jaipur: { lat: 26.9124, lng: 75.7873, name: "Jaipur, Rajasthan" },
  pune: { lat: 18.5204, lng: 73.8567, name: "Pune, Maharashtra" },
};

export default function HomePage() {
  const [originKey, setOriginKey] = useState<string>("mumbai");
  const [destKey, setDestKey] = useState<string>("goa");
  const [startDate, setStartDate] = useState<string>("2026-11-15");
  const [pace, setPace] = useState<TravelPace>("chill");
  const [travelers, setTravelers] = useState<number>(2);
  const [hotelBudget, setHotelBudget] = useState<number>(3500);

  // Driving Limits
  const [preferredDailyDistance, setPreferredDailyDistance] = useState<number>(280);
  const [maxDrivingDuration, setMaxDrivingDuration] = useState<number>(7.0);

  // Route Toggles
  const [avoidTolls, setAvoidTolls] = useState<boolean>(false);
  const [preferScenic, setPreferScenic] = useState<boolean>(true);

  // View Mode: Interactive Leaflet Map vs Schematic Route Visualizer
  const [viewMode, setViewMode] = useState<"map" | "schematic">("map");

  const [vehicle, setVehicle] = useState<VehicleProfile>({
    category: "motorcycle",
    subtype: "adventure",
    fuel_type: "petrol",
    mileage_kmpl: 32.0,
    tank_range_km: 340.0,
    ground_clearance_mm: 210,
  });

  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [planResult, setPlanResult] = useState<TripPlanResponse | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  // Generate initial plan on load
  useEffect(() => {
    handlePlanTrip();
  }, []);

  const handlePlanTrip = async (customOrigin?: GeoPoint, customDest?: GeoPoint) => {
    setIsLoading(true);
    setErrorMsg(null);

    const orig = customOrigin || POPULAR_HUBS[originKey] || POPULAR_HUBS.mumbai;
    const dest = customDest || POPULAR_HUBS[destKey] || POPULAR_HUBS.goa;

    const req: TripPlanRequest = {
      origin: orig,
      destination: dest,
      start_date: startDate,
      vehicle: vehicle,
      preferences: {
        pace: pace,
        avoid_tolls: avoidTolls,
        avoid_highways: false,
        prefer_scenic: preferScenic,
        allow_night_driving: false,
        travelers: travelers,
        hotel_budget: hotelBudget,
        preferred_daily_distance: preferredDailyDistance,
        max_driving_duration: maxDrivingDuration,
      },
    };

    try {
      const res = await planTrip(req);
      setPlanResult(res);
    } catch (err: any) {
      setErrorMsg(err.message || "Failed to generate road-trip plan.");
    } finally {
      setIsLoading(false);
    }
  };

  const handleSelectHotel = async (dayNumber: number, hotel: HotelStay) => {
    if (!planResult) return;

    // Update selected hotel on that specific day
    const updatedDays = planResult.days.map((d) => {
      if (d.day_number === dayNumber) {
        return { ...d, overnight_stay: hotel };
      }
      return d;
    });

    const selectedHotelIds = updatedDays
      .filter((d) => d.overnight_stay)
      .map((d) => d.overnight_stay!.id);

    try {
      const updatedCost = await recalculateTripCost({
        total_distance_km: planResult.total_distance_km,
        total_days: planResult.total_days,
        vehicle: planResult.vehicle_profile,
        travelers: travelers,
        selected_hotel_ids: selectedHotelIds,
        include_tolls: !avoidTolls,
      });

      setPlanResult({
        ...planResult,
        days: updatedDays,
        cost_breakdown: updatedCost,
      });
    } catch (err) {
      console.error("Failed to recalculate cost:", err);
    }
  };

  const handleSelectPreset = (origKey: string, dKey: string, defaultCat: "motorcycle" | "car") => {
    setOriginKey(origKey);
    setDestKey(dKey);
    const newVehicle: VehicleProfile =
      defaultCat === "motorcycle"
        ? {
            category: "motorcycle",
            subtype: "adventure",
            fuel_type: "petrol",
            mileage_kmpl: 32.0,
            tank_range_km: 340.0,
            ground_clearance_mm: 210,
          }
        : {
            category: "car",
            subtype: "suv",
            fuel_type: "diesel",
            mileage_kmpl: 16.0,
            tank_range_km: 550.0,
            ground_clearance_mm: 200,
          };
    setVehicle(newVehicle);
    handlePlanTrip(POPULAR_HUBS[origKey], POPULAR_HUBS[dKey]);
  };

  return (
    <div className="space-y-10 pb-16">
      {/* Hero Header */}
      <section className="bg-gradient-to-b from-orange-50/70 via-stone-50/40 to-transparent pt-10 pb-6 border-b border-stone-200/60">
        <div className="container mx-auto px-4 max-w-6xl space-y-4">
          <div className="flex flex-wrap items-center gap-2">
            <DemoBadge label="Zero-Spend Mock Engine" />
            <span className="text-xs font-semibold text-stone-500">
              Tailored for Indian Highway &amp; Motorcycle Realities
            </span>
          </div>

          <div className="max-w-3xl space-y-2">
            <h1 className="text-3xl sm:text-5xl font-black tracking-tight text-stone-900 leading-tight">
              India-First Road Trip Planner for{" "}
              <span className="text-transparent bg-clip-text bg-gradient-to-r from-orange-600 to-amber-600">
                Cars &amp; Motorcycles
              </span>
            </h1>
            <p className="text-stone-600 text-sm sm:text-base leading-relaxed">
              Plan intelligent road trips across Indian highway networks with automated 2-wheeler
              expressway detours, Bandipur night wildlife curfews, ghat section fatigue curves,
              COCO fuel pit-stops, and verified staging halts.
            </p>
          </div>

          {/* Preset Buttons */}
          <div id="corridors" className="pt-2">
            <div className="text-xs font-bold text-stone-500 uppercase tracking-wider mb-2">
              Featured Epic Indian Corridors (Instant Load):
            </div>
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={() => handleSelectPreset("mumbai", "goa", "motorcycle")}
                className="px-3 py-1.5 rounded-lg text-xs font-semibold bg-white border border-stone-300 hover:border-orange-500 hover:bg-orange-50/40 transition-colors shadow-2xs flex items-center gap-1.5"
              >
                <span>🌊 Mumbai &rarr; Goa (NH-66 Coastal ADV)</span>
              </button>

              <button
                type="button"
                onClick={() => handleSelectPreset("delhi", "manali", "motorcycle")}
                className="px-3 py-1.5 rounded-lg text-xs font-semibold bg-white border border-stone-300 hover:border-orange-500 hover:bg-orange-50/40 transition-colors shadow-2xs flex items-center gap-1.5"
              >
                <span>🏔️ Delhi &rarr; Manali (Himalayan Trail)</span>
              </button>

              <button
                type="button"
                onClick={() => handleSelectPreset("bengaluru", "ooty", "car")}
                className="px-3 py-1.5 rounded-lg text-xs font-semibold bg-white border border-stone-300 hover:border-orange-500 hover:bg-orange-50/40 transition-colors shadow-2xs flex items-center gap-1.5"
              >
                <span>🌲 Bengaluru &rarr; Ooty (Bandipur &amp; Kalhatti)</span>
              </button>

              <button
                type="button"
                onClick={() => handleSelectPreset("delhi", "jaipur", "car")}
                className="px-3 py-1.5 rounded-lg text-xs font-semibold bg-white border border-stone-300 hover:border-orange-500 hover:bg-orange-50/40 transition-colors shadow-2xs flex items-center gap-1.5"
              >
                <span>🏰 Delhi &rarr; Jaipur (NH-48 Heritage)</span>
              </button>
            </div>
          </div>
        </div>
      </section>

      {/* Main Planner Grid */}
      <section id="planner" className="container mx-auto px-4 max-w-6xl">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
          {/* Left Column: Input Form (5 cols) */}
          <div className="lg:col-span-5 bg-white p-5 sm:p-6 rounded-2xl border border-stone-200 shadow-sm space-y-6">
            <div className="flex items-center justify-between pb-3 border-b border-stone-100">
              <h2 className="font-extrabold text-lg text-stone-900 flex items-center gap-2">
                <Compass className="w-5 h-5 text-orange-600" />
                <span>Configure Road Trip</span>
              </h2>
              <span className="text-xs font-semibold text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded border border-emerald-200">
                Rule-Based Engine
              </span>
            </div>

            {/* Route Locations */}
            <div className="space-y-3">
              <div>
                <label className="block text-xs font-bold text-stone-700 uppercase tracking-wider mb-1 flex items-center gap-1">
                  <MapPin className="w-3.5 h-3.5 text-emerald-600" />
                  <span>Origin City</span>
                </label>
                <select
                  value={originKey}
                  onChange={(e) => setOriginKey(e.target.value)}
                  className="w-full bg-stone-50 border border-stone-300 rounded-xl p-2.5 text-stone-800 text-sm font-semibold focus:ring-2 focus:ring-orange-500"
                >
                  <option value="mumbai">Mumbai, Maharashtra</option>
                  <option value="delhi">New Delhi</option>
                  <option value="bengaluru">Bengaluru, Karnataka</option>
                  <option value="pune">Pune, Maharashtra</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-bold text-stone-700 uppercase tracking-wider mb-1 flex items-center gap-1">
                  <MapPin className="w-3.5 h-3.5 text-red-600" />
                  <span>Destination City</span>
                </label>
                <select
                  value={destKey}
                  onChange={(e) => setDestKey(e.target.value)}
                  className="w-full bg-stone-50 border border-stone-300 rounded-xl p-2.5 text-stone-800 text-sm font-semibold focus:ring-2 focus:ring-orange-500"
                >
                  <option value="goa">Panaji, Goa</option>
                  <option value="manali">Manali, Himachal Pradesh</option>
                  <option value="ooty">Ooty, Tamil Nadu</option>
                  <option value="jaipur">Jaipur, Rajasthan</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-bold text-stone-700 uppercase tracking-wider mb-1 flex items-center gap-1">
                  <Calendar className="w-3.5 h-3.5 text-orange-600" />
                  <span>Departure Date</span>
                </label>
                <input
                  type="date"
                  value={startDate}
                  onChange={(e) => setStartDate(e.target.value)}
                  className="w-full bg-stone-50 border border-stone-300 rounded-xl p-2 text-stone-800 text-xs font-semibold focus:ring-2 focus:ring-orange-500"
                />
              </div>

              {/* Passengers & Hotel Budget */}
              <div className="grid grid-cols-2 gap-2 pt-1">
                <div>
                  <label className="block text-xs font-bold text-stone-700 uppercase tracking-wider mb-1 flex items-center gap-1">
                    <Users className="w-3 h-3 text-stone-500" />
                    <span>Travelers</span>
                  </label>
                  <select
                    value={travelers}
                    onChange={(e) => setTravelers(parseInt(e.target.value) || 1)}
                    className="w-full bg-stone-50 border border-stone-300 rounded-xl p-2 text-stone-800 text-xs font-semibold focus:ring-2 focus:ring-orange-500"
                  >
                    <option value={1}>1 Solo Rider/Driver (1 Room)</option>
                    <option value={2}>2 Travelers (1 Room)</option>
                    <option value={3}>3 Travelers (2 Rooms)</option>
                    <option value={4}>4 Travelers (2 Rooms)</option>
                    <option value={5}>5 Travelers (3 Rooms)</option>
                    <option value={6}>6 Travelers (3 Rooms)</option>
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-bold text-stone-700 uppercase tracking-wider mb-1 flex items-center gap-1">
                    <BedDouble className="w-3 h-3 text-stone-500" />
                    <span>Max Room Budget</span>
                  </label>
                  <select
                    value={hotelBudget}
                    onChange={(e) => setHotelBudget(parseFloat(e.target.value) || 3500)}
                    className="w-full bg-stone-50 border border-stone-300 rounded-xl p-2 text-stone-800 text-xs font-semibold focus:ring-2 focus:ring-orange-500"
                  >
                    <option value={1800}>₹1,800 (Budget Transit)</option>
                    <option value={3500}>₹3,500 (Midscale Inn)</option>
                    <option value={5500}>₹5,500 (Premium Resort)</option>
                    <option value={8000}>₹8,000+ (Luxury Gateway)</option>
                  </select>
                </div>
              </div>
            </div>

            {/* Vehicle Selector */}
            <div className="pt-2 border-t border-stone-100">
              <VehicleSelector value={vehicle} onChange={setVehicle} />
            </div>

            {/* Driving Limits & Pace */}
            <div className="pt-2 border-t border-stone-100 space-y-3">
              <PaceSelector value={pace} category={vehicle.category} onChange={setPace} />

              <div className="p-3 bg-stone-50 rounded-xl border border-stone-200/80 space-y-3">
                <div className="flex items-center justify-between text-xs font-bold text-stone-800">
                  <span className="flex items-center gap-1.5">
                    <SlidersHorizontal className="w-3.5 h-3.5 text-orange-600" />
                    <span>Driving Limits &amp; Constraints</span>
                  </span>
                </div>

                <div className="space-y-1">
                  <div className="flex justify-between text-xs text-stone-600">
                    <span>Target Daily Distance:</span>
                    <span className="font-bold text-stone-900">{preferredDailyDistance} km</span>
                  </div>
                  <input
                    type="range"
                    min="150"
                    max="650"
                    step="25"
                    value={preferredDailyDistance}
                    onChange={(e) => setPreferredDailyDistance(parseInt(e.target.value) || 280)}
                    className="w-full accent-orange-600 cursor-pointer"
                  />
                </div>

                <div className="space-y-1">
                  <div className="flex justify-between text-xs text-stone-600">
                    <span>Max Daily Driving Time:</span>
                    <span className="font-bold text-stone-900">{maxDrivingDuration} hours</span>
                  </div>
                  <input
                    type="range"
                    min="4"
                    max="12"
                    step="0.5"
                    value={maxDrivingDuration}
                    onChange={(e) => setMaxDrivingDuration(parseFloat(e.target.value) || 7.0)}
                    className="w-full accent-orange-600 cursor-pointer"
                  />
                </div>

                <div className="flex items-center justify-between pt-1 text-xs">
                  <label className="flex items-center gap-2 cursor-pointer select-none text-stone-700">
                    <input
                      type="checkbox"
                      checked={avoidTolls}
                      onChange={(e) => setAvoidTolls(e.target.checked)}
                      className="rounded text-orange-600 focus:ring-orange-500"
                    />
                    <span>Avoid FASTag Tolls</span>
                  </label>

                  <label className="flex items-center gap-2 cursor-pointer select-none text-stone-700">
                    <input
                      type="checkbox"
                      checked={preferScenic}
                      onChange={(e) => setPreferScenic(e.target.checked)}
                      className="rounded text-orange-600 focus:ring-orange-500"
                    />
                    <span>Prefer Scenic Roads</span>
                  </label>
                </div>
              </div>
            </div>

            {/* Submit Action */}
            <button
              type="button"
              disabled={isLoading}
              onClick={() => handlePlanTrip()}
              className="w-full py-3.5 rounded-xl bg-orange-600 hover:bg-orange-700 text-white font-extrabold text-sm flex items-center justify-center gap-2 shadow-md shadow-orange-600/25 transition-all disabled:opacity-50 cursor-pointer"
            >
              {isLoading ? (
                <>
                  <RotateCcw className="w-4 h-4 animate-spin" />
                  <span>Analyzing Highway Corridors...</span>
                </>
              ) : (
                <>
                  <Sparkles className="w-4 h-4" />
                  <span>Recalculate Road-Trip Plan</span>
                  <ArrowRight className="w-4 h-4" />
                </>
              )}
            </button>
          </div>

          {/* Right Column: Interactive Results (7 cols) */}
          <div className="lg:col-span-7 space-y-6">
            {/* Error State */}
            {errorMsg && (
              <div className="p-4 bg-red-50 border border-red-200 rounded-2xl text-red-950 text-xs sm:text-sm space-y-2">
                <div className="flex items-center gap-2 font-bold text-red-800">
                  <AlertTriangle className="w-4 h-4 text-red-600 shrink-0" />
                  <span>Trip Planning Constraint Notice</span>
                </div>
                <p className="leading-relaxed opacity-95">{errorMsg}</p>
                <div className="pt-1">
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => {
                      setMaxDrivingDuration(7.5);
                      setPreferredDailyDistance(320);
                      handlePlanTrip();
                    }}
                    className="h-7 text-xs bg-white text-stone-800"
                  >
                    Reset to Recommended Highway Limits
                  </Button>
                </div>
              </div>
            )}

            {/* Loading State */}
            {isLoading && (
              <div className="bg-white p-8 rounded-2xl border border-stone-200 shadow-sm space-y-6 text-center animate-pulse">
                <div className="w-12 h-12 rounded-2xl bg-orange-100 text-orange-600 flex items-center justify-center mx-auto">
                  <Compass className="w-6 h-6 animate-spin-slow" />
                </div>
                <div className="space-y-2 max-w-md mx-auto">
                  <h3 className="font-extrabold text-base text-stone-900">
                    Computing Indian Highway Itinerary...
                  </h3>
                  <p className="text-xs text-stone-500">
                    Applying 2-wheeler expressway prohibitions, evaluating transit stopover towns,
                    and ranking secure parking stays.
                  </p>
                </div>
                <div className="h-4 bg-stone-100 rounded-full w-3/4 mx-auto" />
                <div className="h-28 bg-stone-50 rounded-xl" />
              </div>
            )}

            {/* Result State */}
            {!isLoading && planResult && (
              <>
                {/* Result Header Card */}
                <div className="bg-white p-5 rounded-2xl border border-stone-200 shadow-sm space-y-3">
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                    <div>
                      <div className="flex items-center gap-2">
                        <DemoBadge label="SIMULATION OUTPUT" />
                        <span className="text-xs text-stone-400 font-medium">
                          Route Engine: {planResult.route_provider.toUpperCase()}
                        </span>
                      </div>
                      <h2 className="text-xl font-black text-stone-900 mt-1">
                        {planResult.title}
                      </h2>
                    </div>

                    <div className="text-right shrink-0">
                      <div className="text-2xl font-black text-orange-600">
                        {planResult.total_days} {planResult.total_days > 1 ? "Days" : "Day"}
                      </div>
                      <div className="text-[11px] text-stone-500 font-medium">
                        Recommended Duration
                      </div>
                    </div>
                  </div>

                  {/* Summary Metric Strip */}
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 pt-2 border-t border-stone-100 text-xs">
                    <div className="p-2.5 bg-stone-50 rounded-xl border border-stone-200/60">
                      <span className="text-stone-500 block text-[10px] font-semibold">TOTAL DISTANCE</span>
                      <span className="font-extrabold text-stone-900 text-sm">
                        {formatKm(planResult.total_distance_km)}
                      </span>
                    </div>

                    <div className="p-2.5 bg-stone-50 rounded-xl border border-stone-200/60">
                      <span className="text-stone-500 block text-[10px] font-semibold">EST. DRIVING TIME</span>
                      <span className="font-extrabold text-stone-900 text-sm">
                        {formatDuration(planResult.total_duration_hours)}
                      </span>
                    </div>

                    <div className="p-2.5 bg-stone-50 rounded-xl border border-stone-200/60">
                      <span className="text-stone-500 block text-[10px] font-semibold">TOTAL BUDGET (INR)</span>
                      <span className="font-extrabold text-emerald-700 text-sm">
                        {formatCurrencyINR(planResult.cost_breakdown.total_inr)}
                      </span>
                    </div>

                    <div className="p-2.5 bg-stone-50 rounded-xl border border-stone-200/60">
                      <span className="text-stone-500 block text-[10px] font-semibold">PER PERSON</span>
                      <span className="font-extrabold text-emerald-700 text-sm">
                        {formatCurrencyINR(planResult.cost_breakdown.cost_per_person_inr || planResult.cost_breakdown.total_inr)}
                      </span>
                    </div>
                  </div>
                </div>

                {/* View Switcher: Interactive Map vs Schematic Milestones */}
                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-1 p-1 bg-stone-100 rounded-xl border border-stone-200">
                      <button
                        type="button"
                        onClick={() => setViewMode("map")}
                        className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-bold transition-all ${
                          viewMode === "map"
                            ? "bg-white text-stone-900 shadow-2xs border border-stone-200"
                            : "text-stone-600 hover:text-stone-900"
                        }`}
                      >
                        <MapIcon className="w-3.5 h-3.5 text-orange-600" />
                        <span>Interactive Leaflet Map</span>
                      </button>

                      <button
                        type="button"
                        onClick={() => setViewMode("schematic")}
                        className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-bold transition-all ${
                          viewMode === "schematic"
                            ? "bg-white text-stone-900 shadow-2xs border border-stone-200"
                            : "text-stone-600 hover:text-stone-900"
                        }`}
                      >
                        <Mountain className="w-3.5 h-3.5 text-orange-600" />
                        <span>Schematic Route Progression</span>
                      </button>
                    </div>

                    <span className="text-[10px] text-stone-500 font-semibold hidden sm:inline">
                      100% Zero-Spend Visualization
                    </span>
                  </div>

                  {viewMode === "map" ? (
                    <TripMap
                      polyline={planResult.full_route_polyline}
                      origin={planResult.origin}
                      destination={planResult.destination}
                      stagingStops={planResult.days
                        .filter((d) => d.overnight_stay)
                        .map((d) => ({
                          lat: d.overnight_stay!.location.lat,
                          lng: d.overnight_stay!.location.lng,
                          name: d.overnight_stay!.city,
                        }))}
                    />
                  ) : (
                    <SchematicRouteVisualizer
                      days={planResult.days}
                      originName={planResult.origin.name || "Origin"}
                      destinationName={planResult.destination.name || "Destination"}
                      totalDistanceKm={planResult.total_distance_km}
                      totalDurationHours={planResult.total_duration_hours}
                      category={planResult.vehicle_profile.category}
                    />
                  )}
                </div>

                {/* Highway Advisories & Expressway Restrictions */}
                <AdvisoryBanner advisories={planResult.vehicle_advisories} />

                {/* Day-by-Day Timeline with Interactive Hotel Switching */}
                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <h3 className="font-extrabold text-base text-stone-900">
                      Day-by-Day Itinerary &amp; Staging Stops
                    </h3>
                    <span className="text-xs text-stone-500 font-medium">
                      Pace: {planResult.preferences.pace.toUpperCase()}
                    </span>
                  </div>

                  <DaySplitTimeline
                    days={planResult.days}
                    category={planResult.vehicle_profile.category}
                    onSelectHotel={handleSelectHotel}
                  />
                </div>

                {/* Cost Breakdown */}
                <CostSummaryCard
                  cost={planResult.cost_breakdown}
                  category={planResult.vehicle_profile.category}
                />

                {/* Packing Checklist */}
                <ChecklistDrawer categories={planResult.packing_checklist} />
              </>
            )}

            {/* Empty State */}
            {!isLoading && !planResult && !errorMsg && (
              <div className="bg-white p-8 rounded-2xl border border-stone-200 shadow-sm text-center space-y-4">
                <div className="w-12 h-12 rounded-2xl bg-orange-100 text-orange-600 flex items-center justify-center mx-auto">
                  <Compass className="w-6 h-6" />
                </div>
                <div className="space-y-1">
                  <h3 className="font-extrabold text-base text-stone-900">
                    Ready to Plan Your Indian Highway Road Trip
                  </h3>
                  <p className="text-xs text-stone-500 max-w-sm mx-auto">
                    Choose your origin, destination, and vehicle type on the left to calculate an
                    optimized route with verified transit staging stays.
                  </p>
                </div>
              </div>
            )}
          </div>
        </div>
      </section>

      {/* Rules & Architectural Philosophy Section */}
      <section id="rules" className="container mx-auto px-4 max-w-6xl pt-6">
        <div className="bg-white p-6 sm:p-8 rounded-3xl border border-stone-200 space-y-6">
          <div className="max-w-2xl space-y-1">
            <h3 className="text-xl font-extrabold text-stone-900">
              WayVen India-First Highway Architecture
            </h3>
            <p className="text-xs sm:text-sm text-stone-600">
              Why generic route engines fail on Indian journeys and how our rule engine handles them.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
            <div className="p-4 bg-stone-50 rounded-2xl border border-stone-200/80 space-y-2">
              <div className="w-8 h-8 rounded-xl bg-orange-100 text-orange-800 flex items-center justify-center font-bold">
                1
              </div>
              <h4 className="font-bold text-stone-900 text-sm">Expressway Two-Wheeler Bans</h4>
              <p className="text-stone-600 leading-relaxed">
                NE-4 Delhi-Mumbai, Samruddhi Mahamarg, and Bengaluru-Mysuru Expressway prohibit
                motorcycles by law. WayVen enforces automated highway detours onto scenic NH/SH
                corridors.
              </p>
            </div>

            <div className="p-4 bg-stone-50 rounded-2xl border border-stone-200/80 space-y-2">
              <div className="w-8 h-8 rounded-xl bg-amber-100 text-amber-800 flex items-center justify-center font-bold">
                2
              </div>
              <h4 className="font-bold text-stone-900 text-sm">Wildlife Night Curfews</h4>
              <p className="text-stone-600 leading-relaxed">
                Bandipur National Park (NH-766) and Mudumalai close gates from 9:00 PM to 6:00 AM.
                WayVen calculates safe staging towns (Gundlupet/Gudalur) before sunset.
              </p>
            </div>

            <div className="p-4 bg-stone-50 rounded-2xl border border-stone-200/80 space-y-2">
              <div className="w-8 h-8 rounded-xl bg-emerald-100 text-emerald-800 flex items-center justify-center font-bold">
                3
              </div>
              <h4 className="font-bold text-stone-900 text-sm">100% Zero-Spend Mock Mode</h4>
              <p className="text-stone-600 leading-relaxed">
                Pre-computed Indian road trip polylines, terrain curvature models, and curated demo
                hotels enable complete offline simulation with zero API key dependencies or paid
                services.
              </p>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
