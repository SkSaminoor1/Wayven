import React, { useState } from "react";
import { CheckSquare, ChevronDown, ChevronUp, PackageCheck } from "lucide-react";
import { ChecklistCategory } from "@/lib/types";

interface ChecklistDrawerProps {
  categories: ChecklistCategory[];
}

export const ChecklistDrawer: React.FC<ChecklistDrawerProps> = ({ categories }) => {
  const [checkedItems, setCheckedItems] = useState<Record<string, boolean>>({});

  const toggleItem = (key: string) => {
    setCheckedItems((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  if (!categories || categories.length === 0) return null;

  return (
    <div className="bg-white rounded-2xl border border-stone-200 p-5 shadow-sm space-y-4">
      <div className="flex items-center justify-between pb-3 border-b border-stone-100">
        <div>
          <h3 className="font-extrabold text-base text-stone-900 flex items-center gap-2">
            <PackageCheck className="w-5 h-5 text-orange-600" />
            <span>Highway & Vehicle Packing Checklist</span>
          </h3>
          <p className="text-xs text-stone-500 mt-0.5">
            Verified Indian highway gear, tool kit, and paperwork
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {categories.map((cat, catIdx) => (
          <div key={catIdx} className="bg-stone-50 p-3.5 rounded-xl border border-stone-200/80 space-y-2">
            <h4 className="font-bold text-xs uppercase tracking-wider text-stone-800 flex items-center gap-1.5">
              <span className="w-1.5 h-1.5 rounded-full bg-orange-600" />
              <span>{cat.category_name}</span>
            </h4>
            <div className="space-y-1.5">
              {cat.items.map((item, itemIdx) => {
                const key = `${catIdx}-${itemIdx}`;
                const isChecked = !!checkedItems[key];
                return (
                  <label
                    key={itemIdx}
                    onClick={() => toggleItem(key)}
                    className="flex items-start gap-2 text-xs text-stone-700 cursor-pointer select-none hover:text-stone-900 group"
                  >
                    <input
                      type="checkbox"
                      checked={isChecked}
                      onChange={() => {}}
                      className="mt-0.5 rounded text-orange-600 focus:ring-orange-500 w-3.5 h-3.5 cursor-pointer"
                    />
                    <span className={isChecked ? "line-through text-stone-400" : ""}>
                      {item}
                    </span>
                  </label>
                );
              })}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

