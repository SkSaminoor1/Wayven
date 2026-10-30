import React from "react";
import { DemoBadge } from "@/components/shared/DemoBadge";
import { Shield, AlertTriangle, Moon, Zap, Info } from "lucide-react";

const RULES = [
  {
    number: "01",
    color: "bg-amber-100 text-amber-900",
    iconColor: "text-amber-700",
    icon: Shield,
    title: "Expressway Two-Wheeler Prohibitions",
    summary:
      "Several National Expressways legally prohibit motorcycles, mopeds, and three-wheelers from their carriageways.",
    details: [
      {
        name: "NE-4 (Delhi–Mumbai Expressway)",
        rule: "Zero tolerance — motorcycles must use NH-48 / NH-52 service roads.",
      },
      {
        name: "Samruddhi Mahamarg (Nagpur–Mumbai)",
        rule: "Two-wheelers and slow vehicles prohibited. Alternate route: NH-53 / SH-27.",
      },
      {
        name: "Bengaluru–Mysuru Expressway",
        rule: "Motorcycles banned. Scenic NH-275 is the recommended alternate.",
      },
      {
        name: "Eastern Peripheral Expressway (KMP)",
        rule: "Two-wheelers and tractors prohibited. Use NH-9 or NH-58.",
      },
    ],
    Wayven:
      "Wayven automatically detects your vehicle category and reroutes motorcycles away from banned expressways, adding accurate distance and time adjustments.",
  },
  {
    number: "02",
    color: "bg-amber-100 text-amber-800",
    iconColor: "text-amber-600",
    icon: Moon,
    title: "Wildlife Sanctuary Night Curfews",
    summary:
      "Several forest corridors enforce night-time road closures to protect wildlife and reduce human-animal conflict.",
    details: [
      {
        name: "Bandipur National Park (NH-766)",
        rule: "Gates close at 9:00 PM and reopen at 6:00 AM. No exceptions.",
      },
      {
        name: "Mudumalai Tiger Reserve",
        rule: "NH-67 closed 9 PM–6 AM. Stage at Gudalur or Masinagudi.",
      },
      {
        name: "Anamalai Tiger Reserve",
        rule: "Core zone closed nightly. Valparai access requires prior permits.",
      },
    ],
    Wayven:
      "Wayven calculates your ETA to each curfew boundary and recommends safe staging towns (e.g., Gundlupet before Bandipur) so you are never caught at a closed gate.",
  },
  {
    number: "03",
    color: "bg-rose-100 text-rose-800",
    iconColor: "text-rose-600",
    icon: AlertTriangle,
    title: "Ghat Section Speed Limits & Fatigue",
    summary:
      "India's mountain ghat roads carry special regulations and require significantly more time than flat highways.",
    details: [
      {
        name: "Western Ghats (NH-66, NH-275, NH-948)",
        rule: "Speed limit: 30–40 km/h on hairpin sections. Fatigue multiplier ×1.8.",
      },
      {
        name: "Himalayan Passes (Rohtang, Zoji La, Khardung La)",
        rule: "Seasonal BRO permits required. Snow closures April–May. Average speed: 18 km/h.",
      },
      {
        name: "Nilgiri Mountain Roads",
        rule: "Steep gradient; buses have right-of-way on single-lane sections.",
      },
    ],
    Wayven:
      "Wayven applies terrain curvature models and ghat speed penalties to produce realistic driving duration estimates — not optimistic GPS speeds.",
  },
  {
    number: "04",
    color: "bg-blue-100 text-blue-800",
    iconColor: "text-blue-600",
    icon: Zap,
    title: "FASTag & Toll Plaza Rules",
    summary:
      "FASTag is mandatory for all four-wheelers in India since 2021. Multiple-entry rules and daily toll caps apply on some corridors.",
    details: [
      {
        name: "National Highways",
        rule: "FASTag lane mandatory. Cash lanes carry 2× fee. Exempt: two-wheelers on most NHs.",
      },
      {
        name: "Samruddhi Mahamarg",
        rule: "FASTag with return validity — re-entry within 24 hours is free on the same tag.",
      },
      {
        name: "Mumbai Coastal Road",
        rule: "Toll structure still evolving; Wayven uses conservative estimate.",
      },
    ],
    Wayven:
      "Wayven calculates per-toll-plaza estimates based on vehicle class and route, with the option to exclude tolls and reroute via toll-free state highways.",
  },
  {
    number: "05",
    color: "bg-emerald-100 text-emerald-800",
    iconColor: "text-emerald-600",
    icon: Info,
    title: "100% Zero-Spend Mock Mode",
    summary:
      "Wayven runs completely without external API keys, paid map services, or live hotel inventory.",
    details: [
      {
        name: "Route Engine",
        rule: "Pre-computed Indian highway polylines with terrain-aware segmentation.",
      },
      {
        name: "Hotel Data",
        rule: "Curated demo inventory — prices and availability are illustrative, not live quotes.",
      },
      {
        name: "Fuel Prices",
        rule: "Regional average petrol/diesel rates baked in; update via .env for local prices.",
      },
    ],
    Wayven:
      "Switch to Google Routes API and a verified hotel provider by setting environment variables. All interfaces are pre-built and ready for live connections.",
  },
];

export default function ExpresswayRulesPage() {
  return (
    <div className="min-h-screen bg-stone-50">
      {/* Hero */}
      <div className="bg-slate-950 border-b border-slate-800 py-10">
        <div className="container mx-auto px-4 max-w-5xl">
          <div className="flex items-center gap-2 mb-2">
            <DemoBadge label="India-First Architecture" className="bg-white/10 text-white/80 border-white/20" />
          </div>
          <h1 className="text-2xl sm:text-3xl font-black text-white">
            Expressway Rules &amp; Highway Architecture
          </h1>
          <p className="text-slate-400 text-sm mt-1 max-w-xl">
            Why generic route engines fail on Indian journeys — and how Wayven handles these realities natively.
          </p>
        </div>
      </div>

      <div className="container mx-auto px-4 max-w-5xl py-10 space-y-6">
        {RULES.map(({ number, color, iconColor, icon: Icon, title, summary, details, Wayven }) => (
          <div
            key={number}
            className="bg-white rounded-2xl border border-stone-200 shadow-sm overflow-hidden"
          >
            <div className="p-5 sm:p-6 space-y-4">
              <div className="flex items-start gap-4">
                <div
                  className={`w-10 h-10 rounded-xl ${color} flex items-center justify-center font-extrabold text-sm shrink-0`}
                >
                  {number}
                </div>
                <div className="space-y-1">
                  <h2 className="font-extrabold text-stone-900 text-base">{title}</h2>
                  <p className="text-stone-500 text-sm">{summary}</p>
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                {details.map(({ name, rule }) => (
                  <div
                    key={name}
                    className="p-3 bg-stone-50 rounded-xl border border-stone-200/80 space-y-1"
                  >
                    <p className="text-xs font-bold text-stone-800">{name}</p>
                    <p className="text-xs text-stone-600 leading-relaxed">{rule}</p>
                  </div>
                ))}
              </div>

              <div className="flex items-start gap-2 p-3 bg-[#E7F0E8] border border-[#DCE5DC] rounded-xl">
                <Icon className={`w-4 h-4 text-[#176B52] shrink-0 mt-0.5`} />
                <p className="text-xs text-[#124E4A] leading-relaxed">
                  <span className="font-bold">How Wayven handles this: </span>
                  {Wayven}
                </p>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

