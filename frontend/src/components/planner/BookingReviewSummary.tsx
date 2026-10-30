import React, { useState } from "react";
import { TripPlanResponse, TripPackage } from "@/lib/types";
import { formatCurrencyINR, formatKm, formatDuration } from "@/lib/utils";
import { DemoBadge } from "@/components/shared/DemoBadge";
import {
  Compass,
  ArrowLeft,
  Calendar,
  MapPin,
  BedDouble,
  Users,
  ShieldCheck,
  CheckCircle2,
  FileCheck2,
  AlertTriangle,
  RotateCcw,
  Sparkles,
} from "lucide-react";

interface BookingReviewSummaryProps {
  packageData: TripPackage | null;
  plan: TripPlanResponse;
  travelers: number;
  roomsCount: number;
  onBackToPackages: () => void;
  onBackToPlanner: () => void;
  onChangeHotel: (dayNumber: number) => void;
  onConfirmDemoPlan: () => void;
}

export const BookingReviewSummary: React.FC<BookingReviewSummaryProps> = ({
  packageData,
  plan,
  travelers,
  roomsCount,
  onBackToPackages,
  onBackToPlanner,
  onChangeHotel,
  onConfirmDemoPlan,
}) => {
  const [confirmed, setConfirmed] = useState(false);

  const stagingDays = plan.days.filter((d) => d.overnight_stay);

  if (confirmed) {
    return (
      <div className="max-w-3xl mx-auto py-12 px-4 space-y-6 text-center animate-in fade-in">
        <div className="w-16 h-16 rounded-full bg-[#E7F0E8] text-[#176B52] mx-auto flex items-center justify-center">
          <CheckCircle2 className="w-10 h-10" />
        </div>
        <div className="space-y-2">
          <DemoBadge label="SIMULATION CONFIRMED • ₹0 CHARGED" className="mb-2" />
          <h2 className="text-2xl sm:text-3xl font-black text-[#202923]">
            Road Trip Plan Confirmed (Demo Mode)
          </h2>
          <p className="text-[#66736A] text-sm max-w-lg mx-auto leading-relaxed">
            Your travel schedule, route geometry, fuel pit-stops, and transit staging stays have been finalized in Wayven.
          </p>
        </div>

        {/* Explicit Disclosure Notice */}
        <div className="p-4 rounded-2xl bg-[#FAF7EE] border border-[#E8C56A]/40 text-left text-xs text-[#8C6D23] space-y-2 max-w-xl mx-auto">
          <div className="font-bold flex items-center gap-1.5 text-[#8C6D23]">
            <AlertTriangle className="w-4 h-4 text-[#8C6D23] shrink-0" />
            <span>Strict Demonstration Disclosure Notice</span>
          </div>
          <p className="leading-relaxed opacity-90">
            No payment transaction has been processed and no live hotel reservation has been completed. Staging rates, fuel estimates, and toll charges are planning simulations for India-first routing evaluation.
          </p>
        </div>

        <div className="flex flex-wrap items-center justify-center gap-3 pt-4">
          <button
            type="button"
            onClick={() => setConfirmed(false)}
            className="px-5 py-2.5 rounded-xl border border-[#DCE5DC] bg-white hover:bg-[#F4F8F3] font-bold text-xs text-[#202923] cursor-pointer"
          >
            Review Trip Details
          </button>
          <button
            type="button"
            onClick={onBackToPlanner}
            className="px-5 py-2.5 rounded-xl bg-[#176B52] hover:bg-[#104B3F] font-bold text-xs text-white shadow-md shadow-[#176B52]/20 cursor-pointer"
          >
            Plan Another Trip
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6 max-w-4xl mx-auto pb-12 animate-in fade-in">
      {/* Navigation and Title */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-[#DCE5DC]">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <DemoBadge label="BOOKING SUMMARY PREVIEW" />
            <span className="text-xs font-semibold text-[#66736A]">Step 3 of 3</span>
          </div>
          <h2 className="text-2xl font-black text-[#202923]">Review Road-Trip Plan</h2>
          <p className="text-xs text-[#66736A]">
            Package: <span className="font-bold text-[#202923]">{packageData?.title || plan.title}</span>
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={onBackToPackages}
            className="px-3.5 py-2 rounded-xl text-xs font-bold bg-white border border-[#DCE5DC] text-[#202923] hover:bg-[#F4F8F3] flex items-center gap-1.5 cursor-pointer"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            Back to Packages
          </button>
          <button
            type="button"
            onClick={onBackToPlanner}
            className="px-3.5 py-2 rounded-xl text-xs font-bold bg-white border border-[#DCE5DC] text-[#202923] hover:bg-[#F4F8F3] flex items-center gap-1.5 cursor-pointer"
          >
            <RotateCcw className="w-3.5 h-3.5" />
            Edit Trip
          </button>
        </div>
      </div>

      {/* Package Header Card */}
      <div className="p-6 rounded-3xl bg-white border border-[#DCE5DC] shadow-xs space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="space-y-1">
            <span className="text-[10px] font-bold tracking-wider uppercase text-[#124E4A] bg-[#E7F0E8] px-2 py-0.5 rounded border border-[#DCE5DC]">
              {packageData?.package_tier?.toUpperCase() || "STANDARD"} PACKAGE
            </span>
            <h3 className="text-lg font-black text-[#202923]">{plan.title}</h3>
            <p className="text-xs text-[#66736A]">
              {formatKm(plan.total_distance_km)} &bull; {plan.total_days} Days (~{formatDuration(plan.total_duration_hours)} driving) &bull; {travelers} Traveler{travelers > 1 ? "s" : ""} ({roomsCount} Room{roomsCount > 1 ? "s" : ""})
            </p>
          </div>

          <div className="text-right shrink-0">
            <span className="text-[10px] uppercase font-bold text-stone-400 block">Total Estimated Cost</span>
            <span className="text-2xl font-black text-[#104B3F]">
              {formatCurrencyINR(plan.cost_breakdown.total_inr)}
            </span>
            <span className="text-xs font-semibold text-[#66736A] block">
              {formatCurrencyINR(plan.cost_breakdown.cost_per_person_inr)} / person
            </span>
          </div>
        </div>

        {/* Route Endpoints */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-3 border-t border-[#DCE5DC] text-xs">
          <div className="flex items-center gap-2 p-3 bg-[#F4F8F3] rounded-xl border border-[#DCE5DC]/60">
            <MapPin className="w-4 h-4 text-[#176B52]" />
            <div>
              <span className="text-[10px] text-stone-400 font-bold block">ORIGIN</span>
              <span className="font-bold text-[#202923]">{plan.origin.name || "Origin"}</span>
            </div>
          </div>
          <div className="flex items-center gap-2 p-3 bg-[#F4F8F3] rounded-xl border border-[#DCE5DC]/60">
            <MapPin className="w-4 h-4 text-red-600" />
            <div>
              <span className="text-[10px] text-stone-400 font-bold block">DESTINATION</span>
              <span className="font-bold text-[#202923]">{plan.destination.name || "Destination"}</span>
            </div>
          </div>
        </div>
      </div>

      {/* Selected Hotels by Overnight Stop */}
      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <h3 className="text-base font-extrabold text-[#202923] flex items-center gap-2">
            <BedDouble className="w-4 h-4 text-[#176B52]" />
            <span>Overnight Staging Stays ({stagingDays.length} Nights)</span>
          </h3>
          <span className="text-xs font-semibold text-[#66736A]">
            {roomsCount} Room{roomsCount > 1 ? "s" : ""} allocated per night
          </span>
        </div>

        <div className="space-y-3">
          {stagingDays.map((day) => {
            const hotel = day.overnight_stay!;
            return (
              <div
                key={day.day_number}
                className="p-5 rounded-2xl bg-white border border-[#DCE5DC] shadow-2xs flex flex-col sm:flex-row sm:items-center justify-between gap-4"
              >
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <span className="w-6 h-6 rounded bg-[#176B52] text-white font-extrabold text-xs flex items-center justify-center">
                      D{day.day_number}
                    </span>
                    <span className="font-black text-sm text-[#202923]">{hotel.name}</span>
                    <span className="text-[10px] uppercase font-bold text-[#124E4A] bg-[#E7F0E8] px-2 py-0.5 rounded border border-[#DCE5DC]">
                      {hotel.tier || "Standard"}
                    </span>
                  </div>
                  <p className="text-xs text-[#66736A]">
                    Location: <span className="font-bold text-[#202923]">{hotel.city}</span> &bull; {day.date || `Day ${day.day_number}`} &bull; Rating: {hotel.rating}/5.0
                  </p>
                  <p className="text-[11px] text-stone-400">
                    {hotel.is_bike_friendly ? "🏍️ Bike-Friendly • " : ""}
                    {hotel.has_secured_parking ? "🛡️ Gated Parking • " : ""}
                    {hotel.has_ev_charging ? "⚡ EV Station • " : ""}
                    Demo Transit Inventory
                  </p>
                </div>

                <div className="flex items-center justify-between sm:flex-col sm:items-end gap-2 border-t sm:border-t-0 pt-2 sm:pt-0 border-stone-100">
                  <div className="text-right">
                    <span className="text-sm font-extrabold text-[#202923]">
                      {formatCurrencyINR(hotel.estimated_price_inr * roomsCount)}
                    </span>
                    <span className="text-[10px] text-stone-400 block">
                      ({roomsCount} room{roomsCount > 1 ? "s" : ""} &times; {formatCurrencyINR(hotel.estimated_price_inr)})
                    </span>
                  </div>

                  <button
                    type="button"
                    onClick={() => onChangeHotel(day.day_number)}
                    className="px-3 py-1.5 rounded-lg text-xs font-bold text-[#176B52] bg-[#E7F0E8] hover:bg-[#DCE5DC] border border-[#DCE5DC] transition-colors cursor-pointer"
                  >
                    Change Hotel
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Comprehensive Cost Breakdown */}
      <div className="p-6 rounded-3xl bg-white border border-[#DCE5DC] shadow-xs space-y-4">
        <h3 className="text-base font-extrabold text-[#202923]">Estimated Cost Breakdown</h3>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
          <div className="p-3 bg-[#F4F8F3] rounded-xl border border-[#DCE5DC]">
            <span className="text-stone-400 font-semibold block text-[10px]">FUEL ESTIMATE</span>
            <span className="font-extrabold text-[#202923] text-sm">
              {formatCurrencyINR(plan.cost_breakdown.fuel_inr)}
            </span>
            <span className="text-[10px] text-[#66736A] block mt-0.5">
              ~{plan.cost_breakdown.fuel_quantity} {plan.cost_breakdown.fuel_unit}
            </span>
          </div>

          <div className="p-3 bg-[#F4F8F3] rounded-xl border border-[#DCE5DC]">
            <span className="text-stone-400 font-semibold block text-[10px]">FASTAG TOLLS</span>
            <span className="font-extrabold text-[#202923] text-sm">
              {formatCurrencyINR(plan.cost_breakdown.tolls_inr)}
            </span>
            <span className="text-[10px] text-[#66736A] block mt-0.5">
              National Highway Plazas
            </span>
          </div>

          <div className="p-3 bg-[#F4F8F3] rounded-xl border border-[#DCE5DC]">
            <span className="text-stone-400 font-semibold block text-[10px]">ACCOMMODATION</span>
            <span className="font-extrabold text-[#202923] text-sm">
              {formatCurrencyINR(plan.cost_breakdown.hotel_inr)}
            </span>
            <span className="text-[10px] text-[#66736A] block mt-0.5">
              {stagingDays.length} night{stagingDays.length > 1 ? "s" : ""}, {roomsCount} room{roomsCount > 1 ? "s" : ""}
            </span>
          </div>

          <div className="p-3 bg-[#F4F8F3] rounded-xl border border-[#DCE5DC]">
            <span className="text-stone-400 font-semibold block text-[10px]">FOOD &amp; DHABA</span>
            <span className="font-extrabold text-[#202923] text-sm">
              {formatCurrencyINR(plan.cost_breakdown.food_misc_inr)}
            </span>
            <span className="text-[10px] text-[#66736A] block mt-0.5">
              {travelers} traveler{travelers > 1 ? "s" : ""} &times; {plan.total_days} days
            </span>
          </div>
        </div>

        <div className="p-4 rounded-2xl bg-[#104B3F] text-white flex flex-col sm:flex-row sm:items-center justify-between gap-3 shadow-sm">
          <div>
            <span className="text-xs font-semibold text-white/70 block">ESTIMATED GRAND TOTAL</span>
            <span className="text-2xl font-black text-[#E8C56A]">
              {formatCurrencyINR(plan.cost_breakdown.total_inr)}
            </span>
          </div>
          <div className="text-right">
            <span className="text-xs font-semibold text-white/70 block">PER TRAVELER</span>
            <span className="text-xl font-bold text-emerald-200">
              {formatCurrencyINR(plan.cost_breakdown.cost_per_person_inr)}
            </span>
          </div>
        </div>
      </div>

      {/* Confirmation Call-To-Action */}
      <div className="p-6 rounded-3xl bg-[#F4F8F3] border border-[#DCE5DC] space-y-4">
        <div className="space-y-1">
          <h4 className="font-extrabold text-[#202923] text-base">Ready to Lock Your Road-Trip Plan?</h4>
          <p className="text-xs text-[#66736A] leading-relaxed">
            Clicking &ldquo;Confirm Demo Plan&rdquo; finalizes your route, pit-stops, and transit hotel choices. No credit card or live booking is made.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <button
            type="button"
            onClick={() => {
              onConfirmDemoPlan();
              setConfirmed(true);
            }}
            className="py-3 px-6 rounded-xl bg-[#176B52] hover:bg-[#104B3F] text-white font-black text-sm shadow-md shadow-[#176B52]/20 flex items-center gap-2 transition-all cursor-pointer"
          >
            <FileCheck2 className="w-4 h-4" />
            <span>Confirm Demo Plan</span>
          </button>
          <button
            type="button"
            onClick={onBackToPackages}
            className="py-3 px-5 rounded-xl bg-white border border-[#DCE5DC] text-[#202923] font-bold text-xs hover:bg-[#F4F8F3] transition-colors cursor-pointer"
          >
            Explore Other Packages
          </button>
        </div>
      </div>
    </div>
  );
};
