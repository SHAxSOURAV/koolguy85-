"use client";

import React, { useMemo } from "react";
import Link from "next/link";
import { Table } from "antd";
import { EmptyState, ErrorState } from "@/components/common/QueryStateView";
import { buildUserColumns } from "@/components/users/userTableColumns";
import { useGetRecentUsersQuery } from "@/redux/features/dashboard/dashboardApi";
import { getApiErrorMessage } from "@/utils/apiError";

const RECENT_USERS_SIZE = 5;

export default function RecentUsersTable() {
  const { data, isLoading, isError, error, refetch } = useGetRecentUsersQuery({
    page: 1,
    size: RECENT_USERS_SIZE,
  });

  // Read-only widget: blocking/hiding lives on the full user-management page.
  const columns = useMemo(() => buildUserColumns(), []);

  return (
    <div className="bg-dark-card border border-dark-borderLight rounded-2xl p-5  shadow-none">
      <div className="flex items-center justify-between pb-4 border-b border-dark-border/40 mb-4">
        <h3 className="text-base font-bold text-white tracking-wide">
          Recently joined users
        </h3>
        <Link
          href="/users"
          className="text-xs font-bold text-primary-lime hover:underline "
        >
          View All
        </Link>
      </div>

      {isError ? (
        <ErrorState
          message={getApiErrorMessage(error, "Could not load recently joined users.")}
          onRetry={refetch}
        />
      ) : (
        <div className="overflow-x-auto">
          <Table
            columns={columns}
            dataSource={data?.items ?? []}
            rowKey="id"
            loading={isLoading}
            pagination={false}
            locale={{ emptyText: <EmptyState message="No users have joined yet." className="!border-0 !bg-transparent" /> }}
            className="table-border-dividers w-full min-w-[600px]"
          />
        </div>
      )}
    </div>
  );
}
