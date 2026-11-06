"use client";

import React from "react";
import type { AdminSubscriptionStats } from "@/types/subscription";
import type { SubscriptionStatusFilterType } from "@/components/subscriptions/SubscriptionFilterHeader";
import {
  UserSquareIcon,
  ClipboardCheckIcon,
  HourglassIcon,
  ReportIcon,
} from "@/components/icons/MetricIcons";
import { TrendUpIcon } from "@/components/icons/ActionIcons";
import { SkeletonBlock } from "@/components/common/QueryStateView";

interface SubscriptionStatsCardsProps {
  stats?: AdminSubscriptionStats;
  loading?: boolean;
  activeStatus?: SubscriptionStatusFilterType;
  onSelectStatus?: (status: SubscriptionStatusFilterType) => void;
}

const GRID_CLASSES = "grid grid-cols-2 sm:grid-cols-3 xl:grid-cols-5 gap-5 mb-6";

export default function SubscriptionStatsCards({
  stats,
  loading,
  activeStatus,
  onSelectStatus,
}: SubscriptionStatsCardsProps) {
  if (loading) {
    return (
      <div className={GRID_CLASSES} aria-busy="true" aria-label="Loading subscription metrics">
        {[1, 2, 3, 4, 5].map((i) => (
          <SkeletonBlock key={i} className="h-36 !rounded-2xl" />
        ))}
      </div>
    );
  }

  const cards = [
    {
      id: "active",
      title: "Active Subscribers",
      value: stats?.active_subscriptions ?? 0,
      valueColor: "#7ac925",
      filterStatus: "active" as SubscriptionStatusFilterType,
      icon: <UserSquareIcon className="w-5 h-5 text-primary-lime group-hover:scale-110 transition-transform" />,
    },
    {
      id: "trial",
      title: "14-Day Free Trials",
      value: stats?.active_trials ?? 0,
      valueColor: "#009ce3",
      filterStatus: "trial" as SubscriptionStatusFilterType,
      icon: <ClipboardCheckIcon className="w-5 h-5 text-[#009ce3] group-hover:scale-110 transition-transform" />,
    },
    {
      id: "conversion",
      title: "Conversion Rate",
      value: `${stats?.conversion_rate_percentage ?? 0}%`,
      valueColor: "#7ac925",
      filterStatus: null,
      icon: <TrendUpIcon className="w-5 h-5 text-primary-lime group-hover:scale-110 transition-transform" />,
    },
    {
      id: "expired",
      title: "Expired / Past Due",
      value: stats?.expired_subscriptions ?? 0,
      valueColor: "#ff5252",
      filterStatus: "expired" as SubscriptionStatusFilterType,
      icon: <HourglassIcon className="w-5 h-5 text-[#ff5252] group-hover:scale-110 transition-transform" />,
    },
    {
      id: "refunded",
      title: "Support Refunded",
      value: stats?.refunded_subscriptions ?? 0,
      valueColor: "#ff5252",
      filterStatus: "refunded" as SubscriptionStatusFilterType,
      icon: <ReportIcon className="w-5 h-5 text-[#ff5252] group-hover:scale-110 transition-transform" />,
    },
  ];

  return (
    <div className={GRID_CLASSES}>
      {cards.map((c) => {
        const isClickable = Boolean(onSelectStatus && c.filterStatus);
        const isSelected = activeStatus === c.filterStatus;

        const handleClick = () => {
          if (onSelectStatus && c.filterStatus) {
            onSelectStatus(isSelected ? "all" : c.filterStatus);
          }
        };

        return (
          <div
            key={c.id}
            role={isClickable ? "button" : undefined}
            tabIndex={isClickable ? 0 : undefined}
            onClick={handleClick}
            onKeyDown={(e) => {
              if (isClickable && (e.key === "Enter" || e.key === " ")) {
                e.preventDefault();
                handleClick();
              }
            }}
            title={isClickable ? `Click to filter by ${c.title}` : undefined}
            className={`group relative bg-dark-card transition-all duration-200 rounded-2xl p-5 shadow-none flex flex-col justify-between h-36 ${
              isSelected
                ? "border-2 border-primary-lime ring-2 ring-primary-lime/20 shadow-[0_0_15px_rgba(122,201,37,0.15)] -translate-y-0.5"
                : "border border-primary-lime/30 hover:border-primary-lime/70"
            } ${isClickable ? "cursor-pointer hover:-translate-y-0.5" : ""}`}
          >
            <h3 className="text-base sm:text-lg font-bold text-white tracking-wide group-hover:text-primary-lime transition-colors">
              {c.title}
            </h3>
            <div className="flex items-end justify-between mt-auto">
              <span
                className="text-3xl sm:text-4xl font-extrabold tracking-tight"
                style={{ color: c.valueColor }}
              >
                {c.value}
              </span>
              <div className="w-10 h-10 rounded-xl bg-[#082e4a] border border-[#0d456f] group-hover:border-primary-lime/50 flex items-center justify-center transition-colors">
                {c.icon}
              </div>
            </div>
          </div>
        );
      })}
    </div>
  );
}
