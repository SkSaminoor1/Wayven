import React from "react";
import { MapPin, Flag, Fuel, Coffee, ArrowRight, ShieldCheck, Mountain } from "lucide-react";
import { ItineraryDay, VehicleCategory } from "@/lib/types";
import { formatKm, formatDuration } from "@/lib/utils";

interface SchematicRouteVisualizerProps {
  days: ItineraryDay[];
  originName: string;
  destinationName: string;
  totalDistanceKm: number;
  totalDurationHours: number;
  category: VehicleCategory;
}

export const SchematicRouteVisualizer: React.FC<SchematicRouteVisualizerProps> = ({
  days,
  originName,
  destinationName,
  totalDistanceKm,
  totalDurationHours,
  category,
}) => {
  return (
    <div className="bg-white rounded-2xl border border-[#DCE5DC] p-5 shadow-xs space-y-4">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-3 border-b border-[#DCE5DC] gap-2">
        <div>
          <div className="flex items-center gap-2">
            <h3 className="font-extrabold text-sm sm:text-base text-[#202923] flex items-center gap-1.5">
              <Mountain className="w-4 h-4 text-[#176B52]" />
              <span>Schematic Corridor &amp; Elevation Milestones</span>
            </h3>
            <span className="text-[10px] font-bold uppercase tracking-wider bg-[#E7F0E8] text-[#124E4A] border border-[#DCE5DC] px-2 py-0.5 rounded">
              Zero-Budget Offline Engine
            </span>
          </div>
          <p className="text-xs text-[#66736A] mt-0.5">
            Progressive transit halts, pit-stops and terrain staging without requiring external map services
          </p>
        </div>

        <div className="text-left sm:text-right text-xs">
          <span className="font-extrabold text-[#202923]">{formatKm(totalDistanceKm)}</span>
          <span className="text-stone-400 mx-1.5">&bull;</span>
          <span className="font-medium text-[#66736A]">~{formatDuration(totalDurationHours)}</span>
        </div>
      </div>

      {/* Schematic Linear Progression Bar */}
      <div className="relative pt-2 pb-4 overflow-x-auto">
        <div className="min-w-[620px] space-y-6">
          {/* Milestone Strip */}
          <div className="flex items-center justify-between relative px-2">
            {/* Horizontal Connecting Track */}
            <div className="absolute top-5 left-4 right-4 h-1.5 bg-gradient-to-r from-emerald-600 via-[#176B52] to-[#124E4A] rounded-full z-0 opacity-70" />

            {/* Origin Node */}
            <div className="relative z-10 flex flex-col items-center text-center max-w-[110px]">
              <div className="w-9 h-9 rounded-full bg-[#176B52] text-white flex items-center justify-center font-extrabold text-xs shadow-md border-2 border-white">
                A
              </div>
              <div className="mt-2 text-xs font-bold text-[#202923] line-clamp-1">{originName.split(",")[0]}</div>
              <div className="text-[10px] text-[#176B52] font-semibold">Start Point</div>
            </div>

            {/* Intermediate Staging Days */}
            {days.map((day, idx) => {
              const isLast = idx === days.length - 1;
              if (isLast) return null;

              return (
                <div key={day.day_number} className="relative z-10 flex flex-col items-center text-center max-w-[130px]">
                  <div className="w-9 h-9 rounded-full bg-[#104B3F] text-white flex items-center justify-center font-extrabold text-xs shadow-md border-2 border-white">
                    D{day.day_number}
                  </div>
                  <div className="mt-2 text-xs font-bold text-[#202923] line-clamp-1">{day.end_city}</div>
                  <div className="text-[10px] text-[#176B52] font-semibold">
                    {formatKm(day.distance_km)} &bull; Overnight
                  </div>
                </div>
              );
            })}

            {/* Destination Node */}
            <div className="relative z-10 flex flex-col items-center text-center max-w-[110px]">
              <div className="w-9 h-9 rounded-full bg-[#124E4A] text-white flex items-center justify-center font-extrabold text-xs shadow-md border-2 border-white">
                B
              </div>
              <div className="mt-2 text-xs font-bold text-[#202923] line-clamp-1">{destinationName.split(",")[0]}</div>
              <div className="text-[10px] text-[#124E4A] font-semibold">Arrival Destination</div>
            </div>
          </div>

          {/* Segment Details Cards */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3 pt-2">
            {days.map((day) => (
              <div
                key={day.day_number}
                className="p-3 bg-[#FAFAF6] rounded-xl border border-[#DCE5DC] text-xs space-y-2"
              >
                <div className="flex items-center justify-between font-bold text-[#202923]">
                  <span className="flex items-center gap-1.5">
                    <span className="w-2 h-2 rounded-full bg-[#176B52]" />
                    Day {day.day_number}: {day.start_city} &rarr; {day.end_city}
                  </span>
                  <span className="text-[11px] font-extrabold text-[#176B52]">
                    {formatKm(day.distance_km)} (~{formatDuration(day.duration_hours)})
                  </span>
                </div>

                {/* Pit-stop pills */}
                {day.pit_stops && day.pit_stops.length > 0 && (
                  <div className="flex flex-wrap gap-1.5">
                    {day.pit_stops.map((ps) => (
                      <span
                        key={ps.stop_order}
                        className="inline-flex items-center gap-1 text-[10px] px-2 py-0.5 rounded bg-white border border-[#DCE5DC] text-[#202923]"
                        title={ps.note || ps.name}
                      >
                        {ps.stop_type === "fuel" ? (
                          <Fuel className="w-3 h-3 text-[#8C6D23]" />
                        ) : (
                          <Coffee className="w-3 h-3 text-[#176B52]" />
                        )}
                        <span>{ps.name}</span>
                      </span>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
