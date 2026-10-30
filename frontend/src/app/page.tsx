"use client";

import React, { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import {
  Compass,
  MapPin,
  Calendar,
  Sparkles,
  ArrowRight,
  RotateCcw,
  Users,
  BedDouble,
  ChevronDown,
  ChevronUp,
  SlidersHorizontal,
  AlertTriangle,
  Route,
  Shield,
  Zap,
} from "lucide-react";
import { VehicleSelector } from "@/components/planner/VehicleSelector";
import { PaceSelector } from "@/components/planner/PaceSelector";
import { AITripPlanner } from "@/components/planner/AITripPlanner";
import { DemoBadge } from "@/components/shared/DemoBadge";
import { planTrip, fetchTripPackages, fetchHealth } from "@/lib/api";
import {
  TripPlanRequest,
  VehicleProfile,
  TravelPace,
  GeoPoint,
} from "@/lib/types";
import { POPULAR_HUBS } from "@/lib/hubs";

const ORIGIN_OPTIONS = ["mumbai", "delhi", "bengaluru", "pune"];
const DEST_OPTIONS = ["goa", "manali", "ooty", "jaipur"];

const FEATURED_CORRIDORS = [
  { orig: "mumbai", dest: "goa", cat: "motorcycle" as const, label: "🌊 Mumbai → Goa", sub: "NH-66 Coastal ADV" },
  { orig: "delhi", dest: "manali", cat: "motorcycle" as const, label: "🏔️ Delhi → Manali", sub: "Himalayan Trail" },
  { orig: "bengaluru", dest: "ooty", cat: "car" as const, label: "🌲 Bengaluru → Ooty", sub: "Bandipur & Nilgiris" },
  { orig: "delhi", dest: "jaipur", cat: "car" as const, label: "🏰 Delhi → Jaipur", sub: "NH-48 Heritage" },
];

const WHY_WAYVEN = [
  {
    icon: Route,
    color: "text-[#176B52]",
    bg: "bg-[#E7F0E8]",
    title: "India-Specific Rules",
    body: "Automated 2-wheeler expressway detours, Bandipur night curfews, ghat fatigue curves and COCO pit-stop planning.",
  },
  {
    icon: Shield,
    color: "text-emerald-600",
    bg: "bg-emerald-50",
    title: "100% Zero-Spend Mock",
    body: "Pre-computed polylines, terrain models and curated demo hotels — complete offline simulation with zero API keys.",
  },
  {
    icon: Zap,
    color: "text-amber-600",
    bg: "bg-amber-50",
    title: "Instant Recalculation",
    body: "Swap hotels, adjust travelers or change your budget and see the full cost breakdown update in real time.",
  },
];

export default function HomePage() {
  const router = useRouter();

  // ── Form State ──────────────────────────────────────────────────────────
  const [originKey, setOriginKey] = useState<string>("mumbai");
  const [destKey, setDestKey] = useState<string>("goa");
  const [startDate, setStartDate] = useState<string>(() => {
    const d = new Date();
    d.setDate(d.getDate() + 7);
    return d.toISOString().slice(0, 10);
  });
  const [pace, setPace] = useState<TravelPace>("chill");
  const [travelers, setTravelers] = useState<number>(2);
  const [hotelBudget, setHotelBudget] = useState<number>(3500);
  const [preferredDailyDistance, setPreferredDailyDistance] = useState<number>(280);
  const [maxDrivingDuration, setMaxDrivingDuration] = useState<number>(7.0);
  const [avoidTolls, setAvoidTolls] = useState<boolean>(false);
  const [preferScenic, setPreferScenic] = useState<boolean>(true);
  const [vehicle, setVehicle] = useState<VehicleProfile>({
    category: "motorcycle",
    subtype: "adventure",
    fuel_type: "petrol",
    mileage_kmpl: 32.0,
    tank_range_km: 340.0,
    ground_clearance_mm: 210,
  });

  // ── UI State ─────────────────────────────────────────────────────────────
  const [planningMode, setPlanningMode] = useState<"ai" | "manual">("manual");
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [advancedOpen, setAdvancedOpen] = useState<boolean>(false);
  const [heroImgError, setHeroImgError] = useState<boolean>(false);
  const [aiStatus, setAiStatus] = useState<{
    provider: string;
    simulated: boolean;
    model?: string;
  } | null>(null);

  // Probe backend AI & mock mode on mount
  useEffect(() => {
    fetchHealth()
      .then((data) => {
        if (data?.ai) {
          setAiStatus({
            provider: data.ai.provider || "mock",
            simulated: data.ai.simulated ?? true,
            model: data.ai.model,
          });
        }
      })
      .catch(() => {
        setAiStatus({
          provider: "mock",
          simulated: true,
        });
      });
  }, []);

  // Restore form config from sessionStorage (Edit Trip flow)
  useEffect(() => {
    try {
      const saved = sessionStorage.getItem("wayven_form_config");
      if (saved) {
        const cfg = JSON.parse(saved);
        if (cfg.originKey) setOriginKey(cfg.originKey);
        if (cfg.destKey) setDestKey(cfg.destKey);
        if (cfg.startDate) setStartDate(cfg.startDate);
        if (cfg.pace) setPace(cfg.pace);
        if (cfg.travelers) setTravelers(cfg.travelers);
        if (cfg.hotelBudget) setHotelBudget(cfg.hotelBudget);
        if (cfg.preferredDailyDistance) setPreferredDailyDistance(cfg.preferredDailyDistance);
        if (cfg.maxDrivingDuration) setMaxDrivingDuration(cfg.maxDrivingDuration);
        if (typeof cfg.avoidTolls === "boolean") setAvoidTolls(cfg.avoidTolls);
        if (typeof cfg.preferScenic === "boolean") setPreferScenic(cfg.preferScenic);
        if (cfg.vehicle) setVehicle(cfg.vehicle);
      }
    } catch {
      // ignore stale storage
    }
  }, []);

  const handlePlanTrip = async (customOrig?: GeoPoint, customDest?: GeoPoint) => {
    if (originKey === destKey && !customOrig) {
      setErrorMsg("Origin and destination must be different cities.");
      return;
    }
    const today = new Date();
    today.setHours(0, 0, 0, 0);
    if (!customOrig && new Date(startDate) < today) {
      setErrorMsg("Departure date cannot be in the past.");
      return;
    }

    setIsLoading(true);
    setErrorMsg(null);

    const orig = customOrig || POPULAR_HUBS[originKey] || POPULAR_HUBS.mumbai;
    const dest = customDest || POPULAR_HUBS[destKey] || POPULAR_HUBS.goa;

    const formConfig = {
      originKey,
      destKey,
      startDate,
      pace,
      travelers,
      hotelBudget,
      preferredDailyDistance,
      maxDrivingDuration,
      avoidTolls,
      preferScenic,
      vehicle,
    };

    const req: TripPlanRequest = {
      origin: orig,
      destination: dest,
      start_date: startDate,
      vehicle,
      preferences: {
        pace,
        avoid_tolls: avoidTolls,
        avoid_highways: false,
        prefer_scenic: preferScenic,
        allow_night_driving: false,
        travelers,
        hotel_budget: hotelBudget,
        preferred_daily_distance: preferredDailyDistance,
        max_driving_duration: maxDrivingDuration,
      },
    };

    try {
      const res = await planTrip(req);

      // Best-effort fetch packages for multi-package selection
      try {
        const packagesRes = await fetchTripPackages(req);
        if (packagesRes && packagesRes.packages && packagesRes.packages.length > 0) {
          sessionStorage.setItem("wayven_packages_result", JSON.stringify(packagesRes));
          sessionStorage.setItem("wayven_selected_package_id", packagesRes.packages[0].package_id);
        }
      } catch (e) {
        sessionStorage.removeItem("wayven_packages_result");
        sessionStorage.removeItem("wayven_selected_package_id");
      }

      sessionStorage.setItem("wayven_form_config", JSON.stringify(formConfig));
      sessionStorage.setItem("wayven_trip_result", JSON.stringify(res));
      router.push("/trip-results");
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to generate road-trip plan.";
      setErrorMsg(msg);
      setIsLoading(false);
    }
  };

  const handleAIPlanTrip = async (req: TripPlanRequest) => {
    setIsLoading(true);
    setErrorMsg(null);

    const origKeyMatch = Object.entries(POPULAR_HUBS).find(
      ([_, hub]) => Math.abs(hub.lat - req.origin.lat) < 0.05 && Math.abs(hub.lng - req.origin.lng) < 0.05
    );
    const destKeyMatch = Object.entries(POPULAR_HUBS).find(
      ([_, hub]) => Math.abs(hub.lat - req.destination.lat) < 0.05 && Math.abs(hub.lng - req.destination.lng) < 0.05
    );

    const formConfig = {
      originKey: origKeyMatch ? origKeyMatch[0] : originKey,
      destKey: destKeyMatch ? destKeyMatch[0] : destKey,
      startDate: req.start_date || startDate,
      pace: req.preferences.pace,
      travelers: req.preferences.travelers || 2,
      hotelBudget: req.preferences.hotel_budget || 3500,
      preferredDailyDistance: req.preferences.preferred_daily_distance || 300,
      maxDrivingDuration: req.preferences.max_driving_duration || 7.0,
      avoidTolls: req.preferences.avoid_tolls,
      preferScenic: req.preferences.prefer_scenic,
      vehicle: req.vehicle,
    };

    try {
      const res = await planTrip(req);

      // Best-effort fetch packages for multi-package selection
      try {
        const packagesRes = await fetchTripPackages(req);
        if (packagesRes && packagesRes.packages && packagesRes.packages.length > 0) {
          sessionStorage.setItem("wayven_packages_result", JSON.stringify(packagesRes));
          sessionStorage.setItem("wayven_selected_package_id", packagesRes.packages[0].package_id);
        }
      } catch (e) {
        sessionStorage.removeItem("wayven_packages_result");
        sessionStorage.removeItem("wayven_selected_package_id");
      }

      sessionStorage.setItem("wayven_form_config", JSON.stringify(formConfig));
      sessionStorage.setItem("wayven_trip_result", JSON.stringify(res));
      router.push("/trip-results");
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to generate road-trip plan.";
      setErrorMsg(msg);
      setIsLoading(false);
      throw err;
    }
  };

  const handleSelectPreset = (
    orig: string,
    dest: string,
    defaultCat: "motorcycle" | "car"
  ) => {
    setOriginKey(orig);
    setDestKey(dest);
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
    handlePlanTrip(POPULAR_HUBS[orig], POPULAR_HUBS[dest]);
  };

  const minDate = new Date();
  minDate.setDate(minDate.getDate() + 1);
  const minDateStr = minDate.toISOString().slice(0, 10);

  return (
    <div>
      {/* ── Hero Section ──────────────────────────────────────────────── */}
      <section className="relative min-h-[92vh] flex flex-col items-center justify-center overflow-hidden">
        {/* Background image with CSS gradient fallback */}
        {!heroImgError ? (
          <img
            src="https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=1600&q=80&auto=format&fit=crop"
            alt="Scenic Indian mountain highway"
            className="absolute inset-0 w-full h-full object-cover object-center"
            onError={() => setHeroImgError(true)}
            loading="eager"
          />
        ) : (
          <div
            className="absolute inset-0"
            style={{
              background:
                "linear-gradient(145deg, #0f1f2e 0%, #1a3a2a 35%, #2d5a1b 60%, #7c3f0a 82%, #c8820a 100%)",
            }}
          />
        )}
        {/* Dark overlay */}
        <div className="absolute inset-0 bg-gradient-to-b from-black/60 via-black/45 to-black/70" />

        {/* Hero content */}
        <div className="relative z-10 w-full max-w-4xl mx-auto px-4 py-10 flex flex-col items-center text-center gap-4">
          <div className="flex items-center gap-2">
            <DemoBadge
              label="Zero-Spend Mock Engine"
              className="bg-white/15 text-white border-white/30"
            />
            <span className="text-xs font-semibold text-white/70 hidden sm:inline">
              Tailored for Indian Highway &amp; Motorcycle Realities
            </span>
          </div>

          <h1 className="text-3xl sm:text-5xl font-black tracking-tight text-white leading-tight drop-shadow-lg">
            Plan Your Perfect{" "}
            <span className="text-transparent bg-clip-text bg-gradient-to-r from-emerald-300 via-[#E8C56A] to-emerald-200">
              Road Trip
            </span>{" "}
            Across India
          </h1>
          <p className="text-white/75 text-sm sm:text-base max-w-xl leading-relaxed">
            Intelligent itineraries with 2-wheeler expressway detours, Bandipur night
            curfews, ghat-section fatigue curves, COCO pit-stops, and curated staging halts.
          </p>

          {/* ── Floating Form Card ─────────────────────────────────── */}
          <div className="w-full mt-4 bg-white rounded-3xl shadow-2xl shadow-black/30 overflow-hidden">
            {/* Card Header */}
            <div className="flex items-center justify-between px-6 pt-5 pb-3 border-b border-stone-100">
              <h2 className="font-extrabold text-base text-stone-900 flex items-center gap-2">
                <Compass className="w-5 h-5 text-[#176B52]" />
                <span>{planningMode === "ai" ? "Plan with Wayven AI" : "Configure Road Trip"}</span>
              </h2>
              <span className="text-xs font-semibold text-emerald-700 bg-emerald-50 px-2.5 py-0.5 rounded-full border border-emerald-200">
                {planningMode === "ai"
                  ? (aiStatus?.simulated ?? true ? "Zero-Spend AI" : "AI Provider Ready")
                  : "Rule-Based Engine"}
              </span>
            </div>

            {/* Mode Switcher */}
            <div className="px-5 sm:px-6 pt-4 pb-1">
              <div className="grid grid-cols-2 p-1 bg-stone-100/90 rounded-2xl border border-stone-200">
                <button
                  type="button"
                  onClick={() => setPlanningMode("ai")}
                  className={`flex items-center justify-center gap-2 py-2.5 px-3 rounded-xl text-xs font-extrabold transition-all cursor-pointer ${
                    planningMode === "ai"
                      ? "bg-white text-[#176B52] shadow-sm ring-1 ring-stone-900/5"
                      : "text-stone-600 hover:text-stone-900"
                  }`}
                  data-testid="mode-tab-ai"
                >
                  <Sparkles className="w-4 h-4 text-[#176B52]" />
                  <span>Plan with AI</span>
                  <span className="bg-[#E7F0E8] text-[#176B52] text-[10px] font-bold px-1.5 py-0.5 rounded-full border border-emerald-300">
                    New
                  </span>
                </button>
                <button
                  type="button"
                  onClick={() => setPlanningMode("manual")}
                  className={`flex items-center justify-center gap-2 py-2.5 px-3 rounded-xl text-xs font-extrabold transition-all cursor-pointer ${
                    planningMode === "manual"
                      ? "bg-white text-[#176B52] shadow-sm ring-1 ring-stone-900/5"
                      : "text-stone-600 hover:text-stone-900"
                  }`}
                  data-testid="mode-tab-manual"
                >
                  <SlidersHorizontal className="w-4 h-4 text-stone-500" />
                  <span>Plan Manually</span>
                </button>
              </div>
            </div>

            <div className="p-5 sm:p-6">
              {planningMode === "ai" ? (
                <AITripPlanner
                  onPlanTrip={handleAIPlanTrip}
                  isPlanningTrip={isLoading}
                  aiProviderInfo={aiStatus}
                />
              ) : (
                <div className="space-y-5">
                  {/* Row 1: Origin / Destination / Date */}
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <div>
                  <label className="block text-xs font-bold text-stone-600 uppercase tracking-wider mb-1 flex items-center gap-1">
                    <MapPin className="w-3.5 h-3.5 text-emerald-600" />
                    From
                  </label>
                  <select
                    value={originKey}
                    onChange={(e) => setOriginKey(e.target.value)}
                    className="w-full bg-stone-50 border border-stone-300 rounded-xl p-2.5 text-stone-800 text-sm font-semibold focus:ring-2 focus:ring-[#176B52] focus:border-[#176B52] outline-none"
                  >
                    {ORIGIN_OPTIONS.map((k) => (
                      <option key={k} value={k}>
                        {POPULAR_HUBS[k].name}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-bold text-stone-600 uppercase tracking-wider mb-1 flex items-center gap-1">
                    <MapPin className="w-3.5 h-3.5 text-red-600" />
                    To
                  </label>
                  <select
                    value={destKey}
                    onChange={(e) => setDestKey(e.target.value)}
                    className="w-full bg-stone-50 border border-stone-300 rounded-xl p-2.5 text-stone-800 text-sm font-semibold focus:ring-2 focus:ring-[#176B52] focus:border-[#176B52] outline-none"
                  >
                    {DEST_OPTIONS.map((k) => (
                      <option key={k} value={k}>
                        {POPULAR_HUBS[k].name}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-bold text-stone-600 uppercase tracking-wider mb-1 flex items-center gap-1">
                    <Calendar className="w-3.5 h-3.5 text-[#176B52]" />
                    Departure
                  </label>
                  <input
                    type="date"
                    value={startDate}
                    min={minDateStr}
                    onChange={(e) => setStartDate(e.target.value)}
                    className="w-full bg-stone-50 border border-stone-300 rounded-xl p-2.5 text-stone-800 text-sm font-semibold focus:ring-2 focus:ring-[#176B52] focus:border-[#176B52] outline-none"
                  />
                </div>
              </div>

              {/* Row 2: Travelers / Budget */}
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-bold text-stone-600 uppercase tracking-wider mb-1 flex items-center gap-1">
                    <Users className="w-3.5 h-3.5 text-stone-500" />
                    Travelers
                  </label>
                  <select
                    value={travelers}
                    onChange={(e) => setTravelers(parseInt(e.target.value) || 1)}
                    className="w-full bg-stone-50 border border-stone-300 rounded-xl p-2.5 text-stone-800 text-sm font-semibold focus:ring-2 focus:ring-[#176B52] focus:border-[#176B52] outline-none"
                  >
                    <option value={1}>1 Solo Rider (1 Room)</option>
                    <option value={2}>2 Travelers (1 Room)</option>
                    <option value={3}>3 Travelers (2 Rooms)</option>
                    <option value={4}>4 Travelers (2 Rooms)</option>
                    <option value={5}>5 Travelers (3 Rooms)</option>
                    <option value={6}>6 Travelers (3 Rooms)</option>
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-bold text-stone-600 uppercase tracking-wider mb-1 flex items-center gap-1">
                    <BedDouble className="w-3.5 h-3.5 text-stone-500" />
                    Max Room Budget
                  </label>
                  <select
                    value={hotelBudget}
                    onChange={(e) => setHotelBudget(parseFloat(e.target.value) || 3500)}
                    className="w-full bg-stone-50 border border-stone-300 rounded-xl p-2.5 text-stone-800 text-sm font-semibold focus:ring-2 focus:ring-[#176B52] focus:border-[#176B52] outline-none"
                  >
                    <option value={1800}>₹1,800 (Budget Transit)</option>
                    <option value={3500}>₹3,500 (Midscale Inn)</option>
                    <option value={5500}>₹5,500 (Premium Resort)</option>
                    <option value={8000}>₹8,000+ (Luxury Gateway)</option>
                  </select>
                </div>
              </div>

              {/* Vehicle Selector */}
              <div className="border-t border-stone-100 pt-4">
                <VehicleSelector value={vehicle} onChange={setVehicle} />
              </div>

              {/* Advanced Options Accordion */}
              <div className="border border-stone-200 rounded-2xl overflow-hidden">
                <button
                  type="button"
                  onClick={() => setAdvancedOpen((v) => !v)}
                  className="w-full flex items-center justify-between px-4 py-3 text-sm font-bold text-stone-700 bg-stone-50 hover:bg-stone-100 transition-colors"
                >
                  <span className="flex items-center gap-2">
                    <SlidersHorizontal className="w-4 h-4 text-[#176B52]" />
                    Driving Preferences &amp; Pace
                  </span>
                  {advancedOpen ? (
                    <ChevronUp className="w-4 h-4 text-stone-500" />
                  ) : (
                    <ChevronDown className="w-4 h-4 text-stone-500" />
                  )}
                </button>

                {advancedOpen && (
                  <div className="px-4 pb-4 pt-3 space-y-4 bg-white">
                    <PaceSelector value={pace} category={vehicle.category} onChange={setPace} />

                    <div className="space-y-3">
                      <div className="space-y-1">
                        <div className="flex justify-between text-xs text-stone-600">
                          <span className="font-semibold">Target Daily Distance</span>
                          <span className="font-bold text-stone-900">{preferredDailyDistance} km</span>
                        </div>
                        <input
                          type="range"
                          min="150"
                          max="650"
                          step="25"
                          value={preferredDailyDistance}
                          onChange={(e) => setPreferredDailyDistance(parseInt(e.target.value) || 280)}
                          className="w-full accent-[#176B52] cursor-pointer"
                        />
                        <div className="flex justify-between text-[10px] text-stone-400">
                          <span>150 km</span>
                          <span>650 km</span>
                        </div>
                      </div>

                      <div className="space-y-1">
                        <div className="flex justify-between text-xs text-stone-600">
                          <span className="font-semibold">Max Daily Driving Time</span>
                          <span className="font-bold text-stone-900">{maxDrivingDuration} hrs</span>
                        </div>
                        <input
                          type="range"
                          min="4"
                          max="12"
                          step="0.5"
                          value={maxDrivingDuration}
                          onChange={(e) => setMaxDrivingDuration(parseFloat(e.target.value) || 7.0)}
                          className="w-full accent-[#176B52] cursor-pointer"
                        />
                        <div className="flex justify-between text-[10px] text-stone-400">
                          <span>4 hrs</span>
                          <span>12 hrs</span>
                        </div>
                      </div>

                      <div className="flex items-center gap-6 pt-1 text-xs">
                        <label className="flex items-center gap-2 cursor-pointer select-none text-stone-700">
                          <input
                            type="checkbox"
                            checked={avoidTolls}
                            onChange={(e) => setAvoidTolls(e.target.checked)}
                            className="rounded text-[#176B52] focus:ring-[#176B52] accent-[#176B52]"
                          />
                          <span>Avoid FASTag Tolls</span>
                        </label>
                        <label className="flex items-center gap-2 cursor-pointer select-none text-stone-700">
                          <input
                            type="checkbox"
                            checked={preferScenic}
                            onChange={(e) => setPreferScenic(e.target.checked)}
                            className="rounded text-[#176B52] focus:ring-[#176B52] accent-[#176B52]"
                          />
                          <span>Prefer Scenic Roads</span>
                        </label>
                      </div>
                    </div>
                  </div>
                )}
              </div>

              {/* Error */}
              {errorMsg && (
                <div className="p-3 bg-red-50 border border-red-200 rounded-xl flex items-start gap-2 text-sm text-red-800">
                  <AlertTriangle className="w-4 h-4 text-red-600 shrink-0 mt-0.5" />
                  <span>{errorMsg}</span>
                </div>
              )}

              {/* CTA */}
              <button
                type="button"
                disabled={isLoading}
                onClick={() => handlePlanTrip()}
                className="w-full py-4 rounded-2xl bg-[#176B52] hover:bg-[#104B3F] active:scale-[.99] text-white font-extrabold text-base flex items-center justify-center gap-2 shadow-lg shadow-[#176B52]/25 transition-all disabled:opacity-60 cursor-pointer"
              >
                {isLoading ? (
                  <>
                    <RotateCcw className="w-5 h-5 animate-spin" />
                    <span>Analyzing Highway Corridors...</span>
                  </>
                ) : (
                  <>
                    <Sparkles className="w-5 h-5" />
                    <span>Let&apos;s Go</span>
                    <ArrowRight className="w-5 h-5" />
                  </>
                )}
              </button>
                </div>
              )}
            </div>
          </div>

          {/* Quick-pick corridor pills */}
          <div className="w-full">
            <p className="text-white/60 text-xs font-semibold uppercase tracking-wider mb-2 text-left">
              Popular Corridors — Instant Load:
            </p>
            <div className="flex flex-wrap gap-2">
              {FEATURED_CORRIDORS.map(({ orig, dest, cat, label, sub }) => (
                <button
                  key={`${orig}-${dest}`}
                  type="button"
                  onClick={() => handleSelectPreset(orig, dest, cat)}
                  disabled={isLoading}
                  className="px-3 py-2 rounded-xl text-xs font-bold bg-white/10 hover:bg-white/20 border border-white/25 text-white transition-colors disabled:opacity-50 flex flex-col items-start leading-tight"
                >
                  <span>{label}</span>
                  <span className="text-white/60 font-normal">{sub}</span>
                </button>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* ── Why Wayven Section ───────────────────────────────────────── */}
      <section className="bg-white py-16 border-t border-[#DCE5DC]">
        <div className="container mx-auto px-4 max-w-5xl">
          <div className="text-center mb-10">
            <h2 className="text-2xl font-black text-[#202923]">
              Built for{" "}
              <span className="text-transparent bg-clip-text bg-gradient-to-r from-[#176B52] to-[#124E4A]">
                Indian Roads
              </span>
            </h2>
            <p className="text-[#66736A] text-sm mt-1 max-w-lg mx-auto">
              Generic route engines miss India-specific realities. Wayven handles them natively.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {WHY_WAYVEN.map(({ icon: Icon, color, bg, title, body }) => (
              <div
                key={title}
                className="bg-white rounded-2xl p-6 border border-stone-200 shadow-sm space-y-3"
              >
                <div className={`w-10 h-10 rounded-xl ${bg} flex items-center justify-center`}>
                  <Icon className={`w-5 h-5 ${color}`} />
                </div>
                <h3 className="font-bold text-stone-900">{title}</h3>
                <p className="text-stone-500 text-sm leading-relaxed">{body}</p>
              </div>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
}
