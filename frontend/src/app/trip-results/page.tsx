"use client";

import React, { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import {
  Compass,
  Map as MapIcon,
  Mountain,
  ArrowLeft,
  RotateCcw,
  AlertTriangle,
  ChevronLeft,
  IndianRupee,
  Clock,
  Route,
  Users,
  Sparkles,
  Layers,
  SlidersHorizontal,
  CheckCircle2,
  FileCheck2,
} from "lucide-react";
import { AdvisoryBanner } from "@/components/planner/AdvisoryBanner";
import { DaySplitTimeline } from "@/components/planner/DaySplitTimeline";
import { CostSummaryCard } from "@/components/planner/CostSummaryCard";
import { ChecklistDrawer } from "@/components/planner/ChecklistDrawer";
import { SchematicRouteVisualizer } from "@/components/planner/SchematicRouteVisualizer";
import { PackageCard } from "@/components/planner/PackageCard";
import { HotelCustomizerModal } from "@/components/planner/HotelCustomizerModal";
import { BookingReviewSummary } from "@/components/planner/BookingReviewSummary";
import { TripMap } from "@/components/map/TripMap";
import { DemoBadge } from "@/components/shared/DemoBadge";
import { Button } from "@/components/ui/button";
import { recalculateTripCost } from "@/lib/api";
import {
  TripPlanResponse,
  TripPackagesResponse,
  TripPackage,
  HotelStay,
} from "@/lib/types";
import { formatKm, formatDuration, formatCurrencyINR } from "@/lib/utils";

export default function TripResultsPage() {
  const router = useRouter();

  // Navigation steps within results: "packages" | "itinerary" | "review"
  const [activeStep, setActiveStep] = useState<"packages" | "itinerary" | "review">("packages");

  const [packagesData, setPackagesData] = useState<TripPackagesResponse | null>(null);
  const [selectedPackageId, setSelectedPackageId] = useState<string | null>(null);
  const [planResult, setPlanResult] = useState<TripPlanResponse | null>(null);

  const [travelers, setTravelers] = useState<number>(2);
  const [roomsCount, setRoomsCount] = useState<number>(1);
  const [avoidTolls, setAvoidTolls] = useState<boolean>(false);
  const [viewMode, setViewMode] = useState<"map" | "schematic">("map");
  const [notFound, setNotFound] = useState<boolean>(false);

  // Hotel Customizer Modal State
  const [customizerModal, setCustomizerModal] = useState<{
    isOpen: boolean;
    dayNumber: number;
    stopCity: string;
    travelDate?: string;
    currentHotel: HotelStay | null;
    hotelOptions: HotelStay[];
  }>({
    isOpen: false,
    dayNumber: 1,
    stopCity: "",
    currentHotel: null,
    hotelOptions: [],
  });

  // Load state from sessionStorage on mount
  useEffect(() => {
    try {
      const packagesRaw = sessionStorage.getItem("wayven_packages_result");
      const resultRaw = sessionStorage.getItem("wayven_trip_result");
      const configRaw = sessionStorage.getItem("wayven_form_config");
      const savedPkgId = sessionStorage.getItem("wayven_selected_package_id");

      if (!resultRaw && !packagesRaw) {
        setNotFound(true);
        return;
      }

      if (configRaw) {
        const cfg = JSON.parse(configRaw);
        if (cfg.travelers) {
          setTravelers(cfg.travelers);
          setRoomsCount(Math.max(1, Math.ceil(cfg.travelers / 2)));
        }
        if (typeof cfg.avoidTolls === "boolean") setAvoidTolls(cfg.avoidTolls);
      }

      if (packagesRaw) {
        const pkgs: TripPackagesResponse = JSON.parse(packagesRaw);
        setPackagesData(pkgs);

        // Find active package
        const targetId = savedPkgId || pkgs.packages[0]?.package_id;
        const matched = pkgs.packages.find((p) => p.package_id === targetId) || pkgs.packages[0];

        if (matched) {
          setSelectedPackageId(matched.package_id);
          setPlanResult(matched.plan);
        } else if (resultRaw) {
          setPlanResult(JSON.parse(resultRaw));
        }
      } else if (resultRaw) {
        setPlanResult(JSON.parse(resultRaw));
        setActiveStep("itinerary");
      }
    } catch {
      setNotFound(true);
    }
  }, []);

  const currentPackage =
    packagesData?.packages.find((p) => p.package_id === selectedPackageId) || null;

  // Handle switching package from PackageCard
  const handleSelectPackage = (pkg: TripPackage) => {
    setSelectedPackageId(pkg.package_id);
    setPlanResult(pkg.plan);
    sessionStorage.setItem("wayven_selected_package_id", pkg.package_id);
    sessionStorage.setItem("wayven_trip_result", JSON.stringify(pkg.plan));
  };

  const handleViewPackageDetails = (pkg: TripPackage) => {
    handleSelectPackage(pkg);
    setActiveStep("itinerary");
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  // Dedicated isolated hotel change handler
  const handleSelectHotel = async (dayNumber: number, hotel: HotelStay) => {
    if (!planResult) return;

    // Update only the targeted day's overnight stay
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
        travelers,
        selected_hotel_ids: selectedHotelIds,
        include_tolls: !avoidTolls,
      });

      const newResult: TripPlanResponse = {
        ...planResult,
        days: updatedDays,
        cost_breakdown: updatedCost,
      };

      setPlanResult(newResult);
      sessionStorage.setItem("wayven_trip_result", JSON.stringify(newResult));

      // Also update packages list in memory if package selected
      if (packagesData && selectedPackageId) {
        const updatedPackages = packagesData.packages.map((pkg) => {
          if (pkg.package_id === selectedPackageId) {
            return {
              ...pkg,
              plan: newResult,
              cost_breakdown: updatedCost,
            };
          }
          return pkg;
        });
        const updatedPackagesRes = { ...packagesData, packages: updatedPackages };
        setPackagesData(updatedPackagesRes);
        sessionStorage.setItem("wayven_packages_result", JSON.stringify(updatedPackagesRes));
      }
    } catch (err) {
      console.error("Failed to recalculate cost:", err);
    }
  };

  const openHotelCustomizer = (dayNumber: number) => {
    if (!planResult) return;
    const targetDay = planResult.days.find((d) => d.day_number === dayNumber);
    if (!targetDay) return;

    setCustomizerModal({
      isOpen: true,
      dayNumber,
      stopCity: targetDay.end_city,
      travelDate: targetDay.date,
      currentHotel: targetDay.overnight_stay || null,
      hotelOptions: targetDay.available_hotel_options || [],
    });
  };

  // ── No result state ───────────────────────────────────────────────────
  if (notFound) {
    return (
      <div className="min-h-[70vh] flex flex-col items-center justify-center text-center px-4 space-y-4">
        <div className="w-14 h-14 rounded-2xl bg-[#E7F0E8] flex items-center justify-center">
          <Compass className="w-7 h-7 text-[#176B52]" />
        </div>
        <h2 className="text-xl font-extrabold text-[#202923]">No Trip Plan Found</h2>
        <p className="text-[#66736A] text-sm max-w-sm">
          Head back to the planner and configure a road trip to generate personalized highway packages.
        </p>
        <Button
          onClick={() => router.push("/")}
          className="bg-[#176B52] hover:bg-[#104B3F] text-white font-bold rounded-xl px-6 cursor-pointer"
        >
          <ChevronLeft className="w-4 h-4 mr-1" />
          Back to Planner
        </Button>
      </div>
    );
  }

  // ── Loading state ─────────────────────────────────────────────────────
  if (!planResult) {
    return (
      <div className="container mx-auto px-4 max-w-6xl py-10 space-y-6 animate-pulse">
        <div className="h-8 bg-stone-200 rounded-xl w-1/3" />
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {[0, 1, 2].map((i) => (
            <div key={i} className="h-80 bg-stone-100 rounded-3xl" />
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="bg-stone-50 min-h-screen pb-16">
      {/* Top Banner & Stepper Navigation */}
      <div className="bg-slate-950 border-b border-slate-800">
        <div className="container mx-auto px-4 max-w-6xl py-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <DemoBadge
                label="SIMULATION OUTPUT"
                className="bg-white/10 text-white/80 border-white/20"
              />
              <span className="text-xs text-slate-400 font-medium">
                Route Engine: {planResult.route_provider.toUpperCase()}
              </span>
            </div>
            <h1 className="text-lg sm:text-xl font-black text-white">{planResult.title}</h1>
          </div>

          {/* Stepper Tabs */}
          <div className="flex items-center gap-1.5 p-1 bg-slate-900 rounded-xl border border-slate-800 self-start sm:self-auto text-xs font-bold">
            {packagesData && packagesData.packages.length > 1 && (
              <button
                type="button"
                onClick={() => setActiveStep("packages")}
                className={`px-3 py-1.5 rounded-lg transition-all ${
                  activeStep === "packages"
                    ? "bg-[#176B52] text-white shadow-xs"
                    : "text-slate-400 hover:text-white"
                }`}
              >
                1. Packages ({packagesData.packages.length})
              </button>
            )}
            <button
              type="button"
              onClick={() => setActiveStep("itinerary")}
              className={`px-3 py-1.5 rounded-lg transition-all ${
                activeStep === "itinerary"
                  ? "bg-[#176B52] text-white shadow-xs"
                  : "text-slate-400 hover:text-white"
              }`}
            >
              2. Itinerary &amp; Stays
            </button>
            <button
              type="button"
              onClick={() => setActiveStep("review")}
              className={`px-3 py-1.5 rounded-lg transition-all ${
                activeStep === "review"
                  ? "bg-[#176B52] text-white shadow-xs"
                  : "text-slate-400 hover:text-white"
              }`}
            >
              3. Review Booking
            </button>
          </div>

          <div className="flex items-center gap-2 shrink-0">
            <button
              type="button"
              onClick={() => router.push("/")}
              className="flex items-center gap-1.5 px-3 py-2 text-xs font-bold text-slate-300 hover:text-white bg-slate-800 hover:bg-slate-700 rounded-xl border border-slate-700 transition-colors"
            >
              <ArrowLeft className="w-3.5 h-3.5" />
              Edit Trip
            </button>
          </div>
        </div>
      </div>

      {/* Main Container */}
      <div className="container mx-auto px-4 max-w-6xl pt-6 space-y-6">
        {/* ========================================================= */}
        {/* STEP 1: PACKAGES VIEW                                     */}
        {/* ========================================================= */}
        {activeStep === "packages" && packagesData && (
          <div className="space-y-6 animate-in fade-in">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div>
                <h2 className="text-2xl font-black text-stone-900">
                  Select Your Indian Road-Trip Package
                </h2>
                <p className="text-xs sm:text-sm text-stone-500 mt-0.5">
                  We evaluated your preferences across driving stamina, hotel tiers, and scenic detours to generate {packagesData.packages.length} realistic alternatives.
                </p>
              </div>

              {currentPackage && (
                <button
                  type="button"
                  onClick={() => setActiveStep("itinerary")}
                  className="px-4 py-2 bg-[#176B52] hover:bg-[#104B3F] text-white font-bold text-xs rounded-xl shadow-md shadow-[#176B52]/20 flex items-center gap-1.5 self-start sm:self-auto cursor-pointer"
                >
                  <span>Continue with {currentPackage.title}</span>
                  &rarr;
                </button>
              )}
            </div>

            {/* Packages Grid */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 items-stretch">
              {packagesData.packages.map((pkg) => (
                <PackageCard
                  key={pkg.package_id}
                  pkg={pkg}
                  isSelected={selectedPackageId === pkg.package_id}
                  onSelect={handleSelectPackage}
                  onViewDetails={handleViewPackageDetails}
                />
              ))}
            </div>

            {/* Quick Helper Banner */}
            <div className="p-4 rounded-2xl bg-stone-100/80 border border-stone-200 text-xs text-stone-600 flex items-center justify-between">
              <span>
                <b>Transparent Pricing Guarantee:</b> All packages respect your vehicle category, highway FASTag estimates, and fuel economy. Individual hotels can be customized in the next step.
              </span>
              <DemoBadge label="SIMULATION MODE" className="shrink-0 ml-3" />
            </div>
          </div>
        )}

        {/* ========================================================= */}
        {/* STEP 2: ITINERARY & CUSTOMIZATION VIEW                    */}
        {/* ========================================================= */}
        {activeStep === "itinerary" && (
          <div className="space-y-6 animate-in fade-in">
            {/* Top Action & Metric Strip */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
              {[
                {
                  icon: Route,
                  label: "Total Distance",
                  value: formatKm(planResult.total_distance_km),
                  color: "text-stone-900",
                },
                {
                  icon: Clock,
                  label: "Est. Driving Time",
                  value: formatDuration(planResult.total_duration_hours),
                  color: "text-stone-900",
                },
                {
                  icon: IndianRupee,
                  label: "Trip Budget (INR)",
                  value: formatCurrencyINR(planResult.cost_breakdown.total_inr),
                  color: "text-emerald-700",
                },
                {
                  icon: Users,
                  label: "Per Traveler",
                  value: formatCurrencyINR(
                    planResult.cost_breakdown.cost_per_person_inr ||
                      planResult.cost_breakdown.total_inr
                  ),
                  color: "text-emerald-700",
                },
              ].map(({ icon: Icon, label, value, color }) => (
                <div
                  key={label}
                  className="bg-white p-4 rounded-2xl border border-stone-200 shadow-2xs flex items-start gap-3"
                >
                  <div className="w-8 h-8 rounded-lg bg-[#E7F0E8] flex items-center justify-center shrink-0">
                    <Icon className="w-4 h-4 text-[#176B52]" />
                  </div>
                  <div>
                    <p className="text-[10px] font-semibold text-stone-400 uppercase tracking-wider">
                      {label}
                    </p>
                    <p className={`font-extrabold text-sm sm:text-base ${color}`}>{value}</p>
                  </div>
                </div>
              ))}
            </div>

            {/* Desktop Two-Column Layout */}
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
              {/* Left Column (Sticky Map & Summary) */}
              <div className="lg:col-span-5 space-y-4 lg:sticky lg:top-20">
                {/* Switcher & Compact Map */}
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-1 p-1 bg-stone-100 rounded-xl border border-stone-200">
                    <button
                      type="button"
                      onClick={() => setViewMode("map")}
                      className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-bold transition-all cursor-pointer ${
                        viewMode === "map"
                          ? "bg-white text-stone-900 shadow-2xs border border-stone-200"
                          : "text-stone-600 hover:text-stone-900"
                      }`}
                    >
                      <MapIcon className="w-3.5 h-3.5 text-[#176B52]" />
                      Map Preview
                    </button>
                    <button
                      type="button"
                      onClick={() => setViewMode("schematic")}
                      className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-bold transition-all cursor-pointer ${
                        viewMode === "schematic"
                          ? "bg-white text-stone-900 shadow-2xs border border-stone-200"
                          : "text-stone-600 hover:text-stone-900"
                      }`}
                    >
                      <Mountain className="w-3.5 h-3.5 text-[#176B52]" />
                      Milestones
                    </button>
                  </div>

                  {packagesData && packagesData.packages.length > 1 && (
                    <button
                      type="button"
                      onClick={() => setActiveStep("packages")}
                      className="text-xs font-bold text-[#176B52] hover:text-[#104B3F] flex items-center gap-1 cursor-pointer"
                    >
                      <Layers className="w-3.5 h-3.5" />
                      <span>Switch Package</span>
                    </button>
                  )}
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
                    className="h-[280px] w-full rounded-2xl"
                    isCompactPreview={true}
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

                {/* Cost Breakdown Card */}
                <div className="hidden lg:block">
                  <CostSummaryCard
                    cost={planResult.cost_breakdown}
                    category={planResult.vehicle_profile.category}
                  />

                  {/* Proceed to Booking Review CTA */}
                  <div className="pt-3">
                    <button
                      type="button"
                      onClick={() => {
                        setActiveStep("review");
                        window.scrollTo({ top: 0, behavior: "smooth" });
                      }}
                      className="w-full py-3.5 rounded-2xl bg-[#176B52] hover:bg-[#104B3F] text-white font-extrabold text-sm flex items-center justify-center gap-2 shadow-md shadow-[#176B52]/20 transition-all cursor-pointer"
                    >
                      <FileCheck2 className="w-4 h-4" />
                      <span>Proceed to Booking Review</span>
                      &rarr;
                    </button>
                  </div>
                </div>
              </div>

              {/* Right Column (Itinerary & Staging Hotels) */}
              <div className="lg:col-span-7 space-y-5">
                {/* Highway Advisories */}
                <AdvisoryBanner advisories={planResult.vehicle_advisories} />

                {/* Day-by-Day Timeline */}
                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <div>
                      <h2 className="font-extrabold text-base text-stone-900">
                        Day-by-Day Itinerary &amp; Staging Stops
                      </h2>
                      <p className="text-xs text-stone-500">
                        Click &ldquo;Switch Staging Hotel&rdquo; on any stop to browse alternative accommodations.
                      </p>
                    </div>
                    <span className="text-xs text-stone-500 font-medium bg-stone-100 px-2.5 py-1 rounded-lg border border-stone-200">
                      Pace: {planResult.preferences.pace.toUpperCase()}
                    </span>
                  </div>

                  <DaySplitTimeline
                    days={planResult.days}
                    category={planResult.vehicle_profile.category}
                    onSelectHotel={handleSelectHotel}
                    onOpenCustomizer={openHotelCustomizer}
                  />
                </div>

                {/* Mobile Cost and Review Action */}
                <div className="lg:hidden space-y-4">
                  <CostSummaryCard
                    cost={planResult.cost_breakdown}
                    category={planResult.vehicle_profile.category}
                  />
                  <button
                    type="button"
                    onClick={() => {
                      setActiveStep("review");
                      window.scrollTo({ top: 0, behavior: "smooth" });
                    }}
                    className="w-full py-3.5 rounded-2xl bg-[#176B52] hover:bg-[#104B3F] text-white font-extrabold text-sm flex items-center justify-center gap-2 shadow-md shadow-[#176B52]/20 transition-all cursor-pointer"
                  >
                    <FileCheck2 className="w-4 h-4" />
                    <span>Proceed to Booking Review</span>
                    &rarr;
                  </button>
                </div>

                {/* Packing Checklist */}
                <ChecklistDrawer categories={planResult.packing_checklist} />
              </div>
            </div>
          </div>
        )}

        {/* ========================================================= */}
        {/* STEP 3: BOOKING REVIEW SUMMARY                            */}
        {/* ========================================================= */}
        {activeStep === "review" && (
          <BookingReviewSummary
            packageData={currentPackage}
            plan={planResult}
            travelers={travelers}
            roomsCount={roomsCount}
            onBackToPackages={() => {
              setActiveStep("packages");
              window.scrollTo({ top: 0, behavior: "smooth" });
            }}
            onBackToPlanner={() => router.push("/")}
            onChangeHotel={(dayNum) => {
              setActiveStep("itinerary");
              setTimeout(() => openHotelCustomizer(dayNum), 100);
            }}
            onConfirmDemoPlan={() => {
              console.log("Demo plan confirmed in mock mode");
            }}
          />
        )}
      </div>

      {/* Hotel Customizer Modal */}
      <HotelCustomizerModal
        isOpen={customizerModal.isOpen}
        onClose={() => setCustomizerModal((prev) => ({ ...prev, isOpen: false }))}
        dayNumber={customizerModal.dayNumber}
        stopCity={customizerModal.stopCity}
        travelDate={customizerModal.travelDate}
        travelers={travelers}
        roomsCount={roomsCount}
        currentHotel={customizerModal.currentHotel}
        hotelOptions={customizerModal.hotelOptions}
        onSelectHotel={handleSelectHotel}
      />
    </div>
  );
}
