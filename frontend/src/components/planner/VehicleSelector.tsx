import React from "react";
import { Bike, Car, AlertTriangle, Fuel, Gauge, Zap } from "lucide-react";
import { VehicleCategory, VehicleSubtype, FuelType, VehicleProfile } from "@/lib/types";

interface VehicleSelectorProps {
  value: VehicleProfile;
  onChange: (profile: VehicleProfile) => void;
}

export const VehicleSelector: React.FC<VehicleSelectorProps> = ({ value, onChange }) => {
  const handleCategoryChange = (category: VehicleCategory) => {
    if (category === "motorcycle") {
      onChange({
        category,
        subtype: "adventure",
        fuel_type: "petrol",
        mileage_kmpl: 32.0,
        tank_range_km: 340.0,
        ground_clearance_mm: 210,
      });
    } else {
      onChange({
        category,
        subtype: "suv",
        fuel_type: "diesel",
        mileage_kmpl: 16.0,
        tank_range_km: 550.0,
        ground_clearance_mm: 200,
      });
    }
  };

  const handleSubtypeChange = (subtype: VehicleSubtype) => {
    let mileage = value.mileage_kmpl;
    let range = value.tank_range_km;
    let fuel = value.fuel_type;

    if (subtype === "car_ev") {
      fuel = "ev";
      mileage = 6.5; // km per kWh
      range = 350.0;
    } else if (subtype === "suv") {
      mileage = 15.0;
      range = 550.0;
    } else if (subtype === "adventure") {
      mileage = 30.0;
      range = 380.0;
    } else if (subtype === "cruiser") {
      mileage = 34.0;
      range = 350.0;
    } else if (subtype === "commuter") {
      mileage = 55.0;
      range = 450.0;
    }

    onChange({
      ...value,
      subtype,
      fuel_type: fuel,
      mileage_kmpl: mileage,
      tank_range_km: range,
    });
  };

  return (
    <div className="space-y-4">
      {/* Category Toggle */}
      <div className="grid grid-cols-2 gap-3 p-1 bg-stone-100 rounded-xl border border-[#DCE5DC]">
        <button
          type="button"
          onClick={() => handleCategoryChange("car")}
          className={`flex items-center justify-center gap-2.5 py-3 rounded-lg font-semibold text-sm transition-all cursor-pointer ${
            value.category === "car"
              ? "bg-white text-[#202923] shadow-sm border border-[#DCE5DC]"
              : "text-[#66736A] hover:text-[#202923]"
          }`}
        >
          <Car className="w-5 h-5 text-[#176B52]" />
          <span>Four Wheeler (Car / SUV)</span>
        </button>

        <button
          type="button"
          onClick={() => handleCategoryChange("motorcycle")}
          className={`flex items-center justify-center gap-2.5 py-3 rounded-lg font-semibold text-sm transition-all cursor-pointer ${
            value.category === "motorcycle"
              ? "bg-white text-[#202923] shadow-sm border border-[#DCE5DC]"
              : "text-[#66736A] hover:text-[#202923]"
          }`}
        >
          <Bike className="w-5 h-5 text-[#176B52]" />
          <span>Two Wheeler (Motorcycle)</span>
        </button>
      </div>

      {/* Motorcycle Expressway Warning Pill */}
      {value.category === "motorcycle" && (
        <div className="p-3 bg-amber-50 rounded-lg border border-amber-200 flex items-start gap-2.5 text-xs text-amber-900">
          <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
          <div>
            <span className="font-bold">Indian Expressway Restrictions Enabled:</span> Routes will
            automatically divert away from 2-wheeler prohibited access roads (NE-4 Delhi-Mumbai,
            Samruddhi, Bengaluru-Mysuru Expressway, Mumbai-Pune Expressway) onto NH/SH routes.
          </div>
        </div>
      )}

      {/* Subtype Selector */}
      <div>
        <label className="block text-xs font-bold text-[#202923] uppercase tracking-wider mb-2">
          Vehicle Profile &amp; Class
        </label>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
          {value.category === "car" ? (
            <>
              <button
                type="button"
                onClick={() => handleSubtypeChange("suv")}
                className={`p-2.5 rounded-lg border text-left text-xs transition-all cursor-pointer ${
                  value.subtype === "suv"
                    ? "border-[#176B52] bg-[#E7F0E8] font-bold text-[#104B3F]"
                    : "border-[#DCE5DC] hover:border-stone-400 bg-white text-[#202923]"
                }`}
              >
                <div className="font-semibold">SUV / Crossover</div>
                <div className="text-[10px] text-[#66736A]">High ground clearance for rough patches</div>
              </button>

              <button
                type="button"
                onClick={() => handleSubtypeChange("sedan")}
                className={`p-2.5 rounded-lg border text-left text-xs transition-all cursor-pointer ${
                  value.subtype === "sedan"
                    ? "border-[#176B52] bg-[#E7F0E8] font-bold text-[#104B3F]"
                    : "border-[#DCE5DC] hover:border-stone-400 bg-white text-[#202923]"
                }`}
              >
                <div className="font-semibold">Sedan</div>
                <div className="text-[10px] text-[#66736A]">Cruising highway comfort &amp; boot space</div>
              </button>

              <button
                type="button"
                onClick={() => handleSubtypeChange("hatchback")}
                className={`p-2.5 rounded-lg border text-left text-xs transition-all cursor-pointer ${
                  value.subtype === "hatchback"
                    ? "border-[#176B52] bg-[#E7F0E8] font-bold text-[#104B3F]"
                    : "border-[#DCE5DC] hover:border-stone-400 bg-white text-[#202923]"
                }`}
              >
                <div className="font-semibold">Hatchback</div>
                <div className="text-[10px] text-[#66736A]">Compact, nimble through hill towns</div>
              </button>

              <button
                type="button"
                onClick={() => handleSubtypeChange("car_ev")}
                className={`p-2.5 rounded-lg border text-left text-xs transition-all cursor-pointer ${
                  value.subtype === "car_ev"
                    ? "border-[#176B52] bg-[#E7F0E8] font-bold text-[#104B3F]"
                    : "border-[#DCE5DC] hover:border-stone-400 bg-white text-[#202923]"
                }`}
              >
                <div className="font-semibold flex items-center gap-1">
                  <span>Electric (EV)</span>
                  <Zap className="w-3 h-3 text-[#176B52]" />
                </div>
                <div className="text-[10px] text-[#66736A]">Prioritize fast-chargers at food courts</div>
              </button>
            </>
          ) : (
            <>
              <button
                type="button"
                onClick={() => handleSubtypeChange("adventure")}
                className={`p-2.5 rounded-lg border text-left text-xs transition-all cursor-pointer ${
                  value.subtype === "adventure"
                    ? "border-[#176B52] bg-[#E7F0E8] font-bold text-[#104B3F]"
                    : "border-[#DCE5DC] hover:border-stone-400 bg-white text-[#202923]"
                }`}
              >
                <div className="font-semibold">Adventure (ADV)</div>
                <div className="text-[10px] text-[#66736A]">Long suspension, luggage panniers</div>
              </button>

              <button
                type="button"
                onClick={() => handleSubtypeChange("cruiser")}
                className={`p-2.5 rounded-lg border text-left text-xs transition-all cursor-pointer ${
                  value.subtype === "cruiser"
                    ? "border-[#176B52] bg-[#E7F0E8] font-bold text-[#104B3F]"
                    : "border-[#DCE5DC] hover:border-stone-400 bg-white text-[#202923]"
                }`}
              >
                <div className="font-semibold">Cruiser</div>
                <div className="text-[10px] text-[#66736A]">Relaxed ergonomics for NH corridors</div>
              </button>

              <button
                type="button"
                onClick={() => handleSubtypeChange("sport_tourer")}
                className={`p-2.5 rounded-lg border text-left text-xs transition-all cursor-pointer ${
                  value.subtype === "sport_tourer"
                    ? "border-[#176B52] bg-[#E7F0E8] font-bold text-[#104B3F]"
                    : "border-[#DCE5DC] hover:border-stone-400 bg-white text-[#202923]"
                }`}
              >
                <div className="font-semibold">Sport Tourer</div>
                <div className="text-[10px] text-[#66736A]">Aerodynamic fairing for windy stretches</div>
              </button>

              <button
                type="button"
                onClick={() => handleSubtypeChange("commuter")}
                className={`p-2.5 rounded-lg border text-left text-xs transition-all cursor-pointer ${
                  value.subtype === "commuter"
                    ? "border-[#176B52] bg-[#E7F0E8] font-bold text-[#104B3F]"
                    : "border-[#DCE5DC] hover:border-stone-400 bg-white text-[#202923]"
                }`}
              >
                <div className="font-semibold">Commuter (125-160cc)</div>
                <div className="text-[10px] text-[#66736A]">High mileage, lower saddle distance</div>
              </button>
            </>
          )}
        </div>
      </div>

      {/* Fuel Economy & Tank Range Inputs */}
      <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 p-3 bg-[#F4F8F3] rounded-xl border border-[#DCE5DC] text-xs">
        <div>
          <label className="text-[#202923] block mb-1 font-medium flex items-center gap-1">
            <Fuel className="w-3.5 h-3.5 text-[#176B52]" />
            <span>Fuel Type</span>
          </label>
          <select
            value={value.fuel_type}
            onChange={(e) => onChange({ ...value, fuel_type: e.target.value as FuelType })}
            className="w-full bg-white border border-[#DCE5DC] rounded-md p-1.5 text-[#202923] font-medium focus:ring-1 focus:ring-[#176B52] outline-none"
          >
            <option value="petrol">Petrol (₹104.5/L)</option>
            <option value="diesel">Diesel (₹92.5/L)</option>
            <option value="ev">Electric EV (₹18/kWh)</option>
          </select>
        </div>

        <div>
          <label className="text-[#202923] block mb-1 font-medium flex items-center gap-1">
            <Gauge className="w-3.5 h-3.5 text-[#176B52]" />
            <span>Avg Economy ({value.fuel_type === "ev" ? "km/kWh" : "km/L"})</span>
          </label>
          <input
            type="number"
            min="4"
            max="80"
            step="0.5"
            value={value.mileage_kmpl}
            onChange={(e) => onChange({ ...value, mileage_kmpl: parseFloat(e.target.value) || 15.0 })}
            className="w-full bg-white border border-[#DCE5DC] rounded-md p-1.5 text-[#202923] font-medium focus:ring-1 focus:ring-[#176B52] outline-none"
          />
        </div>

        <div className="col-span-2 sm:col-span-1">
          <label className="text-[#202923] block mb-1 font-medium">Safe Tank Range (km)</label>
          <input
            type="number"
            min="100"
            max="1200"
            step="10"
            value={value.tank_range_km}
            onChange={(e) => onChange({ ...value, tank_range_km: parseFloat(e.target.value) || 300.0 })}
            className="w-full bg-white border border-[#DCE5DC] rounded-md p-1.5 text-[#202923] font-medium focus:ring-1 focus:ring-[#176B52] outline-none"
          />
        </div>
      </div>
    </div>
  );
};
