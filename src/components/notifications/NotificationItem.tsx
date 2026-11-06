"use client";

import React from "react";
import Image from "next/image";
import { Tooltip } from "antd";
import { useRouter } from "next/navigation";
import UserAvatar from "@/components/common/UserAvatar";
import type { AdminNotification } from "@/types/notification";
import { formatDateTime, timeAgo } from "@/utils/datetime";
import {
  getNotificationActor,
  getNotificationTypeBadge,
  resolveNotificationDeepLink,
} from "@/utils/notification";

interface NotificationItemProps {
  notification: AdminNotification;
  onOpen?: (notification: AdminNotification) => void;
  onDelete?: (notification: AdminNotification) => void;
  onMarkRead?: (notificationId: string) => void;
  disabled?: boolean;
}

export default function NotificationItem({
  notification,
  onOpen,
  onDelete,
  onMarkRead,
  disabled = false,
}: NotificationItemProps) {
  const router = useRouter();
  const isUnread = !notification.is_read;
  const actor = getNotificationActor(notification);
  const badge = getNotificationTypeBadge(notification.type);
  const deepLink = resolveNotificationDeepLink(notification);

  const handleClick = () => {
    // If unread, mark it as read immediately
    if (isUnread && onMarkRead) {
      onMarkRead(notification.id);
    }

    // Full deep link support: Navigate directly to relevant page if available
    if (deepLink?.url) {
      router.push(deepLink.url);
    } else if (onOpen) {
      // Fallback: open detail modal if no explicit destination link
      onOpen(notification);
    }
  };

  return (
    <div
      role="button"
      tabIndex={0}
      onClick={handleClick}
      onKeyDown={(event) => {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          handleClick();
        }
      }}
      title={deepLink?.url ? `Go to ${deepLink.label}` : "View notification details"}
      className={`group relative rounded-xl px-3.5 py-2.5 sm:px-4 sm:py-3 shadow-none flex items-center justify-between gap-3.5 transition-all duration-200 border cursor-pointer ${
        isUnread
          ? "bg-[#031d33]/90 border-primary-lime/40 hover:border-primary-lime/90 hover:bg-[#04243e] shadow-[0_0_15px_rgba(122,201,37,0.06)]"
          : "bg-[#021424]/60 border-[#0a3452]/70 hover:border-[#0d456f] hover:bg-[#02182c]"
      }`}
    >
      {/* Left side: Avatar + Compact details */}
      <div className="flex items-center gap-3 min-w-0 flex-1">
        {/* User Profile Avatar with glowing unread dot */}
        <div className="relative shrink-0">
          <UserAvatar
            name={actor.name}
            src={actor.profilePicture || undefined}
            size="sm"
            className="!w-9 !h-9 sm:!w-10 sm:!h-10 !rounded-xl border border-dark-borderLight group-hover:border-primary-lime/60 transition-colors"
          />

          {isUnread && (
            <span
              className="absolute -top-0.5 -right-0.5 w-2.5 h-2.5 rounded-full bg-primary-lime shadow-[0_0_8px_#7ac925] ring-2 ring-[#021424]"
              aria-label="Unread notification"
            />
          )}
        </div>

        {/* Compact notification details: 2 lines max (no separate button line) */}
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-1.5 sm:gap-2">
            <h4 className="text-xs sm:text-sm font-bold text-white tracking-wide truncate group-hover:text-primary-lime transition-colors">
              {notification.title}
            </h4>

            {/* Category tag */}
            <span
              className={`text-[9px] sm:text-[10px] font-semibold px-2 py-0.5 rounded-full border ${badge.bgClass} ${badge.textClass} ${badge.borderClass}`}
            >
              {badge.label}
            </span>

            {isUnread && (
              <span className="text-[9px] font-extrabold text-primary-lime uppercase tracking-wider px-1.5 py-0.2 rounded bg-primary-lime/15 border border-primary-lime/30">
                New
              </span>
            )}
          </div>

          <p className="text-xs text-slate-300 leading-snug line-clamp-1 mt-0.5">
            {notification.message}
          </p>
        </div>
      </div>

      {/* Right side: Timestamp, Deep link chevron & Delete button */}
      <div className="flex items-center gap-2.5 shrink-0">
        <Tooltip title={formatDateTime(notification.created_at)}>
          <span className="text-[11px] sm:text-xs text-[#94a3b8] whitespace-nowrap">
            {timeAgo(notification.created_at)}
          </span>
        </Tooltip>

        {/* Subtle arrow indicator hinting deep link destination */}
        <span
          className="hidden sm:inline-flex text-slate-400 group-hover:text-primary-lime group-hover:translate-x-0.5 transition-all text-sm font-bold opacity-60 group-hover:opacity-100"
          aria-hidden="true"
        >
          →
        </span>

        {/* Delete action button - stopPropagation ensures it won't navigate */}
        {onDelete && (
          <Tooltip title="Delete notification">
            <button
              type="button"
              disabled={disabled}
              onClick={(event) => {
                event.stopPropagation();
                onDelete(notification);
              }}
              aria-label="Delete notification"
              className="p-1.5 sm:p-2 rounded-lg text-[#ff5252] border border-[#8a2424]/80 bg-[#571818]/40 hover:bg-[#571818] transition-colors disabled:opacity-40 flex items-center justify-center"
            >
              <Image src="/delete.svg" alt="Delete" width={14} height={14} className="w-3.5 h-3.5" />
            </button>
          </Tooltip>
        )}
      </div>
    </div>
  );
}
