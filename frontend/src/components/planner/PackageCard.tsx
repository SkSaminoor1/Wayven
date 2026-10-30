import React from "react";
import { TripPackage, PackageTier } from "@/lib/types";
import { formatCurrencyINR, formatKm, formatDuration } from "@/lib/utils";
import {
  Sparkles,
  Shield,
  Compass,
  ArrowRight,
  Route,
  Clock,
  BedDouble,
  CheckCircle2,
  Check,
  Palmtree,
  Zap,
} from "lucide-react";

interface PackageCardProps {
  pkg: TripPackage;
  isSelected: boolean;
  onSelect: (pkg: TripPackage) => void;
  onViewDetails: (pkg: TripPackage) => void;
}

const TIER_METADATA: Record<
  PackageTier,
  { label: string; badgeBg: string; badgeBorder: string; icon: any }
> = {
  budget: {
    label: "Budget Tier",
    badgeBg: "bg-emerald-50 text-emerald-800",
    badgeBorder: "border-emerald-200",
    icon: Shield,
  },
  balanced: {
    label: "Balanced (Recommended)",
    badgeBg: "bg-[#E7F0E8] text-[#124E4A]",
    badgeBorder: "border-[#DCE5DC]",
    icon: Sparkles,
  },
  comfort: {
    label: "Comfort & Resort",
    badgeBg: "bg-purple-50 text-purple-800",
    badgeBorder: "border-purple-200",
    icon: BedDouble,
  },
  scenic: {
    label: "Scenic Byways",
    badgeBg: "bg-[#FAF7EE] text-[#8C6D23]",
    badgeBorder: "border-[#E8C56A]/40",
    icon: Palmtree,
  },
  flexible: {
    label: "Flexible & Leisure",
    badgeBg: "bg-blue-50 text-blue-800",
    badgeBorder: "border-blue-200",
    icon: Zap,
  },
};

export const PackageCard: React.FC<PackageCardProps> = ({
  pkg,
  isSelected,
  onSelect,
  onViewDetails,
}) => {
  const meta = TIER_METADATA[pkg.package_tier] || TIER_METADATA.balanced;
  const TierIcon = meta.icon;

  return (
    <div
      onClick={() => onSelect(pkg)}
      className={`relative rounded-3xl p-5 sm:p-6 transition-all cursor-pointer border-2 bg-white flex flex-col justify-between space-y-4 shadow-sm hover:shadow-md ${
        isSelected
          ? "border-[#176B52] ring-2 ring-[#176B52]/20 shadow-[#176B52]/10"
          : "border-stone-200 hover:border-stone-300"
      }`}
    >
      {/* Top Header Badge */}
      <div className="flex items-start justify-between gap-2">
        <span
          className={`px-3 py-1 rounded-full text-[11px] font-bold border flex items-center gap-1.5 ${meta.badgeBg} ${meta.badgeBorder}`}
        >
          <TierIcon className="w-3.5 h-3.5" />
          {meta.label}
        </span>

        {isSelected ? (
          <span className="flex items-center gap-1 text-[11px] font-bold text-[#176B52] bg-[#E7F0E8] px-2.5 py-1 rounded-full border border-[#DCE5DC]">
            <CheckCircle2 className="w-3.5 h-3.5" />
            Selected
          </span>
        ) : (
          <span className="text-[11px] font-medium text-stone-400">Click to select</span>
        )}
      </div>

      {/* Title & Tagline */}
      <div className="space-y-1">
        <h3 className="text-lg font-black text-[#202923]">{pkg.title}</h3>
        <p className="text-xs font-medium text-[#66736A] leading-relaxed">{pkg.tagline}</p>
      </div>

      {/* Pricing Strip */}
      <div className="p-3.5 rounded-2xl bg-[#F4F8F3] border border-[#DCE5DC] flex items-center justify-between">
        <div>
          <span className="text-[10px] font-bold uppercase tracking-wider text-stone-400 block">
            Estimated Total (INR)
          </span>
          <span className="text-xl sm:text-2xl font-black text-[#202923]">
            {formatCurrencyINR(pkg.cost_breakdown.total_inr)}
          </span>
        </div>
        <div className="text-right">
          <span className="text-[10px] font-bold uppercase tracking-wider text-stone-400 block">
            Per Traveler
          </span>
          <span className="text-sm font-extrabold text-[#176B52]">
            {formatCurrencyINR(pkg.cost_breakdown.cost_per_person_inr)}
          </span>
        </div>
      </div>

      {/* Metrics Row */}
      <div className="grid grid-cols-3 gap-2 text-center text-xs">
        <div className="p-2 rounded-xl bg-stone-100/70 border border-stone-200/50">
          <span className="text-[10px] text-stone-400 block font-semibold">DURATION</span>
          <span className="font-extrabold text-stone-800">
            {pkg.total_days} {pkg.total_days > 1 ? "Days" : "Day"}
          </span>
        </div>
        <div className="p-2 rounded-xl bg-stone-100/70 border border-stone-200/50">
          <span className="text-[10px] text-stone-400 block font-semibold">DISTANCE</span>
          <span className="font-extrabold text-stone-800">{formatKm(pkg.total_distance_km)}</span>
        </div>
        <div className="p-2 rounded-xl bg-stone-100/70 border border-stone-200/50">
          <span className="text-[10px] text-stone-400 block font-semibold">OVERNIGHTS</span>
          <span className="font-extrabold text-stone-800">{pkg.overnight_stays_count} Stays</span>
        </div>
      </div>

      {/* Cost Distribution Miniature */}
      <div className="space-y-1 text-[11px] text-[#66736A] pt-1 border-t border-stone-100">
        <div className="flex justify-between">
          <span>Staging Hotels:</span>
          <span className="font-bold text-[#202923]">
            {formatCurrencyINR(pkg.cost_breakdown.hotel_inr)}
          </span>
        </div>
        <div className="flex justify-between">
          <span>Fuel & Tolls:</span>
          <span className="font-bold text-[#202923]">
            {formatCurrencyINR(pkg.cost_breakdown.fuel_inr + pkg.cost_breakdown.tolls_inr)}
          </span>
        </div>
        <div className="flex justify-between">
          <span>Food & Dhaba:</span>
          <span className="font-bold text-[#202923]">
            {formatCurrencyINR(pkg.cost_breakdown.food_misc_inr)}
          </span>
        </div>
      </div>

      {/* Feature Bullet Points */}
      {pkg.highlights && pkg.highlights.length > 0 && (
        <ul className="space-y-1 text-xs text-[#66736A]">
          {pkg.highlights.map((h, i) => (
            <li key={i} className="flex items-center gap-1.5">
              <Check className="w-3.5 h-3.5 text-[#176B52] shrink-0" />
              <span>{h}</span>
            </li>
          ))}
        </ul>
      )}

      {/* Action Button */}
      <div className="pt-2">
        <button
          type="button"
          onClick={(e) => {
            e.stopPropagation();
            onViewDetails(pkg);
          }}
          className={`w-full py-2.5 px-4 rounded-xl text-xs font-extrabold flex items-center justify-center gap-2 transition-all cursor-pointer ${
            isSelected
              ? "bg-[#176B52] hover:bg-[#104B3F] text-white shadow-md shadow-[#176B52]/20"
              : "bg-stone-100 hover:bg-stone-200 text-[#202923] border border-[#DCE5DC]"
          }`}
        >
          <span>View Package Details</span>
          <ArrowRight className="w-3.5 h-3.5" />
        </button>
      </div>
    </div>
  );
};
