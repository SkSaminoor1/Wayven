import React from "react";
import { ShieldCheck, Star, Zap, Wrench, BedDouble, AlertCircle, Check } from "lucide-react";
import { HotelStay } from "@/lib/types";
import { formatCurrencyINR } from "@/lib/utils";
import { DemoBadge } from "../shared/DemoBadge";

interface HotelCardProps {
  hotel: HotelStay;
  isSelected?: boolean;
  onSelect?: (hotel: HotelStay) => void;
  compact?: boolean;
}

export const HotelCard: React.FC<HotelCardProps> = ({
  hotel,
  isSelected = false,
  onSelect,
  compact = false,
}) => {
  const tierColor =
    hotel.tier === "budget"
      ? "bg-stone-100 text-[#202923] border-[#DCE5DC]"
      : hotel.tier === "premium"
      ? "bg-purple-50 text-purple-800 border-purple-200"
      : "bg-[#E7F0E8] text-[#124E4A] border-[#DCE5DC]";

  return (
    <div
      onClick={() => onSelect && onSelect(hotel)}
      className={`bg-white rounded-xl border transition-all ${
        isSelected
          ? "border-[#176B52] ring-2 ring-[#176B52]/20 shadow-md"
          : "border-[#DCE5DC] hover:border-stone-400 shadow-xs"
      } ${onSelect ? "cursor-pointer" : ""}`}
    >
      {/* Top Banner with Demo Badge */}
      {!compact && (
        <div className="bg-[#FAF7EE] px-3.5 py-1.5 border-b border-[#E8C56A]/30 flex items-center justify-between">
          <DemoBadge label="SIMULATED DEMO STAY" />
          <div className="flex items-center gap-1.5">
            {hotel.tier && (
              <span className={`text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded border ${tierColor}`}>
                {hotel.tier} Tier
              </span>
            )}
            <span className="text-[10px] font-bold text-[#124E4A]">
              {hotel.rooms_allocated || 1} Room(s)
            </span>
          </div>
        </div>
      )}

      <div className="p-3.5 space-y-2.5">
        <div className="flex items-start justify-between gap-2">
          <div>
            <h4 className="font-bold text-[#202923] text-xs sm:text-sm flex items-center gap-1.5">
              <BedDouble className="w-4 h-4 text-[#176B52] shrink-0" />
              <span>{hotel.name}</span>
              {isSelected && (
                <span className="w-4 h-4 rounded-full bg-[#176B52] text-white flex items-center justify-center shrink-0">
                  <Check className="w-2.5 h-2.5" />
                </span>
              )}
            </h4>
            <p className="text-[11px] text-[#66736A] mt-0.5">{hotel.city}, India</p>
          </div>

          <div className="text-right shrink-0">
            <div className="text-sm font-extrabold text-[#202923]">
              {formatCurrencyINR(hotel.estimated_price_inr)}
            </div>
            <div className="text-[10px] text-[#66736A] font-medium">
              {hotel.price_label}
            </div>
          </div>
        </div>

        {/* Feature Badges for Road Trips */}
        <div className="flex flex-wrap gap-1.5 pt-0.5">
          {hotel.has_secured_parking && (
            <span className="inline-flex items-center gap-1 text-[10px] font-medium bg-[#E7F0E8] text-[#124E4A] px-2 py-0.5 rounded border border-[#DCE5DC]">
              <ShieldCheck className="w-3 h-3 text-[#176B52]" />
              Secure Parking
            </span>
          )}

          {hotel.is_bike_friendly && (
            <span className="inline-flex items-center gap-1 text-[10px] font-medium bg-[#F4F8F3] text-[#124E4A] px-2 py-0.5 rounded border border-[#DCE5DC]">
              <Wrench className="w-3 h-3 text-[#176B52]" />
              Bike Wash / Tool Point
            </span>
          )}

          {hotel.has_ev_charging && (
            <span className="inline-flex items-center gap-1 text-[10px] font-medium bg-sky-50 text-sky-800 px-2 py-0.5 rounded border border-sky-200">
              <Zap className="w-3 h-3 text-sky-600" />
              EV Charger
            </span>
          )}

          {hotel.rating && (
            <span className="inline-flex items-center gap-1 text-[10px] font-medium bg-[#FAF7EE] text-[#8C6D23] px-2 py-0.5 rounded border border-[#E8C56A]/40">
              <Star className="w-3 h-3 text-[#E8C56A] fill-[#E8C56A]" />
              {hotel.rating}
            </span>
          )}
        </div>

        {/* Disclaimer Notice */}
        {!compact && hotel.disclaimer && (
          <div className="pt-2 border-t border-[#DCE5DC] flex items-start gap-1.5 text-[9px] text-[#66736A] italic">
            <AlertCircle className="w-3 h-3 text-[#66736A] shrink-0 mt-0.5" />
            <span>{hotel.disclaimer}</span>
          </div>
        )}
      </div>
    </div>
  );
};
