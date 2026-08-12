import React from "react";
import StatCard from "@/components/common/StatCard";
import { MOCK_METRICS } from "@/constants/mockData";

export default function MetricsGrid() {
  return (
    <div className="grid grid-cols-2 sm:grid-cols-3 xl:grid-cols-5 gap-5 mb-6">
      {MOCK_METRICS.map((metric) => (
        <StatCard key={metric.id} data={metric} />
      ))}
    </div>
  );
}
