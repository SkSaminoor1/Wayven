import React from "react";
import { Coffee, Compass, Zap } from "lucide-react";
import { TravelPace, VehicleCategory } from "@/lib/types";

interface PaceSelectorProps {
  value: TravelPace;
  category: VehicleCategory;
  onChange: (pace: TravelPace) => void;
}

export const PaceSelector: React.FC<PaceSelectorProps> = ({ value, category, onChange }) => {
  const isBike = category === "motorcycle";

  return (
    <div className="space-y-2">
      <label className="block text-xs font-bold text-[#202923] uppercase tracking-wider">
        Daily Driving Tolerance &amp; Saddle Pace
      </label>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
        {/* Chill */}
        <button
          type="button"
          onClick={() => onChange("chill")}
          className={`p-3 rounded-xl border text-left transition-all cursor-pointer ${
            value === "chill"
              ? "border-[#176B52] bg-[#E7F0E8] ring-2 ring-[#176B52]/20 shadow-xs"
              : "border-[#DCE5DC] bg-white hover:border-stone-400"
          }`}
        >
          <div className="flex items-center gap-2 mb-1">
            <Coffee className="w-4 h-4 text-[#8C6D23]" />
            <span className="font-bold text-xs text-[#202923]">Chill &amp; Scenic</span>
          </div>
          <div className="text-[11px] text-[#66736A] font-medium">
            {isBike ? "4–5 hrs saddle time • ~200-240 km/day" : "5–6 hrs driving • ~300-380 km/day"}
          </div>
          <p className="text-[10px] text-[#66736A] mt-1 leading-snug">
            Late breakfasts, frequent chai breaks, arrive at stay before 4:30 PM.
          </p>
        </button>

        {/* Balanced */}
        <button
          type="button"
          onClick={() => onChange("balanced")}
          className={`p-3 rounded-xl border text-left transition-all cursor-pointer ${
            value === "balanced"
              ? "border-[#176B52] bg-[#E7F0E8] ring-2 ring-[#176B52]/20 shadow-xs"
              : "border-[#DCE5DC] bg-white hover:border-stone-400"
          }`}
        >
          <div className="flex items-center gap-2 mb-1">
            <Compass className="w-4 h-4 text-[#176B52]" />
            <span className="font-bold text-xs text-[#202923]">Balanced Touring</span>
          </div>
          <div className="text-[11px] text-[#66736A] font-medium">
            {isBike ? "6–7 hrs saddle time • ~300-360 km/day" : "7–8 hrs driving • ~450-520 km/day"}
          </div>
          <p className="text-[10px] text-[#66736A] mt-1 leading-snug">
            Standard touring pace. Sunset arrival (~6:00 PM), fuel &amp; lunch pit-stops.
          </p>
        </button>

        {/* Hardcore */}
        <button
          type="button"
          onClick={() => onChange("hardcore")}
          className={`p-3 rounded-xl border text-left transition-all cursor-pointer ${
            value === "hardcore"
              ? "border-[#176B52] bg-[#E7F0E8] ring-2 ring-[#176B52]/20 shadow-xs"
              : "border-[#DCE5DC] bg-white hover:border-stone-400"
          }`}
        >
          <div className="flex items-center gap-2 mb-1">
            <Zap className="w-4 h-4 text-red-600" />
            <span className="font-bold text-xs text-[#202923]">Iron Butt / Dawn to Dusk</span>
          </div>
          <div className="text-[11px] text-[#66736A] font-medium">
            {isBike ? "8–10 hrs saddle time • ~450-550 km/day" : "10–12 hrs driving • ~650-750 km/day"}
          </div>
          <p className="text-[10px] text-[#66736A] mt-1 leading-snug">
            Early 5:30 AM roll-out, quick splash &amp; dash fuel stops, highway endurance.
          </p>
        </button>
      </div>
    </div>
  );
};
