"use client";

import React from "react";
import { Select } from "antd";
import ActivityItem from "@/components/common/ActivityItem";
import { MOCK_ACTIVITIES } from "@/constants/mockData";

export default function ActivitySection() {
  return (
    <div className="bg-dark-card border border-dark-borderLight rounded-2xl p-5 mb-6  shadow-none">
      <div className="flex items-center justify-between pb-4 border-b border-dark-border/40 mb-4">
        <h3 className="text-base font-bold text-white tracking-wide">
          Showing Activities For Today
        </h3>
        <Select
          defaultValue="today"
          className="w-32"
          options={[
            { value: "today", label: "Today" },
            { value: "week", label: "This Week" },
            { value: "month", label: "This Month" },
          ]}
        />
      </div>

      <div className="flex flex-col gap-2">
        {MOCK_ACTIVITIES.map((activity) => (
          <ActivityItem key={activity.id} data={activity} />
        ))}
      </div>
    </div>
  );
}
