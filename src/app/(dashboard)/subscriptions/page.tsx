"use client";

import React, { useEffect, useMemo, useState } from "react";
import { Table } from "antd";
import SubscriptionStatsCards from "@/components/subscriptions/SubscriptionStatsCards";
import RevenueCatInfoBanner from "@/components/subscriptions/RevenueCatInfoBanner";
import SubscriptionFilterHeader, {
  type SubscriptionStatusFilterType,
} from "@/components/subscriptions/SubscriptionFilterHeader";
import { buildSubscriptionColumns } from "@/components/subscriptions/subscriptionTableColumns";
import GrantSubscriptionModal from "@/components/subscriptions/GrantSubscriptionModal";
import RevokeSubscriptionModal from "@/components/subscriptions/RevokeSubscriptionModal";
import SubscriptionHistoryModal from "@/components/subscriptions/SubscriptionHistoryModal";
import CustomPagination from "@/components/common/CustomPagination";
import { EmptyState, ErrorState } from "@/components/common/QueryStateView";
import { useDebouncedValue } from "@/hooks/useDebouncedValue";
import {
  useGetSubscriptionStatsQuery,
  useGetSubscriptionUsersQuery,
} from "@/redux/features/subscription/subscriptionApi";
import { getApiErrorMessage } from "@/utils/apiError";
import type { AdminSubscriptionUserItem } from "@/types/subscription";

export default function SubscriptionsPage() {
  const [searchTerm, setSearchTerm] = useState("");
  const [statusFilter, setStatusFilter] = useState<SubscriptionStatusFilterType>("all");
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);

  // Modals state
  const [isGrantOpen, setIsGrantOpen] = useState(false);
  const [isRevokeOpen, setIsRevokeOpen] = useState(false);
  const [isHistoryOpen, setIsHistoryOpen] = useState(false);
  const [selectedUser, setSelectedUser] = useState<AdminSubscriptionUserItem | null>(null);

  const debouncedSearch = useDebouncedValue(searchTerm);

  // Reset page when search or filter changes
  useEffect(() => {
    setPage(1);
  }, [debouncedSearch, statusFilter, pageSize]);

  // Query stats
  const {
    data: stats,
    isLoading: isStatsLoading,
    refetch: refetchStats,
    isFetching: isFetchingStats,
  } = useGetSubscriptionStatsQuery();

  // Query user subscriptions list
  const queryArgs = useMemo(
    () => ({
      page,
      page_size: pageSize,
      status: statusFilter,
      search: debouncedSearch.trim() || undefined,
    }),
    [page, pageSize, statusFilter, debouncedSearch]
  );

  const {
    data: userListData,
    isLoading: isUsersLoading,
    isFetching: isUsersFetching,
    isError: isUsersError,
    error: usersError,
    refetch: refetchUsers,
  } = useGetSubscriptionUsersQuery(queryArgs);

  const handleRefresh = () => {
    refetchStats();
    refetchUsers();
  };

  const openGrantModal = (user?: AdminSubscriptionUserItem) => {
    setSelectedUser(user ?? null);
    setIsGrantOpen(true);
  };

  const openRevokeModal = (user: AdminSubscriptionUserItem) => {
    setSelectedUser(user);
    setIsRevokeOpen(true);
  };

  const openHistoryModal = (user: AdminSubscriptionUserItem) => {
    setSelectedUser(user);
    setIsHistoryOpen(true);
  };

  const columns = useMemo(
    () =>
      buildSubscriptionColumns({
        onGrant: openGrantModal,
        onRevoke: openRevokeModal,
        onViewHistory: openHistoryModal,
        busyUserId: null,
      }),
    []
  );

  return (
    <div className="space-y-6">
      {/* 1. Header: Back button + Title + Search & Status Filters */}
      <SubscriptionFilterHeader
        searchTerm={searchTerm}
        onSearchChange={setSearchTerm}
        statusFilter={statusFilter}
        onStatusFilterChange={setStatusFilter}
        onOpenGrantModal={() => openGrantModal()}
        onRefresh={handleRefresh}
        isRefreshing={isFetchingStats || isUsersFetching}
      />

      {/* 2. Top Metric Cards (Matches main dashboard StatCards) */}
      <SubscriptionStatsCards
        stats={stats}
        loading={isStatsLoading}
        activeStatus={statusFilter}
        onSelectStatus={setStatusFilter}
      />

      {/* 3. In-App Plans & Entitlement Policy Banner (Matches ActivitySection card) */}
      <RevenueCatInfoBanner />

      {/* 4. Subscriptions Data Table (Matches UsersPage Table card) */}
      {isUsersError ? (
        <ErrorState
          message={getApiErrorMessage(usersError, "Could not load subscription users.")}
          onRetry={refetchUsers}
        />
      ) : (
        <div className="bg-dark-card border border-dark-borderLight rounded-2xl p-5 shadow-none">
          <div className="overflow-x-auto">
            <Table
              columns={columns}
              dataSource={userListData?.users ?? []}
              rowKey="user_id"
              loading={isUsersLoading || isUsersFetching}
              pagination={false}
              locale={{
                emptyText: (
                  <EmptyState
                    message={
                      debouncedSearch
                        ? `No subscriptions match "${debouncedSearch}".`
                        : "No users found for this status filter."
                    }
                    className="!border-0 !bg-transparent"
                  />
                ),
              }}
              className="table-border-dividers w-full min-w-[650px]"
            />
          </div>

          <CustomPagination
            current={page}
            total={userListData?.total ?? 0}
            pageSize={pageSize}
            pageSizeOptions={[10, 20, 50, 100]}
            onPageChange={setPage}
            onPageSizeChange={setPageSize}
            itemLabel="subscriptions"
            className="mt-4 rounded-xl"
          />
        </div>
      )}

      {/* 5. Modals */}
      <GrantSubscriptionModal
        isOpen={isGrantOpen}
        onClose={() => {
          setIsGrantOpen(false);
          setSelectedUser(null);
        }}
        selectedUser={selectedUser}
      />

      <RevokeSubscriptionModal
        isOpen={isRevokeOpen}
        onClose={() => {
          setIsRevokeOpen(false);
          setSelectedUser(null);
        }}
        user={selectedUser}
      />

      <SubscriptionHistoryModal
        isOpen={isHistoryOpen}
        onClose={() => {
          setIsHistoryOpen(false);
          setSelectedUser(null);
        }}
        user={selectedUser}
      />
    </div>
  );
}
