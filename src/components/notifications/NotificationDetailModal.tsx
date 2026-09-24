"use client";

import React from "react";
import Link from "next/link";
import { Modal } from "antd";
import { SkeletonBlock } from "@/components/common/QueryStateView";
import type { AdminNotification } from "@/types/notification";
import { formatDateTime } from "@/utils/datetime";
import {
  getNotificationActor,
  getNotificationTypeBadge,
  resolveNotificationDeepLink,
} from "@/utils/notification";

interface NotificationDetailModalProps {
  isOpen: boolean;
  onClose: () => void;
  notification?: AdminNotification;
  isLoading?: boolean;
  errorMessage?: string | null;
}

function Field({ label, value }: { label: string; value: string }) {
  return (
    <div className="space-y-0.5">
      <span className="text-[11px] text-slate-400 block">{label}</span>
      <span className="text-xs font-semibold text-white break-words">{value}</span>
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
  const actor = notification ? getNotificationActor(notification) : null;
  const badge = notification ? getNotificationTypeBadge(notification.type) : null;
  const deepLink = notification ? resolveNotificationDeepLink(notification) : null;
  const details = notification?.user_details;

  return (
    <Modal
      open={isOpen}
      onCancel={onClose}
      footer={null}
      centered
      width={520}
      destroyOnClose
      className="custom-admin-modal"
    >
      <div className="bg-[#041c2e] border border-dark-borderLight rounded-lg p-5 space-y-4">
        {isLoading ? (
          <div className="space-y-3">
            <SkeletonBlock className="h-5 w-2/3 !rounded-md" />
            <SkeletonBlock className="h-16 !rounded-md" />
            <SkeletonBlock className="h-24 !rounded-md" />
          </div>
        ) : errorMessage ? (
          <p className="text-xs text-[#ff5252] bg-[#3d161a]/40 p-3 rounded-md border border-[#7a2228]">
            {errorMessage}
          </p>
        ) : notification && actor && badge ? (
          <>
            {/* Header: Type Badge, Title, Timestamp */}
            <div className="flex items-start justify-between gap-3 border-b border-dark-borderLight/40 pb-3">
              <div className="space-y-1 min-w-0">
                <div className="flex items-center gap-2">
                  <span
                    className={`text-[10px] font-bold px-2 py-0.5 rounded-md border ${badge.bgClass} ${badge.textClass} ${badge.borderClass}`}
                  >
                    {badge.label}
                  </span>
                  <span className="text-[11px] text-slate-400">
                    {formatDateTime(notification.created_at)}
                  </span>
                </div>
                <h3 className="text-base font-bold text-white tracking-wide">
                  {notification.title}
                </h3>
              </div>
            </div>

            {/* Actor Card: Avatar (Profile Picture or Initials) + Names */}
            <div className="flex items-center gap-3 p-3 rounded-md bg-[#021424] border border-dark-borderLight/60">
              <div
                className={`w-12 h-12 rounded-md overflow-hidden border flex items-center justify-center shrink-0 ${
                  actor.profilePicture
                    ? "border-dark-borderLight bg-[#041d33]"
                    : "border-primary-lime/40 bg-gradient-to-tr from-[#082e4a] to-[#0d416b] text-primary-lime font-bold text-sm"
                }`}
              >
                {actor.profilePicture ? (
                  // eslint-disable-next-line @next/next/no-img-element
                  <img
                    src={actor.profilePicture}
                    alt={actor.name}
                    className="w-full h-full object-cover"
                  />
                ) : (
                  <span>{actor.initials}</span>
                )}
              </div>
              <div className="min-w-0 flex-1">
                <h4 className="text-sm font-semibold text-white truncate">
                  {actor.name}
                </h4>
                {actor.username && (
                  <p className="text-xs text-primary-lime font-medium">
                    {actor.username}
                  </p>
                )}
              </div>
            </div>

            {/* Message Description */}
            <div className="p-3 rounded-md bg-[#021424]/60 border border-dark-borderLight/40">
              <span className="text-[11px] text-slate-400 block mb-1 font-medium">
                Notification Message
              </span>
              <p className="text-xs text-slate-200 leading-relaxed">
                {notification.message}
              </p>
            </div>

            {/* Additional User Details (if available) */}
            {details && (
              <div className="rounded-md border border-dark-borderLight/60 bg-[#021424] p-3 grid grid-cols-2 gap-3">
                <Field label="City" value={details.city || "—"} />
                <Field label="State" value={details.state || "—"} />
                <Field
                  label="Experience"
                  value={
                    details.experience_label
                      ? details.experience_label.charAt(0).toUpperCase() +
                        details.experience_label.slice(1).toLowerCase()
                      : "—"
                  }
                />
                <Field
                  label="Status"
                  value={notification.is_read ? "Read" : "Unread"}
                />
              </div>
            )}

            {/* Action Bar with Deep Link Button */}
            <div className="flex items-center justify-between gap-3 pt-2">
              <button
                type="button"
                onClick={onClose}
                className="px-4 py-2 rounded-md border border-dark-borderLight text-xs font-semibold text-slate-300 hover:text-white hover:bg-[#07243d] transition-all"
              >
                Close
              </button>

              {deepLink && (
                <Link
                  href={deepLink.url}
                  onClick={onClose}
                  className="inline-flex items-center gap-2 px-4 py-2 rounded-md bg-primary-lime hover:bg-[#68ac1f] text-[#021322] text-xs font-bold transition-all shadow-sm"
                >
                  <span>{deepLink.label}</span>
                  <span>→</span>
                </Link>
              )}
            </div>
          </>
        ) : null}
      </div>
    </Modal>
  );
}
