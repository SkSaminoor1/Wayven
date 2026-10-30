import React from "react";
import { HotelStay } from "@/lib/types";
import { formatCurrencyINR } from "@/lib/utils";
import { DemoBadge } from "@/components/shared/DemoBadge";
import {
  X,
  Star,
  ShieldCheck,
  Zap,
  Bike,
  Building,
  Check,
  IndianRupee,
} from "lucide-react";

interface HotelCustomizerModalProps {
  isOpen: boolean;
  onClose: () => void;
  dayNumber: number;
  stopCity: string;
  travelDate?: string;
  travelers: number;
  roomsCount: number;
  currentHotel: HotelStay | null;
  hotelOptions: HotelStay[];
  onSelectHotel: (dayNumber: number, hotel: HotelStay) => void;
}

export const HotelCustomizerModal: React.FC<HotelCustomizerModalProps> = ({
  isOpen,
  onClose,
  dayNumber,
  stopCity,
  travelDate,
  travelers,
  roomsCount,
  currentHotel,
  hotelOptions,
  onSelectHotel,
}) => {
  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-xs animate-in fade-in">
      <div
        className="bg-white w-full max-w-3xl rounded-3xl shadow-2xl overflow-hidden border border-[#DCE5DC] flex flex-col max-h-[90vh]"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Modal Header */}
        <div className="px-6 py-5 border-b border-[#DCE5DC] flex items-center justify-between bg-[#FAFAF6]">
          <div>
            <div className="flex items-center gap-2">
              <span className="w-6 h-6 rounded-lg bg-[#176B52] text-white font-extrabold text-xs flex items-center justify-center shadow-xs">
                D{dayNumber}
              </span>
              <h3 className="text-lg font-black text-[#202923]">
                Customize Staging Hotel in {stopCity}
              </h3>
            </div>
            <p className="text-xs text-[#66736A] mt-1">
              Select an alternative transit hotel for Day {dayNumber}
              {travelDate ? ` (${travelDate})` : ""} &bull; {travelers} Traveler{travelers > 1 ? "s" : ""} &bull; {roomsCount} Room{roomsCount > 1 ? "s" : ""}
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="w-8 h-8 rounded-full bg-stone-100 hover:bg-stone-200 text-[#66736A] flex items-center justify-center transition-colors cursor-pointer"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Notice Strip */}
        <div className="px-6 py-2.5 bg-[#FAF7EE] border-b border-[#E8C56A]/30 text-xs text-[#8C6D23] flex items-center justify-between">
          <span>
            <b>Isolated Stop Customization:</b> Changing this hotel updates Day {dayNumber}'s stay and recalculates the package budget without affecting route geometry or other days.
          </span>
          <DemoBadge label="SIMULATION RATES" className="shrink-0 ml-2" />
        </div>

        {/* Hotel Options List */}
        <div className="p-6 overflow-y-auto space-y-3 flex-1 bg-[#FAFAF6]">
          {hotelOptions.length === 0 ? (
            <div className="text-center py-10 text-stone-400 text-sm">
              No alternative transit stays found for this location.
            </div>
          ) : (
            hotelOptions.map((opt) => {
              const isSelected = currentHotel?.id === opt.id;
              const ratePerNight = opt.estimated_price_inr;
              const totalForRooms = ratePerNight * roomsCount;

              return (
                <div
                  key={opt.id}
                  onClick={() => {
                    onSelectHotel(dayNumber, opt);
                    onClose();
                  }}
                  className={`p-4 rounded-2xl border-2 transition-all cursor-pointer flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-white ${
                    isSelected
                      ? "border-[#176B52] bg-[#E7F0E8]/40 ring-1 ring-[#176B52]/20"
                      : "border-[#DCE5DC] hover:border-stone-400 hover:bg-stone-50/50"
                  }`}
                >
                  <div className="space-y-1.5 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <h4 className="font-bold text-[#202923] text-sm">{opt.name}</h4>
                      {opt.star_category && (
                        <div className="flex items-center text-[#E8C56A] text-xs font-bold gap-0.5">
                          <Star className="w-3 h-3 fill-[#E8C56A] text-[#E8C56A]" />
                          <span>{opt.star_category}★</span>
                        </div>
                      )}
                      <span className="text-[10px] font-semibold uppercase px-2 py-0.5 rounded bg-[#F4F8F3] text-[#124E4A] border border-[#DCE5DC]">
                        {opt.tier || "Standard"}
                      </span>
                    </div>

                    <p className="text-xs text-[#66736A]">
                      Located in {opt.city} &bull; Rating {opt.rating || 4.0}/5.0 &bull; ~1.5–3.0 km from highway transit stop
                    </p>
                    <p className="text-[11px] text-stone-400">
                      Room Type: Standard AC Comfort &bull; Demo Simulation Rate
                    </p>

                    {/* Amenities Badges */}
                    <div className="flex flex-wrap gap-1.5 pt-1 text-[11px] text-stone-600">
                      {opt.has_secured_parking && (
                        <span className="flex items-center gap-1 bg-[#F4F8F3] border border-[#DCE5DC] rounded px-1.5 py-0.5 font-medium text-[#124E4A]">
                          <ShieldCheck className="w-3 h-3 text-[#176B52]" /> Secured Parking
                        </span>
                      )}
                      {opt.is_bike_friendly && (
                        <span className="flex items-center gap-1 bg-[#F4F8F3] border border-[#DCE5DC] rounded px-1.5 py-0.5 font-medium text-[#124E4A]">
                          <Bike className="w-3 h-3 text-[#176B52]" /> Bike Friendly
                        </span>
                      )}
                      {opt.has_ev_charging && (
                        <span className="flex items-center gap-1 bg-white border border-stone-200 rounded px-1.5 py-0.5 font-medium text-blue-700">
                          <Zap className="w-3 h-3 text-blue-600" /> EV Station
                        </span>
                      )}
                    </div>
                  </div>

                  {/* Pricing and Action */}
                  <div className="sm:text-right shrink-0 flex sm:flex-col items-center sm:items-end justify-between border-t sm:border-t-0 pt-2 sm:pt-0 border-stone-100">
                    <div>
                      <div className="text-base font-black text-[#202923]">
                        {formatCurrencyINR(ratePerNight)}
                        <span className="text-[10px] font-semibold text-[#66736A]"> /room/night</span>
                      </div>
                      {roomsCount > 1 && (
                        <div className="text-[11px] font-semibold text-[#66736A]">
                          Total ({roomsCount} rooms): {formatCurrencyINR(totalForRooms)}
                        </div>
                      )}
                    </div>

                    <div className="mt-2">
                      {isSelected ? (
                        <span className="px-3 py-1.5 rounded-xl bg-[#176B52] text-white text-xs font-bold flex items-center gap-1 shadow-xs">
                          <Check className="w-3.5 h-3.5" />
                          Currently Selected
                        </span>
                      ) : (
                        <button
                          type="button"
                          className="px-3 py-1.5 rounded-xl bg-[#202923] hover:bg-[#176B52] text-white text-xs font-bold transition-colors cursor-pointer"
                        >
                          Select Staging Hotel
                        </button>
                      )}
                    </div>
                  </div>
                </div>
              );
            })
          )}
        </div>

        {/* Footer */}
        <div className="px-6 py-4 border-t border-[#DCE5DC] bg-[#FAFAF6] flex justify-end">
          <button
            type="button"
            onClick={onClose}
            className="px-5 py-2 rounded-xl text-xs font-bold text-[#202923] bg-white border border-[#DCE5DC] hover:bg-[#F4F8F3] cursor-pointer"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  );
};
