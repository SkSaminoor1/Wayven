import React from "react";
import { Fuel, Receipt, Hotel, Utensils, IndianRupee, ShieldCheck, Users, BedDouble, AlertCircle } from "lucide-react";
import { CostBreakdown, VehicleCategory } from "@/lib/types";
import { formatCurrencyINR } from "@/lib/utils";
import { Badge } from "@/components/ui/badge";

interface CostSummaryCardProps {
  cost: CostBreakdown;
  category: VehicleCategory;
}

export const CostSummaryCard: React.FC<CostSummaryCardProps> = ({ cost, category }) => {
  return (
    <div className="bg-white rounded-2xl border border-stone-200 p-5 shadow-sm space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-3 border-b border-stone-100 gap-2">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <h3 className="font-extrabold text-base text-stone-900 flex items-center gap-1.5">
              <IndianRupee className="w-5 h-5 text-emerald-600" />
              <span>Trip Budget Breakdown</span>
            </h3>
            <Badge variant="warning" className="text-[10px] font-bold">
              ESTIMATED SIMULATION
            </Badge>
          </div>
          <div className="flex items-center gap-3 text-xs text-stone-500 font-medium">
            <span className="flex items-center gap-1">
              <Users className="w-3.5 h-3.5 text-stone-400" />
              {cost.travelers_count || 1} {cost.travelers_count > 1 ? "Travelers" : "Traveler"}
            </span>
            <span className="flex items-center gap-1">
              <BedDouble className="w-3.5 h-3.5 text-stone-400" />
              {cost.rooms_count || 1} {cost.rooms_count > 1 ? "Rooms Allocated" : "Room Allocated"}
            </span>
          </div>
        </div>

        <div className="text-left sm:text-right">
          <div className="text-xl font-black text-emerald-700">
            {formatCurrencyINR(cost.total_inr)}
          </div>
          <div className="text-xs font-bold text-stone-700">
            {formatCurrencyINR(cost.cost_per_person_inr || cost.total_inr)}{" "}
            <span className="text-[10px] text-stone-500 font-normal">/ person</span>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
        {/* Fuel */}
        <div className="p-3 bg-stone-50 rounded-xl border border-stone-200/70 space-y-1">
          <div className="flex items-center gap-1 text-stone-500">
            <Fuel className="w-3.5 h-3.5 text-orange-600" />
            <span className="font-medium">Fuel / Energy</span>
          </div>
          <div className="font-bold text-stone-900 text-sm">
            {formatCurrencyINR(cost.fuel_inr)}
          </div>
          <div className="text-[10px] text-stone-500">
            ~{cost.fuel_quantity} {cost.fuel_unit || "L"}
          </div>
        </div>

        {/* Tolls */}
        <div className="p-3 bg-stone-50 rounded-xl border border-stone-200/70 space-y-1">
          <div className="flex items-center gap-1 text-stone-500">
            <Receipt className="w-3.5 h-3.5 text-orange-600" />
            <span className="font-medium">FASTag Tolls</span>
          </div>
          <div className="font-bold text-stone-900 text-sm">
            {formatCurrencyINR(cost.tolls_inr)}
          </div>
          <div className="text-[10px] text-stone-500">
            {category === "motorcycle" ? "NHAI 2-Wheeler Toll Exempt" : "Electronic FASTag"}
          </div>
        </div>

        {/* Staging Stays */}
        <div className="p-3 bg-stone-50 rounded-xl border border-stone-200/70 space-y-1">
          <div className="flex items-center gap-1 text-stone-500">
            <Hotel className="w-3.5 h-3.5 text-orange-600" />
            <span className="font-medium">Staging Stays</span>
          </div>
          <div className="font-bold text-stone-900 text-sm">
            {formatCurrencyINR(cost.hotel_inr)}
          </div>
          <div className="text-[10px] text-stone-500">
            {cost.rooms_count || 1} room(s) &bull; Demo rates
          </div>
        </div>

        {/* Food / Dhabas */}
        <div className="p-3 bg-stone-50 rounded-xl border border-stone-200/70 space-y-1">
          <div className="flex items-center gap-1 text-stone-500">
            <Utensils className="w-3.5 h-3.5 text-orange-600" />
            <span className="font-medium">Food &amp; Chai</span>
          </div>
          <div className="font-bold text-stone-900 text-sm">
            {formatCurrencyINR(cost.food_misc_inr)}
          </div>
          <div className="text-[10px] text-stone-500">Dhabas &amp; hydration</div>
        </div>
      </div>

      <div className="text-[11px] text-stone-500 bg-stone-50 p-2.5 rounded-lg border border-stone-200/60 flex items-start gap-2">
        <AlertCircle className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
        <div>
          <span className="font-semibold text-stone-700">Estimate vs. Quote Separation: </span>
          <span>{cost.disclaimer}</span>
        </div>
      </div>
    </div>
  );
};
