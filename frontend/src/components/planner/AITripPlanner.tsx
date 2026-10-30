"use client";

import React, { useState, useEffect } from "react";
import {
  Sparkles,
  RotateCcw,
  AlertTriangle,
  HelpCircle,
  Info,
  Calendar,
  MapPin,
  Users,
  BedDouble,
  ArrowRight,
  Edit3,
  Bot,
  CheckCircle,
  SlidersHorizontal,
  ChevronDown,
  ChevronUp,
} from "lucide-react";
import { VehicleSelector } from "./VehicleSelector";
import { PaceSelector } from "./PaceSelector";
import { parseTripWithAI, clarifyTripWithAI } from "@/lib/api";
import {
  TripPlanRequest,
  TripParseResponse,
  ExtractedTripPreferences,
  VehicleProfile,
  TravelPace,
  GeoPoint,
  VehicleCategory,
  VehicleSubtype,
  FuelType,
} from "@/lib/types";
import { POPULAR_HUBS } from "@/lib/hubs";

const EXAMPLE_PROMPTS = [
  "Plan a 5-day motorcycle trip from Bangalore to Goa.",
  "Two travellers, scenic roads, avoid tolls, affordable hotels.",
  "Delhi to Manali in an SUV with 3 friends, chill pace.",
  "Mumbai to Goa adventure motorcycle with a 20-litre fuel tank.",
];

interface AITripPlannerProps {
  onPlanTrip: (request: TripPlanRequest) => Promise<void>;
  isPlanningTrip: boolean;
  aiProviderInfo?: {
    provider: string;
    simulated: boolean;
    model?: string;
  } | null;
}

export const AITripPlanner: React.FC<AITripPlannerProps> = ({
  onPlanTrip,
  isPlanningTrip,
  aiProviderInfo,
}) => {
  // ── Natural Language Prompt State ─────────────────────────────────────────
  const [prompt, setPrompt] = useState<string>("");
  const [clarifyInput, setClarifyInput] = useState<string>("");
  const [isParsing, setIsParsing] = useState<boolean>(false);
  const [parseError, setParseError] = useState<string | null>(null);

  // ── AI Parse Result & Extracted State ─────────────────────────────────────
  const [parseResponse, setParseResponse] = useState<TripParseResponse | null>(null);

  // ── Editable Fields (Synchronized with AI extraction) ─────────────────────
  const [originCity, setOriginCity] = useState<string>("mumbai");
  const [destCity, setDestCity] = useState<string>("goa");
  const [customOriginName, setCustomOriginName] = useState<string>("");
  const [customDestName, setCustomDestName] = useState<string>("");
  const [startDate, setStartDate] = useState<string>(() => {
    const d = new Date();
    d.setDate(d.getDate() + 7);
    return d.toISOString().slice(0, 10);
  });
  const [travelers, setTravelers] = useState<number>(2);
  const [hotelBudget, setHotelBudget] = useState<number>(3500);
  const [pace, setPace] = useState<TravelPace>("balanced");
  const [avoidTolls, setAvoidTolls] = useState<boolean>(false);
  const [preferScenic, setPreferScenic] = useState<boolean>(true);
  const [preferredDailyDistance, setPreferredDailyDistance] = useState<number>(300);
  const [maxDrivingDuration, setMaxDrivingDuration] = useState<number>(7.0);
  const [vehicle, setVehicle] = useState<VehicleProfile>({
    category: "motorcycle",
    subtype: "adventure",
    fuel_type: "petrol",
    mileage_kmpl: 32.0,
    tank_range_km: 340.0,
    ground_clearance_mm: 210,
  });

  const [advancedOpen, setAdvancedOpen] = useState<boolean>(false);

  // Helper to map extracted preferences to local editable form state
  const syncFormFromExtracted = (extracted: ExtractedTripPreferences) => {
    // 1. Origin
    if (extracted.origin?.name) {
      const match = Object.entries(POPULAR_HUBS).find(
        ([_, hub]) => hub.name.toLowerCase().includes(extracted.origin!.name!.toLowerCase()) ||
          extracted.origin!.name!.toLowerCase().includes(hub.name.toLowerCase())
      );
      if (match) {
        setOriginCity(match[0]);
      } else {
        setCustomOriginName(extracted.origin.name);
      }
    }

    // 2. Destination
    if (extracted.destination?.name) {
      const match = Object.entries(POPULAR_HUBS).find(
        ([_, hub]) => hub.name.toLowerCase().includes(extracted.destination!.name!.toLowerCase()) ||
          extracted.destination!.name!.toLowerCase().includes(hub.name.toLowerCase())
      );
      if (match) {
        setDestCity(match[0]);
      } else {
        setCustomDestName(extracted.destination.name);
      }
    }

    // 3. Start Date
    if (extracted.start_date) {
      setStartDate(extracted.start_date);
    }

    // 4. Vehicle
    const cat = extracted.vehicle_category || "motorcycle";
    const sub = extracted.vehicle_subtype || (cat === "motorcycle" ? "adventure" : "suv");
    const fuel = extracted.fuel_type || (cat === "motorcycle" ? "petrol" : "diesel");
    const mileage = extracted.mileage_kmpl || (cat === "motorcycle" ? 32.0 : 16.0);
    const range = extracted.tank_range_km || (cat === "motorcycle" ? 340.0 : 550.0);

    setVehicle({
      category: cat,
      subtype: sub,
      fuel_type: fuel,
      mileage_kmpl: mileage,
      tank_range_km: range,
      ground_clearance_mm: cat === "motorcycle" ? 210 : 200,
    });

    // 5. Travelers & Hotel
    if (extracted.travelers) setTravelers(extracted.travelers);
    if (extracted.hotel_budget) setHotelBudget(extracted.hotel_budget);
    if (extracted.pace) setPace(extracted.pace);
    if (typeof extracted.avoid_tolls === "boolean") setAvoidTolls(extracted.avoid_tolls);
    if (typeof extracted.prefer_scenic === "boolean") setPreferScenic(extracted.prefer_scenic);
    if (extracted.preferred_daily_distance) setPreferredDailyDistance(extracted.preferred_daily_distance);
    if (extracted.max_driving_duration) setMaxDrivingDuration(extracted.max_driving_duration);
  };

  // ── Handler: Parse Natural Language Prompt ────────────────────────────────
  const handleParsePrompt = async (textToParse?: string) => {
    const text = (textToParse ?? prompt).trim();
    if (!text) {
      setParseError("Please describe your road trip before analyzing.");
      return;
    }

    setIsParsing(true);
    setParseError(null);

    try {
      const res = await parseTripWithAI(text);
      setParseResponse(res);
      syncFormFromExtracted(res.extracted_preferences);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to analyze road trip with AI.";
      setParseError(msg);
    } finally {
      setIsParsing(false);
    }
  };

  // ── Handler: Submit Clarification Answer ──────────────────────────────────
  const handleClarifyAnswer = async (answerText: string) => {
    if (!answerText.trim() || !parseResponse) return;

    setIsParsing(true);
    setParseError(null);

    try {
      const res = await clarifyTripWithAI(answerText.trim(), parseResponse.extracted_preferences);
      setParseResponse(res);
      syncFormFromExtracted(res.extracted_preferences);
      setClarifyInput("");
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to process clarification.";
      setParseError(msg);
    } finally {
      setIsParsing(false);
    }
  };

  // ── Helper: Resolve Origin and Destination GeoPoints ──────────────────────
  const resolveGeoPoint = (key: string, customName: string): GeoPoint => {
    if (POPULAR_HUBS[key]) {
      return POPULAR_HUBS[key];
    }
    // Fallback to Bangalore or Mumbai with custom name
    return {
      lat: 12.9716,
      lng: 77.5946,
      name: customName || key,
    };
  };

  // ── Handler: Final Confirmation & Submit to Deterministic Engine ──────────
  const handleConfirmAndPlan = async () => {
    setParseError(null);

    // Validate origin != destination
    if (originCity === destCity && !customOriginName && !customDestName) {
      setParseError("Origin and destination must be different cities.");
      return;
    }

    // Validate date
    const today = new Date();
    today.setHours(0, 0, 0, 0);
    if (new Date(startDate) < today) {
      setParseError("Departure date cannot be in the past.");
      return;
    }

    const origPt = resolveGeoPoint(originCity, customOriginName);
    const destPt = resolveGeoPoint(destCity, customDestName);

    // Construct standard deterministic TripPlanRequest
    const finalRequest: TripPlanRequest = {
      origin: origPt,
      destination: destPt,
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

    await onPlanTrip(finalRequest);
  };

  const isMockActive = aiProviderInfo?.simulated ?? true;
  const minDateStr = new Date(Date.now() + 86400000).toISOString().slice(0, 10);

  return (
    <div className="space-y-5" data-testid="ai-trip-planner">
      {/* ── Mock AI Mode Banner ────────────────────────────────────────── */}
      <div className="flex items-center justify-between p-3 bg-emerald-50/90 border border-emerald-200/80 rounded-2xl text-xs text-emerald-950">
        <div className="flex items-center gap-2">
          <span className="flex h-2 w-2 rounded-full bg-emerald-500 animate-pulse" />
          <Bot className="w-4 h-4 text-[#176B52]" />
          <span className="font-bold text-[#176B52]">
            {isMockActive ? "Mock AI Mode Active" : "Wayven AI Engine Active"}
          </span>
          <span className="text-[#66736A] hidden sm:inline">
            • 100% Zero-Spend, runs deterministic natural-language extraction
          </span>
        </div>
        <span className="px-2 py-0.5 rounded-full bg-emerald-100/80 text-[10px] font-bold text-emerald-800 border border-emerald-300">
          ₹0.00 Cost
        </span>
      </div>

      {/* ── Natural Language Input Box ─────────────────────────────────── */}
      <div className="space-y-3">
        <div className="relative">
          <textarea
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            disabled={isParsing || isPlanningTrip}
            rows={3}
            placeholder="Describe your road trip in ordinary words... (e.g., 'Plan a 5-day motorcycle trip from Bangalore to Goa with scenic roads, avoid tolls, budget hotels under 2500')"
            className="w-full bg-stone-50 border border-stone-300 rounded-2xl p-3.5 text-stone-800 text-sm font-medium placeholder:text-stone-400 focus:ring-2 focus:ring-[#176B52] focus:border-[#176B52] outline-none transition-all resize-none"
          />
          {prompt.length > 0 && !isParsing && (
            <button
              type="button"
              onClick={() => setPrompt("")}
              className="absolute top-3 right-3 text-stone-400 hover:text-stone-600 text-xs font-semibold px-2 py-1 rounded-lg bg-stone-200/70"
            >
              Clear
            </button>
          )}
        </div>

        {/* Quick Example Prompt Chips */}
        <div className="space-y-1.5">
          <p className="text-[11px] font-bold uppercase tracking-wider text-stone-500 flex items-center gap-1">
            <Sparkles className="w-3 h-3 text-[#176B52]" />
            Try an example prompt:
          </p>
          <div className="flex flex-wrap gap-1.5">
            {EXAMPLE_PROMPTS.map((ex, idx) => (
              <button
                key={idx}
                type="button"
                disabled={isParsing || isPlanningTrip}
                onClick={() => {
                  setPrompt(ex);
                  handleParsePrompt(ex);
                }}
                className="text-left text-xs bg-stone-100 hover:bg-[#E7F0E8] hover:text-[#176B52] hover:border-emerald-300 border border-stone-200 px-3 py-1.5 rounded-xl text-stone-700 transition-colors disabled:opacity-50"
              >
                &ldquo;{ex}&rdquo;
              </button>
            ))}
          </div>
        </div>

        {/* Action Button: Analyze Trip */}
        <button
          type="button"
          disabled={isParsing || isPlanningTrip || !prompt.trim()}
          onClick={() => handleParsePrompt()}
          className="w-full py-3 rounded-xl bg-[#176B52] hover:bg-[#104B3F] text-white font-bold text-sm flex items-center justify-center gap-2 shadow-md shadow-[#176B52]/20 transition-all disabled:opacity-50 cursor-pointer"
        >
          {isParsing ? (
            <>
              <RotateCcw className="w-4 h-4 animate-spin" />
              <span>Analyzing with Wayven AI...</span>
            </>
          ) : (
            <>
              <Sparkles className="w-4 h-4" />
              <span>Analyze Road Trip</span>
              <ArrowRight className="w-4 h-4" />
            </>
          )}
        </button>
      </div>

      {/* ── Error & Retry Banner ────────────────────────────────────────── */}
      {parseError && (
        <div className="p-3 bg-red-50 border border-red-200 rounded-xl flex items-start justify-between gap-2 text-sm text-red-800">
          <div className="flex items-start gap-2">
            <AlertTriangle className="w-4 h-4 text-red-600 shrink-0 mt-0.5" />
            <span>{parseError}</span>
          </div>
          <button
            type="button"
            onClick={() => handleParsePrompt()}
            className="text-xs font-bold text-red-700 underline hover:text-red-900 shrink-0 ml-2"
          >
            Retry
          </button>
        </div>
      )}

      {/* ── Clarification Questions & Missing Info ──────────────────────── */}
      {parseResponse && parseResponse.clarification_questions.length > 0 && (
        <div className="p-4 bg-amber-50/90 border border-amber-200 rounded-2xl space-y-3">
          <div className="flex items-center gap-2 text-amber-900 font-bold text-sm">
            <HelpCircle className="w-4 h-4 text-amber-600" />
            <span>Wayven AI needs a quick clarification:</span>
          </div>

          <div className="space-y-3">
            {parseResponse.clarification_questions.map((cq, idx) => (
              <div key={idx} className="bg-white/80 p-3 rounded-xl border border-amber-200/60 space-y-2">
                <p className="text-xs font-semibold text-amber-950">{cq.question}</p>
                {cq.options && cq.options.length > 0 && (
                  <div className="flex flex-wrap gap-1.5 pt-1">
                    {cq.options.map((opt, oIdx) => (
                      <button
                        key={oIdx}
                        type="button"
                        disabled={isParsing}
                        onClick={() => handleClarifyAnswer(opt)}
                        className="text-xs font-semibold bg-amber-100/80 hover:bg-amber-200 text-amber-900 px-2.5 py-1 rounded-lg border border-amber-300 transition-colors"
                      >
                        + {opt}
                      </button>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>

          {/* Quick Follow-up Input */}
          <div className="flex gap-2 pt-1">
            <input
              type="text"
              value={clarifyInput}
              onChange={(e) => setClarifyInput(e.target.value)}
              placeholder="Or type your clarification here..."
              disabled={isParsing}
              onKeyDown={(e) => {
                if (e.key === "Enter") {
                  e.preventDefault();
                  handleClarifyAnswer(clarifyInput);
                }
              }}
              className="flex-1 bg-white border border-amber-300 rounded-xl px-3 py-2 text-xs text-amber-950 outline-none focus:ring-2 focus:ring-amber-500"
            />
            <button
              type="button"
              disabled={isParsing || !clarifyInput.trim()}
              onClick={() => handleClarifyAnswer(clarifyInput)}
              className="px-4 py-2 bg-amber-700 hover:bg-amber-800 text-white font-bold text-xs rounded-xl transition-all disabled:opacity-50"
            >
              Update
            </button>
          </div>
        </div>
      )}

      {/* ── AI Inferred Assumptions Banner ──────────────────────────────── */}
      {parseResponse && parseResponse.assumptions.length > 0 && (
        <div className="p-3 bg-[#E7F0E8]/70 border border-emerald-200 rounded-xl space-y-1.5 text-xs text-[#202923]">
          <div className="flex items-center gap-1.5 font-bold text-[#176B52]">
            <Info className="w-3.5 h-3.5 text-[#176B52]" />
            <span>AI Inferred Defaults (You can modify any of these below):</span>
          </div>
          <ul className="list-disc list-inside space-y-0.5 text-stone-600 pl-1 text-[11px]">
            {parseResponse.assumptions.map((assump, idx) => (
              <li key={idx}>{assump}</li>
            ))}
          </ul>
        </div>
      )}

      {/* ── Extracted Trip Preferences (Editable Form) ───────────────────── */}
      {parseResponse && (
        <div className="border border-stone-200 rounded-2xl p-4 bg-stone-50/50 space-y-4">
          <div className="flex items-center justify-between border-b border-stone-200 pb-2.5">
            <h3 className="font-extrabold text-xs text-stone-900 uppercase tracking-wider flex items-center gap-1.5">
              <Edit3 className="w-3.5 h-3.5 text-[#176B52]" />
              Extracted Trip Preferences (Editable)
            </h3>
            <span className="text-[11px] font-semibold text-emerald-700 bg-emerald-100/70 px-2 py-0.5 rounded-full">
              Review &amp; Refine
            </span>
          </div>

          {/* Row 1: Origin, Destination, Departure Date */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div>
              <label className="block text-xs font-bold text-stone-600 uppercase tracking-wider mb-1 flex items-center gap-1">
                <MapPin className="w-3.5 h-3.5 text-emerald-600" />
                From
              </label>
              <select
                value={originCity}
                onChange={(e) => {
                  setOriginCity(e.target.value);
                  setCustomOriginName("");
                }}
                className="w-full bg-white border border-stone-300 rounded-xl p-2.5 text-stone-800 text-sm font-semibold focus:ring-2 focus:ring-[#176B52] outline-none"
              >
                {Object.entries(POPULAR_HUBS).map(([k, hub]) => (
                  <option key={k} value={k}>
                    {hub.name}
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
                value={destCity}
                onChange={(e) => {
                  setDestCity(e.target.value);
                  setCustomDestName("");
                }}
                className="w-full bg-white border border-stone-300 rounded-xl p-2.5 text-stone-800 text-sm font-semibold focus:ring-2 focus:ring-[#176B52] outline-none"
              >
                {Object.entries(POPULAR_HUBS).map(([k, hub]) => (
                  <option key={k} value={k}>
                    {hub.name}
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
                className="w-full bg-white border border-stone-300 rounded-xl p-2.5 text-stone-800 text-sm font-semibold focus:ring-2 focus:ring-[#176B52] outline-none"
              />
            </div>
          </div>

          {/* Row 2: Travelers & Budget */}
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-bold text-stone-600 uppercase tracking-wider mb-1 flex items-center gap-1">
                <Users className="w-3.5 h-3.5 text-stone-500" />
                Travelers
              </label>
              <select
                value={travelers}
                onChange={(e) => setTravelers(parseInt(e.target.value) || 1)}
                className="w-full bg-white border border-stone-300 rounded-xl p-2.5 text-stone-800 text-sm font-semibold focus:ring-2 focus:ring-[#176B52] outline-none"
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
                className="w-full bg-white border border-stone-300 rounded-xl p-2.5 text-stone-800 text-sm font-semibold focus:ring-2 focus:ring-[#176B52] outline-none"
              >
                <option value={1800}>₹1,800 (Budget Transit)</option>
                <option value={2500}>₹2,500 (Affordable Highway Stay)</option>
                <option value={3500}>₹3,500 (Midscale Inn)</option>
                <option value={5500}>₹5,500 (Premium Resort)</option>
                <option value={8000}>₹8,000+ (Luxury Gateway)</option>
              </select>
            </div>
          </div>

          {/* Vehicle Selector */}
          <div className="border-t border-stone-200 pt-3">
            <VehicleSelector value={vehicle} onChange={setVehicle} />
          </div>

          {/* Advanced Driving Constraints */}
          <div className="border border-stone-200 rounded-xl overflow-hidden bg-white">
            <button
              type="button"
              onClick={() => setAdvancedOpen((v) => !v)}
              className="w-full flex items-center justify-between px-3.5 py-2.5 text-xs font-bold text-stone-700 bg-stone-50 hover:bg-stone-100 transition-colors"
            >
              <span className="flex items-center gap-1.5">
                <SlidersHorizontal className="w-3.5 h-3.5 text-[#176B52]" />
                Driving Pace &amp; Route Preferences
              </span>
              {advancedOpen ? (
                <ChevronUp className="w-3.5 h-3.5 text-stone-500" />
              ) : (
                <ChevronDown className="w-3.5 h-3.5 text-stone-500" />
              )}
            </button>

            {advancedOpen && (
              <div className="p-3.5 space-y-3.5 bg-white">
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
                      onChange={(e) => setPreferredDailyDistance(parseInt(e.target.value) || 300)}
                      className="w-full accent-[#176B52] cursor-pointer"
                    />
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

          {/* ── Confirmation Summary & Primary CTA ───────────────────────── */}
          <div className="p-4 bg-emerald-50/80 border border-emerald-200 rounded-2xl space-y-3">
            <div className="flex items-center gap-2 text-xs font-bold text-[#176B52]">
              <CheckCircle className="w-4 h-4 text-[#176B52]" />
              <span>Trip Ready for Generation</span>
            </div>

            <div className="text-xs text-stone-700 grid grid-cols-2 gap-2 bg-white/70 p-2.5 rounded-xl border border-emerald-100">
              <div>
                <span className="text-stone-400 block text-[10px] font-semibold">ROUTE</span>
                <span className="font-bold text-stone-800">
                  {POPULAR_HUBS[originCity]?.name?.split(",")[0] || originCity} → {POPULAR_HUBS[destCity]?.name?.split(",")[0] || destCity}
                </span>
              </div>
              <div>
                <span className="text-stone-400 block text-[10px] font-semibold">VEHICLE</span>
                <span className="font-bold text-stone-800 capitalize">
                  {vehicle.subtype} {vehicle.category}
                </span>
              </div>
              <div>
                <span className="text-stone-400 block text-[10px] font-semibold">PARTY &amp; BUDGET</span>
                <span className="font-bold text-stone-800">
                  {travelers} traveler{travelers > 1 ? "s" : ""} • ₹{hotelBudget}/night
                </span>
              </div>
              <div>
                <span className="text-stone-400 block text-[10px] font-semibold">DEPARTURE</span>
                <span className="font-bold text-stone-800">{startDate}</span>
              </div>
            </div>

            <button
              type="button"
              disabled={isPlanningTrip}
              onClick={handleConfirmAndPlan}
              className="w-full py-3.5 rounded-xl bg-[#176B52] hover:bg-[#104B3F] text-white font-extrabold text-sm flex items-center justify-center gap-2 shadow-lg shadow-[#176B52]/25 transition-all disabled:opacity-60 cursor-pointer"
            >
              {isPlanningTrip ? (
                <>
                  <RotateCcw className="w-4 h-4 animate-spin" />
                  <span>Calculating Highway Corridors &amp; Stops...</span>
                </>
              ) : (
                <>
                  <Sparkles className="w-4 h-4" />
                  <span>Confirm &amp; Plan Road Trip</span>
                  <ArrowRight className="w-4 h-4" />
                </>
              )}
            </button>
          </div>
        </div>
      )}
    </div>
  );
};

