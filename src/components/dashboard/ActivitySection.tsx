"use client";

import React, { useState } from "react";
import { Select } from "antd";
import ActivityItem from "@/components/common/ActivityItem";
import { ErrorState, SkeletonBlock } from "@/components/common/QueryStateView";
import { useGetDashboardActivitiesQuery } from "@/redux/features/dashboard/dashboardApi";
import { getApiErrorMessage } from "@/utils/apiError";
import type { ActivityData } from "@/types";
import type { ActivityMetric, ActivityPeriod, DashboardActivities } from "@/types/admin";

const PERIOD_OPTIONS: { value: ActivityPeriod; label: string }[] = [
  { value: "today", label: "Today" },
  { value: "yesterday", label: "Yesterday" },
  { value: "last_7_days", label: "Last 7 Days" },
  { value: "last_30_days", label: "Last 30 Days" },
  { value: "this_month", label: "This Month" },
];

const ROWS: ReadonlyArray<{
  key: keyof Pick<DashboardActivities, "users_joined" | "new_verifications" | "new_help_and_support">;
  title: string;
  iconType: ActivityData["iconType"];
}> = [
  { key: "users_joined", title: "Users Joined", iconType: "users" },
  { key: "new_verifications", title: "New Verifications", iconType: "verification" },
  { key: "new_help_and_support", title: "New Help & Support", iconType: "support" },
];

function toActivityData(
  id: string,
  title: string,
  iconType: ActivityData["iconType"],
  metric: ActivityMetric | undefined
): ActivityData {
  const change = metric?.percentage_change ?? 0;
  return {
    id,
    title,
    iconType,
    count: String(metric?.count ?? 0),
    percentage: `${Math.abs(Math.round(change))}%`,
    isHigher: change > 0 || metric?.trend?.toLowerCase() === "up",
    isFlat: change === 0 && metric?.trend?.toLowerCase() !== "up" && metric?.trend?.toLowerCase() !== "down",
    comparisonText: metric?.comparison_text,
  };
}

export default function ActivitySection() {
  const [period, setPeriod] = useState<ActivityPeriod>("today");
  const { data, isFetching, isError, error, refetch } = useGetDashboardActivitiesQuery(period);

  const periodLabel = PERIOD_OPTIONS.find((option) => option.value === period)?.label ?? "Today";

  return (
    <div className="bg-dark-card border border-dark-borderLight rounded-2xl p-5 mb-6  shadow-none">
      <div className="flex items-center justify-between pb-4 border-b border-dark-border/40 mb-4">
        <h3 className="text-base font-bold text-white tracking-wide">
          Showing Activities For {periodLabel}
        </h3>
        <Select<ActivityPeriod>
          value={period}
          onChange={setPeriod}
          className="w-36"
          options={PERIOD_OPTIONS}
        />
      </div>

      {isError ? (
        <ErrorState
          message={getApiErrorMessage(error, "Could not load activity analytics.")}
          onRetry={refetch}
        />
      ) : isFetching && !data ? (
        <div className="flex flex-col gap-2" aria-busy="true" aria-label="Loading activities">
          {ROWS.map((row) => (
            <SkeletonBlock key={row.key} className="h-16" />
          ))}
        </div>
      ) : (
        <div className={`flex flex-col gap-2 transition-opacity ${isFetching ? "opacity-60" : ""}`}>
          {ROWS.map((row) => (
            <ActivityItem
              key={row.key}
              data={toActivityData(row.key, row.title, row.iconType, data?.[row.key])}
            />
          ))}
        </div>
      )}
    </div>
  );
}
