"use client";

import { Filter } from "lucide-react";
import type { Priority } from "@/types";

interface PriorityFilterProps {
  value: Priority | undefined;
  onChange: (value: Priority | undefined) => void;
}

const priorities: Array<{ value: Priority | undefined; label: string; color: string }> = [
  { value: undefined, label: "All", color: "bg-gray-100 text-gray-700" },
  { value: "HIGH", label: "High", color: "bg-red-100 text-red-700" },
  { value: "MEDIUM", label: "Medium", color: "bg-yellow-100 text-yellow-700" },
  { value: "LOW", label: "Low", color: "bg-green-100 text-green-700" },
];

export function PriorityFilter({ value, onChange }: PriorityFilterProps) {
  return (
    <div className="flex items-center gap-2">
      <Filter className="h-4 w-4 text-gray-500" />
      <div className="flex rounded-md border border-gray-300">
        {priorities.map((priority) => (
          <button
            key={priority.label}
            onClick={() => onChange(priority.value)}
            className={`px-3 py-1.5 text-sm font-medium transition-colors first:rounded-l-md last:rounded-r-md ${
              value === priority.value
                ? priority.color
                : "text-gray-600 hover:bg-gray-50"
            }`}
          >
            {priority.label}
          </button>
        ))}
      </div>
    </div>
  );
}
