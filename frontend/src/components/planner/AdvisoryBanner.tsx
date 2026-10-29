import React from "react";
import { AlertCircle, AlertTriangle, Info, ShieldAlert } from "lucide-react";
import { AdvisoryItem } from "@/lib/types";

interface AdvisoryBannerProps {
  advisories: AdvisoryItem[];
}

export const AdvisoryBanner: React.FC<AdvisoryBannerProps> = ({ advisories }) => {
  if (!advisories || advisories.length === 0) return null;

  return (
    <div className="space-y-2.5">
      {advisories.map((adv, idx) => {
        let borderClass = "border-sky-200 bg-sky-50 text-sky-950";
        let icon = <Info className="w-5 h-5 text-sky-600 shrink-0 mt-0.5" />;

        if (adv.severity === "critical") {
          borderClass = "border-red-300 bg-red-50 text-red-950 ring-1 ring-red-400/30";
          icon = <ShieldAlert className="w-5 h-5 text-red-600 shrink-0 mt-0.5" />;
        } else if (adv.severity === "warning") {
          borderClass = "border-amber-300 bg-amber-50 text-amber-950 ring-1 ring-amber-400/30";
          icon = <AlertTriangle className="w-5 h-5 text-amber-600 shrink-0 mt-0.5" />;
        }

        return (
          <div
            key={idx}
            className={`p-3.5 rounded-xl border flex items-start gap-3 text-xs leading-relaxed transition-all shadow-sm ${borderClass}`}
          >
            {icon}
            <div className="space-y-1">
              <div className="font-bold flex items-center gap-2">
                <span>{adv.title}</span>
                <span className="uppercase text-[9px] font-extrabold px-1.5 py-0.2 rounded bg-black/5">
                  {adv.severity}
                </span>
              </div>
              <p className="opacity-90">{adv.message}</p>
              {adv.action_item && (
                <div className="text-[11px] font-semibold mt-1 flex items-center gap-1.5 opacity-95">
                  <span className="underline">Required Action:</span>
                  <span>{adv.action_item}</span>
                </div>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
};

