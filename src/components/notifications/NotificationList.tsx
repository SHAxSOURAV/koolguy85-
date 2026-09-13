"use client";

import React, { useEffect, useState } from "react";
import { App, Pagination, Segmented } from "antd";
import { useRouter } from "next/navigation";
import NotificationItem from "@/components/notifications/NotificationItem";
import NotificationDetailModal from "@/components/notifications/NotificationDetailModal";
import CustomButton from "@/components/common/CustomButton";
import { EmptyState, ErrorState, SkeletonBlock } from "@/components/common/QueryStateView";
import { WarningToaster } from "@/components/toaster";
import { BackArrowIcon } from "@/components/icons/ActionIcons";
import {
  useDeleteNotificationMutation,
  useGetNotificationsQuery,
  useLazyGetNotificationByIdQuery,
  useMarkAllNotificationsReadMutation,
} from "@/redux/features/notifications/notificationsApi";
import { getApiErrorMessage } from "@/utils/apiError";
import type { AdminNotification } from "@/types/notification";

const PAGE_SIZE = 10;

type ReadFilter = "all" | "unread" | "read";

const READ_FILTERS: { value: ReadFilter; label: string }[] = [
  { value: "all", label: "All" },
  { value: "unread", label: "Unread" },
  { value: "read", label: "Read" },
];

export default function NotificationList() {
  const router = useRouter();
  const { message } = App.useApp();

  const [readFilter, setReadFilter] = useState<ReadFilter>("all");
  const [page, setPage] = useState(1);
  const [pendingDelete, setPendingDelete] = useState<AdminNotification | null>(null);
  const [detailOpen, setDetailOpen] = useState(false);

  useEffect(() => {
    setPage(1);
  }, [readFilter]);

  const { data, isLoading, isFetching, isError, error, refetch } = useGetNotificationsQuery({
    page,
    size: PAGE_SIZE,
    is_read: readFilter === "all" ? undefined : readFilter === "read",
  });

  // Opening the detail marks it read server-side, so it runs only on demand.
  const [fetchDetail, detailResult] = useLazyGetNotificationByIdQuery();
  const [markAllRead, { isLoading: isMarkingAll }] = useMarkAllNotificationsReadMutation();
  const [deleteNotification, { isLoading: isDeleting }] = useDeleteNotificationMutation();

  const unreadCount = data?.unread_count ?? 0;

  const handleOpen = (notification: AdminNotification) => {
    setDetailOpen(true);
    fetchDetail(notification.id);
  };

  const handleMarkAllAsRead = async () => {
    try {
      const res = await markAllRead().unwrap();
      message.success(res?.message || "All notifications marked as read.");
    } catch (err) {
      message.error(getApiErrorMessage(err, "Could not mark notifications as read."));
    }
  };

  const handleConfirmDelete = async () => {
    if (!pendingDelete) return;
    try {
      await deleteNotification(pendingDelete.id).unwrap();
      message.success("Notification deleted.");
      setPendingDelete(null);
    } catch (err) {
      message.error(getApiErrorMessage(err, "Could not delete the notification."));
    }
  };

  const items = data?.items ?? [];

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-4 mb-6">
        <button
          onClick={() => router.back()}
          className="flex items-center gap-2 text-xl font-bold text-white hover:text-primary-lime transition-colors"
        >
          <span className="w-8 h-8 rounded-full border border-dark-borderLight flex items-center justify-center">
            <BackArrowIcon className="w-4 h-4 text-white hover:text-primary-lime transition-colors" size={16} />
          </span>
          <span>Notifications</span>
          {unreadCount > 0 && (
            <span className="ml-1 px-2 py-0.5 rounded-full bg-primary-lime text-[#020d18] text-[11px] font-extrabold">
              {unreadCount}
            </span>
          )}
        </button>

        <div className="flex items-center gap-3">
          <Segmented<ReadFilter>
            value={readFilter}
            onChange={setReadFilter}
            options={READ_FILTERS}
          />
          <CustomButton
            title="Mark All As Read"
            function={handleMarkAllAsRead}
            variant="outline"
            loading={isMarkingAll}
            disabled={unreadCount === 0}
            className="!py-2 !px-4 !text-xs !font-bold rounded-full"
          />
        </div>
      </div>

      {isError ? (
        <ErrorState
          message={getApiErrorMessage(error, "Could not load notifications.")}
          onRetry={refetch}
        />
      ) : isLoading ? (
        <div className="flex flex-col gap-4" aria-busy="true" aria-label="Loading notifications">
          {Array.from({ length: 4 }).map((_, index) => (
            <SkeletonBlock key={index} className="h-24 !rounded-2xl" />
          ))}
        </div>
      ) : items.length === 0 ? (
        <EmptyState
          message={
            readFilter === "unread"
              ? "No unread notifications."
              : readFilter === "read"
                ? "No read notifications yet."
                : "You have no notifications."
          }
        />
      ) : (
        <>
          <div className={`flex flex-col gap-4 transition-opacity ${isFetching ? "opacity-60" : ""}`}>
            {items.map((item) => (
              <NotificationItem
                key={item.id}
                notification={item}
                onOpen={handleOpen}
                onDelete={setPendingDelete}
                disabled={isDeleting && pendingDelete?.id === item.id}
              />
            ))}
          </div>

          {(data?.total ?? 0) > PAGE_SIZE && (
            <div className="flex justify-center pt-2">
              <Pagination
                current={page}
                pageSize={PAGE_SIZE}
                total={data?.total ?? 0}
                onChange={setPage}
                showSizeChanger={false}
              />
            </div>
          )}
        </>
      )}

      <NotificationDetailModal
        isOpen={detailOpen}
        onClose={() => setDetailOpen(false)}
        notification={detailResult.data}
        isLoading={detailResult.isFetching}
        errorMessage={
          detailResult.isError
            ? getApiErrorMessage(detailResult.error, "Could not load this notification.")
            : null
        }
      />

      <WarningToaster
        isOpen={pendingDelete !== null}
        onClose={() => setPendingDelete(null)}
        onConfirm={handleConfirmDelete}
        loading={isDeleting}
        title="Delete Notification !"
        message="Are you sure you want to delete this notification? This cannot be undone."
        confirmText="Delete"
      />
    </div>
  );
}
