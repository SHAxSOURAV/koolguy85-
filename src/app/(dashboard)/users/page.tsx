"use client";

import React, { useEffect, useMemo, useState } from "react";
import { App, Table } from "antd";
import UsersFilterHeader, { type UsersStatusFilter } from "@/components/users/UsersFilterHeader";
import { buildUserColumns } from "@/components/users/userTableColumns";
import { EmptyState, ErrorState } from "@/components/common/QueryStateView";
import { WarningToaster } from "@/components/toaster";
import { useDebouncedValue } from "@/hooks/useDebouncedValue";
import {
  useGetBlockedUsersQuery,
  useGetHiddenUsersQuery,
  useGetUsersQuery,
  useUpdateUserStatusMutation,
  useUpdateUserVisibilityMutation,
} from "@/redux/features/users/usersApi";
import { getApiErrorMessage } from "@/utils/apiError";
import { getUserDisplayName } from "@/utils/user";
import type { AdminUserListItem, UserListQuery } from "@/types/admin";

const PAGE_SIZE = 10;

type PendingAction =
  | { kind: "block"; user: AdminUserListItem }
  | { kind: "hide"; user: AdminUserListItem }
  | null;

export default function UsersPage() {
  const { message } = App.useApp();

  const [searchTerm, setSearchTerm] = useState("");
  const [statusFilter, setStatusFilter] = useState<UsersStatusFilter>("all");
  const [page, setPage] = useState(1);

  const [pendingAction, setPendingAction] = useState<PendingAction>(null);
  const [reason, setReason] = useState("");

  const debouncedSearch = useDebouncedValue(searchTerm);

  // A new search or filter invalidates the current page number.
  useEffect(() => {
    setPage(1);
  }, [debouncedSearch, statusFilter]);

  const query: UserListQuery = useMemo(
    () => ({
      page,
      size: PAGE_SIZE,
      search: debouncedSearch.trim() || undefined,
      status_filter: statusFilter === "all" || statusFilter === "hidden" || statusFilter === "blocked"
        ? undefined
        : statusFilter,
    }),
    [page, debouncedSearch, statusFilter]
  );

  // "hidden" and "blocked" have purpose-built endpoints; everything else goes
  // through /admin/users with a status_filter. `skip` keeps exactly one in flight.
  const allUsers = useGetUsersQuery(query, {
    skip: statusFilter === "hidden" || statusFilter === "blocked",
  });
  const hiddenUsers = useGetHiddenUsersQuery(query, { skip: statusFilter !== "hidden" });
  const blockedUsers = useGetBlockedUsersQuery(query, { skip: statusFilter !== "blocked" });

  const active =
    statusFilter === "hidden" ? hiddenUsers : statusFilter === "blocked" ? blockedUsers : allUsers;

  const [updateUserStatus, { isLoading: isUpdatingStatus }] = useUpdateUserStatusMutation();
  const [updateUserVisibility, { isLoading: isUpdatingVisibility }] = useUpdateUserVisibilityMutation();

  const isMutating = isUpdatingStatus || isUpdatingVisibility;

  const openAction = (kind: "block" | "hide", user: AdminUserListItem) => {
    setReason("");
    setPendingAction({ kind, user });
  };

  const closeAction = () => {
    setPendingAction(null);
    setReason("");
  };

  const handleConfirm = async () => {
    if (!pendingAction) return;
    const { kind, user } = pendingAction;
    const name = getUserDisplayName(user);

    try {
      if (kind === "block") {
        const nextBlocked = !user.is_blocked;
        await updateUserStatus({
          userId: user.id,
          is_blocked: nextBlocked,
          reason: reason.trim() || undefined,
        }).unwrap();
        message.success(`${name} has been ${nextBlocked ? "blocked" : "unblocked"}.`);
      } else {
        const nextHidden = !user.is_hidden;
        await updateUserVisibility({
          userId: user.id,
          is_hidden: nextHidden,
          reason: reason.trim() || undefined,
        }).unwrap();
        message.success(`${name} is now ${nextHidden ? "hidden from" : "visible on"} the dashboard.`);
      }
      closeAction();
    } catch (error) {
      message.error(getApiErrorMessage(error, "The action could not be completed."));
    }
  };

  const columns = useMemo(
    () =>
      buildUserColumns({
        onToggleBlock: (user) => openAction("block", user),
        onToggleHidden: (user) => openAction("hide", user),
        busyUserId: isMutating ? pendingAction?.user.id ?? null : null,
      }),
    [isMutating, pendingAction]
  );

  const toasterCopy = (() => {
    if (!pendingAction) return { title: "", body: "" };
    const { kind, user } = pendingAction;
    if (kind === "block") {
      return user.is_blocked
        ? {
            title: "Unblock Account !",
            body: "Are you sure you want to unblock this account? The user will regain access to the platform.",
          }
        : {
            title: "Block Account !",
            body: "Are you sure you want to block this account? The user will no longer be able to log in or access the platform.",
          };
    }
    return user.is_hidden
      ? {
          title: "Unhide Account !",
          body: "This user will start appearing on the dashboard widgets again.",
        }
      : {
          title: "Hide Account !",
          body: "This user will be hidden from the dashboard widgets. Their account stays active.",
        };
  })();

  return (
    <div className="space-y-6">
      <UsersFilterHeader
        searchTerm={searchTerm}
        onSearchChange={setSearchTerm}
        statusFilter={statusFilter}
        onStatusFilterChange={setStatusFilter}
      />

      {active.isError ? (
        <ErrorState
          message={getApiErrorMessage(active.error, "Could not load the user list.")}
          onRetry={active.refetch}
        />
      ) : (
        <div className="bg-dark-card border border-dark-borderLight rounded-2xl p-5 shadow-none">
          <div className="overflow-x-auto">
            <Table
              columns={columns}
              dataSource={active.data?.items ?? []}
              rowKey="id"
              loading={active.isFetching}
              pagination={{
                current: page,
                pageSize: PAGE_SIZE,
                total: active.data?.total ?? 0,
                onChange: setPage,
                position: ["bottomCenter"],
                showSizeChanger: false,
                showTotal: (total, range) => (
                  <span className="text-xs text-slate-400">
                    {range[0]}-{range[1]} of {total} users
                  </span>
                ),
              }}
              locale={{
                emptyText: (
                  <EmptyState
                    message={
                      debouncedSearch
                        ? `No users match "${debouncedSearch}".`
                        : "No users to show for this filter."
                    }
                    className="!border-0 !bg-transparent"
                  />
                ),
              }}
              className="table-border-dividers w-full min-w-[650px]"
            />
          </div>
        </div>
      )}

      <WarningToaster
        isOpen={pendingAction !== null}
        onClose={closeAction}
        onConfirm={handleConfirm}
        loading={isMutating}
        title={toasterCopy.title}
        message={toasterCopy.body}
        withReason
        reasonValue={reason}
        onReasonChange={setReason}
        reasonPlaceholder="Add a short reason (optional)"
      />
    </div>
  );
}
