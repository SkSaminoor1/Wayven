import React from "react";
import Link from "next/link";

interface WayvenLogoProps {
  variant?: "compact" | "full" | "icon";
  className?: string;
  iconSize?: number;
  textColor?: string;
  showLink?: boolean;
}

export const WayvenEmblem: React.FC<{ size?: number; className?: string }> = ({
  size = 40,
  className = "",
}) => {
  return (
    <svg
      width={size}
      height={size * (340 / 480)}
      viewBox="0 0 480 340"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={`shrink-0 ${className}`}
      aria-label="Wayven Brand Emblem"
    >
      <defs>
        {/* Golden Sun Gradient */}
        <linearGradient id="wayvenSunGrad" x1="0%" y1="100%" x2="0%" y2="0%">
          <stop offset="0%" stopColor="#FFF1B8" />
          <stop offset="40%" stopColor="#F5D061" />
          <stop offset="100%" stopColor="#E2A63B" />
        </linearGradient>

        {/* Soft Distant Mountains Gradient */}
        <linearGradient id="wayvenDistantPeak" x1="0%" y1="0%" x2="0%" y2="100%">
          <stop offset="0%" stopColor="#87A9A3" />
          <stop offset="100%" stopColor="#5E8B83" />
        </linearGradient>

        {/* Left Wing Gradient */}
        <linearGradient id="wayvenLeftWingGrad" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="#124E4A" />
          <stop offset="45%" stopColor="#176B52" />
          <stop offset="100%" stopColor="#2A8B70" />
        </linearGradient>

        {/* Inner Left Contour */}
        <linearGradient id="wayvenInnerLeft" x1="0%" y1="100%" x2="100%" y2="0%">
          <stop offset="0%" stopColor="#0D3834" />
          <stop offset="60%" stopColor="#176B52" />
          <stop offset="100%" stopColor="#4E9E88" />
        </linearGradient>

        {/* Right Wing Gradient */}
        <linearGradient id="wayvenRightWingGrad" x1="100%" y1="0%" x2="0%" y2="100%">
          <stop offset="0%" stopColor="#E8C56A" />
          <stop offset="25%" stopColor="#98B880" />
          <stop offset="60%" stopColor="#176B52" />
          <stop offset="100%" stopColor="#104B3F" />
        </linearGradient>

        {/* Highway Winding Gradient */}
        <linearGradient id="wayvenRoadGrad" x1="50%" y1="0%" x2="50%" y2="100%">
          <stop offset="0%" stopColor="#FFF9EB" stopOpacity="0.95" />
          <stop offset="60%" stopColor="#FAF7EE" />
          <stop offset="100%" stopColor="#FFFFFF" />
        </linearGradient>

        {/* Road Border Shadow */}
        <filter id="roadShadow" x="-10%" y="-10%" width="120%" height="120%">
          <feDropShadow dx="0" dy="2" stdDeviation="3" floodColor="#0D3834" floodOpacity="0.18" />
        </filter>
      </defs>

      {/* 1. Golden Sun in the Center */}
      <circle cx="240" cy="140" r="56" fill="url(#wayvenSunGrad)" />

      {/* 2. Distant mountain peaks behind the road */}
      <path
        d="M 188 155 Q 212 135 240 148 Q 268 135 292 155 L 292 185 L 188 185 Z"
        fill="url(#wayvenDistantPeak)"
        opacity="0.85"
      />

      {/* 3. Left Landscape Wing (Stylized 'W' left half) */}
      <path
        d="M 90 75
           C 115 72, 145 92, 172 135
           C 192 168, 208 215, 235 235
           C 220 236, 198 220, 182 188
           C 165 155, 142 125, 120 110
           C 105 100, 95 95, 90 75 Z"
        fill="url(#wayvenInnerLeft)"
      />
      <path
        d="M 90 75
           C 120 75, 150 110, 178 165
           C 202 210, 222 238, 245 240
           C 220 248, 185 220, 155 180
           C 125 140, 100 110, 90 75 Z"
        fill="url(#wayvenLeftWingGrad)"
      />
      {/* Smooth outer left crest */}
      <path
        d="M 90 75
           C 130 85, 160 135, 185 185
           C 210 235, 225 250, 242 245
           C 215 250, 175 225, 142 175
           C 112 128, 95 95, 90 75 Z"
        fill="#124E4A"
        opacity="0.9"
      />

      {/* 4. Right Landscape Wing with Sunlit Tip (Stylized 'W' right half) */}
      <path
        d="M 390 75
           C 365 72, 335 92, 308 135
           C 288 168, 272 215, 245 235
           C 260 236, 282 220, 298 188
           C 315 155, 338 125, 360 110
           C 375 100, 385 95, 390 75 Z"
        fill="url(#wayvenRightWingGrad)"
      />
      <path
        d="M 390 75
           C 360 75, 330 110, 302 165
           C 278 210, 258 238, 235 240
           C 260 248, 295 220, 325 180
           C 355 140, 380 110, 390 75 Z"
        fill="url(#wayvenRightWingGrad)"
      />

      {/* 5. Center Winding White Road toward the Sun */}
      <path
        d="M 240 148
           C 236 156, 230 162, 226 168
           C 218 178, 218 186, 226 195
           C 234 205, 246 215, 246 228
           C 246 248, 228 268, 215 285
           C 235 285, 260 265, 268 235
           C 274 212, 260 198, 252 188
           C 244 178, 244 172, 248 165
           C 250 160, 246 154, 240 148 Z"
        fill="url(#wayvenRoadGrad)"
        filter="url(#roadShadow)"
      />
    </svg>
  );
};

export const WayvenLogo: React.FC<WayvenLogoProps> = ({
  variant = "compact",
  className = "",
  iconSize = 36,
  textColor = "text-[#124E4A]",
  showLink = true,
}) => {
  const content = (
    <div className={`flex items-center gap-2.5 ${className}`}>
      {/* Stylized Nature 'W' Emblem */}
      <WayvenEmblem size={iconSize} className="hover:scale-105 transition-transform duration-200" />

      {/* Typography */}
      {variant !== "icon" && (
        <div className="flex flex-col justify-center">
          <div className="flex items-center">
            <span
              className={`font-semibold tracking-[-0.03em] leading-none ${textColor}`}
              style={{
                fontFamily: "system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
                fontSize: iconSize >= 36 ? "1.55rem" : "1.25rem",
                fontWeight: 700,
                letterSpacing: "-0.03em",
              }}
            >
              Way<span className="text-[#176B52]">ven</span>
            </span>
          </div>

          {variant === "full" && (
            <span
              className="text-[10.5px] tracking-widest uppercase font-medium text-[#66736A] mt-0.5"
              style={{ letterSpacing: "0.14em" }}
            >
              Find your own way.
            </span>
          )}
        </div>
      )}
    </div>
  );

  if (showLink) {
    return (
      <Link href="/" className="inline-flex items-center group">
        {content}
      </Link>
    );
  }

  return content;
};

