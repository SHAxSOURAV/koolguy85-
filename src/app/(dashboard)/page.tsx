"use client";

import React from "react";
import PageHeader from "@/components/common/PageHeader";
import MetricsGrid from "@/components/dashboard/MetricsGrid";
import ActivitySection from "@/components/dashboard/ActivitySection";
import RecentUsersTable from "@/components/dashboard/RecentUsersTable";
import { DashboardIcon } from "@/components/icons/NavIcons";

export default function DashboardPage() {
  return (
    <div className="space-y-6">
      <PageHeader
        title="Dashboard"
        description="Overview of activities, metrics and recent user registrations"
        icon={<DashboardIcon className="w-5 h-5" />}
      />

      <MetricsGrid />
      <ActivitySection />
      <RecentUsersTable />
    </div>
  );
}
