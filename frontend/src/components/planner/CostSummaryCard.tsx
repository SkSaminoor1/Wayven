import React from "react";
import { Fuel, Receipt, Hotel, Utensils, IndianRupee, ShieldCheck } from "lucide-react";
import { CostBreakdown, VehicleCategory } from "@/lib/types";
import { formatCurrencyINR } from "@/lib/utils";

interface CostSummaryCardProps {
  cost: CostBreakdown;
  category: VehicleCategory;
}

export const CostSummaryCard: React.FC<CostSummaryCardProps> = ({ cost, category }) => {
  return (
    <div className="bg-white rounded-2xl border border-stone-200 p-5 shadow-sm space-y-4">
      <div className="flex items-center justify-between pb-3 border-b border-stone-100">
        <div>
          <h3 className="font-extrabold text-base text-stone-900 flex items-center gap-1.5">
            <IndianRupee className="w-5 h-5 text-emerald-600" />
            <span>Estimated Trip Budget (INR)</span>
          </h3>
          <p className="text-xs text-stone-500 mt-0.5">Indicative Indian highway cost model</p>
        </div>

        <div className="text-right">
          <div className="text-xl font-black text-emerald-700">
            {formatCurrencyINR(cost.total_inr)}
          </div>
          <div className="text-[10px] text-stone-400 font-medium">Estimated Total</div>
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
            ~{cost.fuel_quantity} L / kWh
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
            <span className="font-medium">Staging Hotels</span>
          </div>
          <div className="font-bold text-stone-900 text-sm">
            {formatCurrencyINR(cost.hotel_inr)}
          </div>
          <div className="text-[10px] text-stone-500">Demo transit rates</div>
        </div>

        {/* Food / Dhabas */}
        <div className="p-3 bg-stone-50 rounded-xl border border-stone-200/70 space-y-1">
          <div className="flex items-center gap-1 text-stone-500">
            <Utensils className="w-3.5 h-3.5 text-orange-600" />
            <span className="font-medium">Food & Chai</span>
          </div>
          <div className="font-bold text-stone-900 text-sm">
            {formatCurrencyINR(cost.food_misc_inr)}
          </div>
          <div className="text-[10px] text-stone-500">Dhabas & hydration</div>
        </div>
      </div>

      <div className="text-[11px] text-stone-500 bg-stone-50 p-2.5 rounded-lg border border-stone-200/60 flex items-center gap-2">
        <ShieldCheck className="w-4 h-4 text-stone-400 shrink-0" />
        <span>{cost.disclaimer}</span>
      </div>
    </div>
  );
};

