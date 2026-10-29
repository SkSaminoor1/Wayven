import React from "react";
import { ShieldCheck, Star, Zap, Wrench, BedDouble, AlertCircle, Check } from "lucide-react";
import { HotelStay } from "@/lib/types";
import { formatCurrencyINR } from "@/lib/utils";
import { DemoBadge } from "../shared/DemoBadge";
import { Badge } from "@/components/ui/badge";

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
      ? "bg-stone-100 text-stone-800 border-stone-200"
      : hotel.tier === "premium"
      ? "bg-purple-50 text-purple-800 border-purple-200"
      : "bg-blue-50 text-blue-800 border-blue-200";

  return (
    <div
      onClick={() => onSelect && onSelect(hotel)}
      className={`bg-white rounded-xl border transition-all ${
        isSelected
          ? "border-orange-500 ring-2 ring-orange-500/20 shadow-md"
          : "border-stone-200 hover:border-stone-300 shadow-xs"
      } ${onSelect ? "cursor-pointer" : ""}`}
    >
      {/* Top Banner with Demo Badge */}
      {!compact && (
        <div className="bg-amber-500/10 px-3.5 py-1.5 border-b border-amber-500/20 flex items-center justify-between">
          <DemoBadge label="SIMULATED DEMO STAY" />
          <div className="flex items-center gap-1.5">
            {hotel.tier && (
              <span className={`text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded border ${tierColor}`}>
                {hotel.tier} Tier
              </span>
            )}
            <span className="text-[10px] font-bold text-amber-900">
              {hotel.rooms_allocated || 1} Room(s)
            </span>
          </div>
        </div>
      )}

      <div className="p-3.5 space-y-2.5">
        <div className="flex items-start justify-between gap-2">
          <div>
            <h4 className="font-bold text-stone-900 text-xs sm:text-sm flex items-center gap-1.5">
              <BedDouble className="w-4 h-4 text-orange-600 shrink-0" />
              <span>{hotel.name}</span>
              {isSelected && (
                <span className="w-4 h-4 rounded-full bg-orange-600 text-white flex items-center justify-center shrink-0">
                  <Check className="w-2.5 h-2.5" />
                </span>
              )}
            </h4>
            <p className="text-[11px] text-stone-500 mt-0.5">{hotel.city}, India</p>
          </div>

          <div className="text-right shrink-0">
            <div className="text-sm font-extrabold text-stone-900">
              {formatCurrencyINR(hotel.estimated_price_inr)}
            </div>
            <div className="text-[10px] text-stone-500 font-medium">
              {hotel.price_label}
            </div>
          </div>
        </div>

        {/* Feature Badges for Road Trips */}
        <div className="flex flex-wrap gap-1.5 pt-0.5">
          {hotel.has_secured_parking && (
            <span className="inline-flex items-center gap-1 text-[10px] font-medium bg-emerald-50 text-emerald-800 px-2 py-0.5 rounded border border-emerald-200">
              <ShieldCheck className="w-3 h-3 text-emerald-600" />
              Secure Parking
            </span>
          )}

          {hotel.is_bike_friendly && (
            <span className="inline-flex items-center gap-1 text-[10px] font-medium bg-orange-50 text-orange-800 px-2 py-0.5 rounded border border-orange-200">
              <Wrench className="w-3 h-3 text-orange-600" />
              Bike Wash / Tool Point
            </span>
          )}

          {hotel.has_ev_charging && (
            <span className="inline-flex items-center gap-1 text-[10px] font-medium bg-sky-50 text-sky-800 px-2 py-0.5 rounded border border-sky-200">
              <Zap className="w-3 h-3 text-sky-600" />
              EV Charger
            </span>
          )}

          <span className="inline-flex items-center gap-1 text-[10px] font-medium bg-amber-50 text-amber-800 px-2 py-0.5 rounded border border-amber-200">
            <Star className="w-3 h-3 text-amber-500 fill-amber-500" />
            {hotel.rating}
          </span>
        </div>

        {/* Disclaimer Notice */}
        {!compact && (
          <div className="pt-2 border-t border-stone-100 flex items-start gap-1.5 text-[9px] text-stone-500 italic">
            <AlertCircle className="w-3 h-3 text-stone-400 shrink-0 mt-0.5" />
            <span>{hotel.disclaimer}</span>
          </div>
        )}
      </div>
    </div>
  );
};
