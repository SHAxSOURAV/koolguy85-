"use client";

import React from "react";
import Link from "next/link";
import { Modal } from "antd";
import { SkeletonBlock } from "@/components/common/QueryStateView";
import type { AdminNotification } from "@/types/notification";
import { formatDateTime } from "@/utils/datetime";

interface NotificationDetailModalProps {
  isOpen: boolean;
  onClose: () => void;
  notification?: AdminNotification;
  isLoading?: boolean;
  errorMessage?: string | null;
}

function Field({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <span className="text-[11px] text-slate-400 block mb-1">{label}</span>
      <span className="text-xs font-semibold text-white">{value}</span>
    </div>
  );
}

export default function NotificationDetailModal({
  isOpen,
  onClose,
  notification,
  isLoading = false,
  errorMessage,
}: NotificationDetailModalProps) {
  const details = notification?.user_details;

  return (
    <Modal open={isOpen} onCancel={onClose} footer={null} centered width={520} destroyOnClose>
      <div className="bg-[#041c2e] border border-dark-borderLight rounded-2xl p-6 space-y-5">
        {isLoading ? (
          <>
            <SkeletonBlock className="h-5 w-2/3" />
            <SkeletonBlock className="h-16" />
            <SkeletonBlock className="h-24" />
          </>
        ) : errorMessage ? (
          <p className="text-xs text-[#ff5252]">{errorMessage}</p>
        ) : notification ? (
          <>
            <div>
              <h3 className="text-lg font-bold text-white">{notification.title}</h3>
              <p className="text-[11px] text-slate-400 mt-1">
                {formatDateTime(notification.created_at)}
                {notification.type ? ` · ${notification.type.replace(/_/g, " ")}` : ""}
              </p>
            </div>

            <p className="text-xs text-slate-300 leading-relaxed">{notification.message}</p>

            {details && (
              <div className="rounded-xl border border-dark-borderLight bg-[#021424] p-4 grid grid-cols-2 gap-4">
                <Field label="Name" value={details.full_name || "—"} />
                <Field label="Username" value={details.username || "—"} />
                <Field
                  label="Location"
                  value={[details.city, details.state].filter(Boolean).join(", ") || "—"}
                />
                <Field label="Experience" value={details.experience_label || "—"} />
              </div>
            )}

            {details?.user_id && (
              <Link
                href={`/users/${details.user_id}`}
                onClick={onClose}
                className="inline-block text-xs font-bold text-primary-lime hover:underline"
              >
                View full user profile →
              </Link>
            )}
          </>
        ) : null}
      </div>
    </Modal>
  );
}
