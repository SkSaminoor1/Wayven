import React from "react";
import { Fuel, Receipt, Hotel, Utensils, IndianRupee, Users, BedDouble } from "lucide-react";
import { CostBreakdown, VehicleCategory } from "@/lib/types";
import { formatCurrencyINR } from "@/lib/utils";
import { Badge } from "@/components/ui/badge";

interface CostSummaryCardProps {
  cost: CostBreakdown;
  category: VehicleCategory;
}

export const CostSummaryCard: React.FC<CostSummaryCardProps> = ({ cost, category }) => {
  return (
    <div className="bg-white rounded-2xl border border-[#DCE5DC] p-5 shadow-xs space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-3 border-b border-[#DCE5DC] gap-2">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <h3 className="font-extrabold text-base text-[#202923] flex items-center gap-1.5">
              <IndianRupee className="w-5 h-5 text-[#176B52]" />
              <span>Trip Budget Breakdown</span>
            </h3>
            <Badge variant="warning" className="text-[10px] font-bold">
              ESTIMATED SIMULATION
            </Badge>
          </div>
          <div className="flex items-center gap-3 text-xs text-[#66736A] font-medium">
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
          <div className="text-xl font-black text-[#104B3F]">
            {formatCurrencyINR(cost.total_inr)}
          </div>
          <div className="text-xs font-bold text-[#202923]">
            {formatCurrencyINR(cost.cost_per_person_inr || cost.total_inr)}{" "}
            <span className="text-[10px] text-[#66736A] font-normal">/ person</span>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
        {/* Fuel */}
        <div className="p-3 bg-[#F4F8F3] rounded-xl border border-[#DCE5DC] space-y-1">
          <div className="flex items-center gap-1 text-[#66736A]">
            <Fuel className="w-3.5 h-3.5 text-[#176B52]" />
            <span className="font-medium">Fuel / Energy</span>
          </div>
          <div className="font-bold text-[#202923] text-sm">
            {formatCurrencyINR(cost.fuel_inr)}
          </div>
          <div className="text-[10px] text-[#66736A]">
            ~{cost.fuel_quantity} {cost.fuel_unit || "L"}
          </div>
        </div>

        {/* Tolls */}
        <div className="p-3 bg-[#F4F8F3] rounded-xl border border-[#DCE5DC] space-y-1">
          <div className="flex items-center gap-1 text-[#66736A]">
            <Receipt className="w-3.5 h-3.5 text-[#176B52]" />
            <span className="font-medium">FASTag Tolls</span>
          </div>
          <div className="font-bold text-[#202923] text-sm">
            {formatCurrencyINR(cost.tolls_inr)}
          </div>
          <div className="text-[10px] text-[#66736A]">
            {category === "motorcycle" ? "NHAI 2-Wheeler Toll Exempt" : "Electronic FASTag"}
          </div>
        </div>

        {/* Staging Stays */}
        <div className="p-3 bg-[#F4F8F3] rounded-xl border border-[#DCE5DC] space-y-1">
          <div className="flex items-center gap-1 text-[#66736A]">
            <Hotel className="w-3.5 h-3.5 text-[#176B52]" />
            <span className="font-medium">Staging Stays</span>
          </div>
          <div className="font-bold text-[#202923] text-sm">
            {formatCurrencyINR(cost.hotel_inr)}
          </div>
          <div className="text-[10px] text-[#66736A]">
            {cost.rooms_count || 1} room(s) &bull; Demo rates
          </div>
        </div>

        {/* Food / Dhabas */}
        <div className="p-3 bg-[#F4F8F3] rounded-xl border border-[#DCE5DC] space-y-1">
          <div className="flex items-center gap-1 text-[#66736A]">
            <Utensils className="w-3.5 h-3.5 text-[#176B52]" />
            <span className="font-medium">Food &amp; Chai</span>
          </div>
          <div className="font-bold text-[#202923] text-sm">
            {formatCurrencyINR(cost.food_misc_inr)}
          </div>
          <div className="text-[10px] text-[#66736A]">
            Estimated Highway Meals
          </div>
        </div>
      </div>
    </div>
  );
};
