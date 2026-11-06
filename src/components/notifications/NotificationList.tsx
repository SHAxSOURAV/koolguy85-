"use client";

import React, { useEffect, useState } from "react";
import Image from "next/image";
import { App, Select } from "antd";
import { useRouter } from "next/navigation";
import NotificationItem from "@/components/notifications/NotificationItem";
import NotificationDetailModal from "@/components/notifications/NotificationDetailModal";
import CustomButton from "@/components/common/CustomButton";
import CustomPagination from "@/components/common/CustomPagination";
import { EmptyState, ErrorState, SkeletonBlock } from "@/components/common/QueryStateView";
import { WarningToaster } from "@/components/toaster";
import {
  useDeleteNotificationMutation,
  useGetNotificationsQuery,
  useLazyGetNotificationByIdQuery,
  useMarkAllNotificationsReadMutation,
  useMarkNotificationReadMutation,
} from "@/redux/features/notifications/notificationsApi";
import { getApiErrorMessage } from "@/utils/apiError";
import type { AdminNotification } from "@/types/notification";

type ReadFilter = "unread" | "all" | "read";
type TypeFilter = "all" | "USER_ONBOARDED" | "VERIFICATION_SUBMITTED" | "POST_REPORTED";

const READ_STATUS_OPTIONS: { value: ReadFilter; label: string }[] = [
  { value: "unread", label: "Unread" },
  { value: "all", label: "All Status" },
  { value: "read", label: "Read" },
];

const NOTIFICATION_TYPE_OPTIONS: { value: TypeFilter; label: string }[] = [
  { value: "all", label: "All Types" },
  { value: "USER_ONBOARDED", label: "Onboarding" },
  { value: "VERIFICATION_SUBMITTED", label: "Verification" },
  { value: "POST_REPORTED", label: "Reported Posts" },
];

export default function NotificationList() {
  const router = useRouter();
  const { message } = App.useApp();

  // By default: Status = "unread", Type = "all"
  const [readFilter, setReadFilter] = useState<ReadFilter>("unread");
  const [typeFilter, setTypeFilter] = useState<TypeFilter>("all");
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);
  const [pendingDelete, setPendingDelete] = useState<AdminNotification | null>(null);
  const [detailOpen, setDetailOpen] = useState(false);

  useEffect(() => {
    setPage(1);
  }, [readFilter, typeFilter, pageSize]);

  const { data, isLoading, isFetching, isError, error, refetch } = useGetNotificationsQuery({
    page,
    size: pageSize,
    is_read: readFilter === "all" ? undefined : readFilter === "read",
    type: typeFilter === "all" ? undefined : typeFilter,
  });

  const [fetchDetail, detailResult] = useLazyGetNotificationByIdQuery();
  const [markRead] = useMarkNotificationReadMutation();
  const [markAllRead, { isLoading: isMarkingAll }] = useMarkAllNotificationsReadMutation();
  const [deleteNotification, { isLoading: isDeleting }] = useDeleteNotificationMutation();

  const unreadCount = data?.unread_count ?? 0;

  const handleOpen = (notification: AdminNotification) => {
    setDetailOpen(true);
    fetchDetail(notification.id);
  };

  const handleMarkRead = async (notificationId: string) => {
    try {
      await markRead(notificationId).unwrap();
    } catch {
      // Ignored for smooth UX
    }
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

  // Determine contextual empty message
  let emptyMessage = "You have no notifications.";
  if (readFilter === "unread" && typeFilter !== "all") {
    emptyMessage = "No unread notifications for this category.";
  } else if (readFilter === "unread") {
    emptyMessage = "No unread notifications.";
  } else if (readFilter === "read") {
    emptyMessage = "No read notifications yet.";
  } else if (typeFilter !== "all") {
    emptyMessage = "No notifications found for this category.";
  }

  return (
    <div className="space-y-6">
      {/* Top Header bar with back-array.svg, title and dropdown filters */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-6">
        <button
          onClick={() => router.back()}
          className="flex items-center gap-2 text-xl font-bold text-white hover:text-primary-lime transition-colors"
        >
          <span className="flex items-center justify-center cursor-pointer hover:opacity-80 transition-opacity">
            <Image src="/back-array.svg" alt="Back" width={32} height={32} className="w-8 h-8" />
          </span>
          <span>Notifications</span>
          {unreadCount > 0 && (
            <span className="ml-1.5 px-2.5 py-0.5 rounded-full bg-primary-lime text-[#020d18] text-xs font-black shadow-sm">
              {unreadCount}
            </span>
          )}
        </button>

        <div className="flex items-center gap-3 flex-wrap">
          {/* Read / Unread Status Dropdown (By default: Unread) */}
          <Select<ReadFilter>
            value={readFilter}
            onChange={(val) => setReadFilter(val)}
            className="w-36 !h-10 !bg-[#021424] !border-[#0a3452] !rounded-full text-xs"
            popupClassName="!bg-[#041c2e] !border !border-dark-borderLight !rounded-xl"
            options={READ_STATUS_OPTIONS}
          />

          {/* Notification Type Dropdown (By default: All Types) */}
          <Select<TypeFilter>
            value={typeFilter}
            onChange={(val) => setTypeFilter(val)}
            className="w-40 !h-10 !bg-[#021424] !border-[#0a3452] !rounded-full text-xs"
            popupClassName="!bg-[#041c2e] !border !border-dark-borderLight !rounded-xl"
            options={NOTIFICATION_TYPE_OPTIONS}
          />

          <CustomButton
            title="Mark All As Read"
            function={handleMarkAllAsRead}
            variant="outline"
            loading={isMarkingAll}
            disabled={unreadCount === 0}
            className="!h-10 !py-2 !px-5 !text-xs !font-bold !rounded-full shrink-0"
          />
        </div>
      </div>

      {/* Main unified card container matching Users, Subscriptions & Dashboard pages */}
      <div className="bg-dark-card border border-dark-borderLight rounded-2xl p-4 sm:p-5 shadow-none">
        {isError ? (
          <ErrorState
            message={getApiErrorMessage(error, "Could not load notifications.")}
            onRetry={refetch}
          />
        ) : isLoading ? (
          <div className="flex flex-col gap-2.5 py-2" aria-busy="true" aria-label="Loading notifications">
            {Array.from({ length: 4 }).map((_, index) => (
              <SkeletonBlock key={index} className="h-14 !rounded-xl" />
            ))}
          </div>
        ) : items.length === 0 ? (
          <EmptyState
            message={emptyMessage}
            className="!border-0 !bg-transparent !py-12"
          />
        ) : (
          <>
            {/* List with compact gap */}
            <div className={`flex flex-col gap-2.5 transition-opacity ${isFetching ? "opacity-60" : ""}`}>
              {items.map((item) => (
                <NotificationItem
                  key={item.id}
                  notification={item}
                  onOpen={handleOpen}
                  onDelete={setPendingDelete}
                  onMarkRead={handleMarkRead}
                  disabled={isDeleting && pendingDelete?.id === item.id}
                />
              ))}
            </div>

            {/* Standard Dashboard Pagination inside card */}
            <CustomPagination
              current={page}
              total={data?.total ?? 0}
              pageSize={pageSize}
              pageSizeOptions={[5, 10, 20, 50]}
              onPageChange={setPage}
              onPageSizeChange={(newSize) => {
                setPageSize(newSize);
                setPage(1);
              }}
              itemLabel="notifications"
              className="mt-5 rounded-xl"
            />
          </>
        )}
      </div>

      {/* Notification Detail Modal (Fallback for items without specific URL) */}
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

      {/* Delete Confirmation Warning Toaster Modal */}
      <WarningToaster
        isOpen={pendingDelete !== null}
        onClose={() => setPendingDelete(null)}
        onConfirm={handleConfirmDelete}
        loading={isDeleting}
        title="Delete Notification !"
        message="Are you sure you want to delete this notification? This action cannot be undone."
        confirmText="Delete"
      />
    </div>
  );
}
