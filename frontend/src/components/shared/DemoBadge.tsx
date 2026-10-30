import React from "react";

interface DemoBadgeProps {
  label?: string;
  className?: string;
}

export const DemoBadge: React.FC<DemoBadgeProps> = ({
  label = "DEMO DATA • SIMULATION ONLY",
  className = "",
}) => {
  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-[#E7F0E8] text-[#124E4A] border border-[#DCE5DC] tracking-wide uppercase ${className}`}
      title="This data is simulated for route planning and staging demonstration. Real-time rates & bookings require live commercial partner APIs."
    >
      <span className="w-1.5 h-1.5 rounded-full bg-[#176B52] animate-pulse" />
      {label}
    </span>
  );
};
