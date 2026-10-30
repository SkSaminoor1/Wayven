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
    <div className="bg-white rounded-2xl border border-[#DCE5DC] p-5 shadow-xs space-y-4">
      <div className="flex items-center justify-between pb-3 border-b border-[#DCE5DC]">
        <div>
          <h3 className="font-extrabold text-base text-[#202923] flex items-center gap-2">
            <PackageCheck className="w-5 h-5 text-[#176B52]" />
            <span>Highway &amp; Vehicle Packing Checklist</span>
          </h3>
          <p className="text-xs text-[#66736A] mt-0.5">
            Verified Indian highway gear, tool kit, and paperwork
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {categories.map((cat, catIdx) => (
          <div key={catIdx} className="bg-[#F4F8F3] p-3.5 rounded-xl border border-[#DCE5DC] space-y-2">
            <h4 className="font-bold text-xs uppercase tracking-wider text-[#202923] flex items-center gap-1.5">
              <span className="w-1.5 h-1.5 rounded-full bg-[#176B52]" />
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
                    className="flex items-start gap-2 text-xs text-[#202923] cursor-pointer select-none hover:text-[#176B52] group"
                  >
                    <input
                      type="checkbox"
                      checked={isChecked}
                      onChange={() => {}}
                      className="mt-0.5 rounded text-[#176B52] focus:ring-[#176B52] w-3.5 h-3.5 cursor-pointer accent-[#176B52]"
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
