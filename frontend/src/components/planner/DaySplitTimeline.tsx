import React from "react";
import { Calendar, Clock, MapPin, Fuel, Utensils, Flag, Building } from "lucide-react";
import { ItineraryDay, VehicleCategory, HotelStay } from "@/lib/types";
import { formatKm, formatDuration } from "@/lib/utils";
import { HotelCard } from "./HotelCard";

interface DaySplitTimelineProps {
  days: ItineraryDay[];
  category: VehicleCategory;
  onSelectHotel?: (dayNumber: number, hotel: HotelStay) => void;
  onOpenCustomizer?: (dayNumber: number) => void;
}

export const DaySplitTimeline: React.FC<DaySplitTimelineProps> = ({
  days,
  category,
  onSelectHotel,
  onOpenCustomizer,
}) => {
  return (
    <div className="space-y-6">
      {days.map((day) => {
        return (
          <div
            key={day.day_number}
            className="bg-white rounded-2xl border border-[#DCE5DC] p-4 sm:p-6 space-y-4 shadow-xs"
          >
            {/* Header */}
            <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-3 border-b border-[#DCE5DC] gap-2">
              <div className="flex items-center gap-3">
                <div className="w-9 h-9 rounded-xl bg-[#176B52] text-white font-extrabold flex items-center justify-center text-sm shadow-sm">
                  D{day.day_number}
                </div>
                <div>
                  <h3 className="font-extrabold text-base text-[#202923]">
                    {day.start_city} &rarr; {day.end_city}
                  </h3>
                  <div className="text-xs text-[#66736A] flex items-center gap-2 mt-0.5">
                    {day.date && (
                      <span className="flex items-center gap-1 font-medium">
                        <Calendar className="w-3 h-3 text-[#176B52]" />
                        {day.date}
                      </span>
                    )}
                  </div>
                </div>
              </div>

              <div className="flex items-center gap-3 self-start sm:self-auto text-xs font-semibold">
                <span className="px-2.5 py-1 bg-[#F4F8F3] border border-[#DCE5DC] rounded-md text-[#202923] flex items-center gap-1">
                  <MapPin className="w-3.5 h-3.5 text-[#176B52]" />
                  {formatKm(day.distance_km)}
                </span>
                <span className="px-2.5 py-1 bg-[#F4F8F3] border border-[#DCE5DC] rounded-md text-[#202923] flex items-center gap-1">
                  <Clock className="w-3.5 h-3.5 text-[#176B52]" />
                  ~{formatDuration(day.duration_hours)}
                </span>
              </div>
            </div>

            {/* Pit-Stops Timeline */}
            {day.pit_stops && day.pit_stops.length > 0 && (
              <div className="space-y-2">
                <div className="text-[11px] font-bold uppercase tracking-wider text-[#66736A]">
                  Recommended Highway Pit-Stops
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                  {day.pit_stops.map((stop) => {
                    const isFuel = stop.stop_type === "fuel";
                    return (
                      <div
                        key={stop.stop_order}
                        className="bg-[#FAFAF6] p-3 rounded-xl border border-[#DCE5DC] flex items-start gap-3 shadow-2xs"
                      >
                        <div
                          className={`w-7 h-7 rounded-lg flex items-center justify-center shrink-0 mt-0.5 ${
                            isFuel ? "bg-[#FAF7EE] text-[#8C6D23]" : "bg-[#E7F0E8] text-[#124E4A]"
                          }`}
                        >
                          {isFuel ? <Fuel className="w-4 h-4 text-[#8C6D23]" /> : <Utensils className="w-4 h-4 text-[#176B52]" />}
                        </div>
                        <div className="text-xs space-y-0.5">
                          <div className="font-bold text-[#202923] flex items-center gap-1.5">
                            <span>{stop.name}</span>
                            <span className="text-[10px] text-[#66736A] font-normal">
                              (+{Math.round(stop.stop_after_km)} km)
                            </span>
                          </div>
                          {stop.note && (
                            <p className="text-[11px] text-[#66736A]">{stop.note}</p>
                          )}
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}

            {/* Overnight Staging Stay */}
            {day.overnight_stay ? (
              <div className="space-y-3 pt-2">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                  <div className="text-[11px] font-bold uppercase tracking-wider text-[#66736A] flex items-center gap-1.5">
                    <Flag className="w-3.5 h-3.5 text-[#176B52]" />
                    <span>Selected Staging Night Accommodation</span>
                  </div>
                  {onOpenCustomizer && (
                    <button
                      type="button"
                      onClick={() => onOpenCustomizer(day.day_number)}
                      className="px-3 py-1 rounded-lg text-xs font-bold text-[#176B52] bg-[#E7F0E8] hover:bg-[#DCE5DC] border border-[#DCE5DC] transition-colors flex items-center gap-1.5 self-start sm:self-auto cursor-pointer"
                    >
                      <Building className="w-3.5 h-3.5" />
                      <span>Change Hotel / Browse Nearby</span>
                    </button>
                  )}
                </div>

                {/* Primary Selected Stay */}
                <HotelCard hotel={day.overnight_stay} isSelected={true} />

                {/* Alternative Hotel Options for this stopover town */}
                {day.available_hotel_options && day.available_hotel_options.length > 1 && (
                  <div className="space-y-2 pt-2 border-t border-[#DCE5DC]/80">
                    <div className="text-[11px] font-bold text-[#202923] flex items-center gap-1.5">
                      <Building className="w-3.5 h-3.5 text-[#66736A]" />
                      <span>Switch Staging Hotel in {day.end_city} (Budget / Midscale / Premium):</span>
                    </div>

                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                      {day.available_hotel_options.map((opt) => {
                        const isCurrent = day.overnight_stay?.id === opt.id;
                        return (
                          <HotelCard
                            key={opt.id}
                            hotel={opt}
                            isSelected={isCurrent}
                            compact={true}
                            onSelect={(selected) => onSelectHotel && onSelectHotel(day.day_number, selected)}
                          />
                        );
                      })}
                    </div>
                  </div>
                )}
              </div>
            ) : (
              <div className="p-3 bg-[#E7F0E8] border border-[#DCE5DC] rounded-xl flex items-center gap-2 text-xs font-semibold text-[#124E4A]">
                <Flag className="w-4 h-4 text-[#176B52]" />
                <span>Destination reached! Journey concludes at {day.end_city}.</span>
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
};
