import type { ReactNode } from "react";

interface Props {
  icon: ReactNode;
  label: string;
  value: string;
  hint?: string;
}

export default function MetricTile({ icon, label, value, hint }: Props) {
  return (
    <div className="bg-gray-50 p-3 rounded-lg border border-gray-200">
      <div className="flex items-center gap-2 text-sm font-medium text-gray-700 mb-1">
        <span aria-hidden="true" className="min-w-4 w-4">
          {icon}
        </span>
        {label}
      </div>
      <div className="text-lg font-semibold text-gray-900">{value}</div>
      {hint && <div className="text-xs text-gray-500">{hint}</div>}
    </div>
  );
}
