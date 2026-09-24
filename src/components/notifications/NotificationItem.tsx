"use client";

import React from "react";
import Link from "next/link";
import { Tooltip } from "antd";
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
  const isUnread = !notification.is_read;
  const actor = getNotificationActor(notification);
  const badge = getNotificationTypeBadge(notification.type);
  const deepLink = resolveNotificationDeepLink(notification);

  const handleDeepLinkClick = (e: React.MouseEvent) => {
    // Prevent opening modal when clicking direct deep link
    e.stopPropagation();
    if (isUnread && onMarkRead) {
      onMarkRead(notification.id);
    }
  };

  return (
    <div
      role={onOpen ? "button" : undefined}
      tabIndex={onOpen ? 0 : undefined}
      onClick={() => onOpen?.(notification)}
      onKeyDown={(event) => {
        if (!onOpen) return;
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          onOpen(notification);
        }
      }}
      className={`rounded-lg p-4 shadow-none flex flex-col sm:flex-row sm:items-center justify-between gap-4 transition-all duration-200 border ${
        onOpen ? "cursor-pointer" : ""
      } ${
        isUnread
          ? "bg-[#03182b] border-[#7ac925]/40 hover:border-[#7ac925]/70 shadow-[0_0_12px_rgba(122,201,37,0.06)]"
          : "bg-[#021322]/80 border-dark-borderLight/60 hover:border-dark-borderLight hover:bg-[#031627]"
      }`}
    >
      <div className="flex items-start sm:items-center gap-3.5 min-w-0 flex-1">
        {/* User Profile Picture or Initials Avatar with small border radius */}
        <div className="relative shrink-0">
          {actor.userId ? (
            <Link
              href={`/users/${actor.userId}`}
              onClick={handleDeepLinkClick}
              title={`View ${actor.name}'s profile`}
              className="block group"
            >
              <div
                className={`w-11 h-11 rounded-md overflow-hidden border flex items-center justify-center transition-transform group-hover:scale-105 ${
                  actor.profilePicture
                    ? "border-dark-borderLight group-hover:border-primary-lime bg-[#041d33]"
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
            </Link>
          ) : (
            <div
              className={`w-11 h-11 rounded-md overflow-hidden border flex items-center justify-center ${
                actor.profilePicture
                  ? "border-dark-borderLight bg-[#041d33]"
                  : "border-[#7ac925]/30 bg-gradient-to-tr from-[#082e4a] to-[#0d416b] text-primary-lime font-bold text-sm"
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
          )}

          {/* Unread indicator dot */}
          {isUnread && (
            <span
              className="absolute -top-1 -right-1 w-2.5 h-2.5 rounded-full bg-primary-lime ring-2 ring-[#021322]"
              aria-label="Unread notification"
            />
          )}
        </div>

        {/* Notification details */}
        <div className="min-w-0 flex-1 space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <h4 className="text-sm font-bold text-white tracking-wide truncate">
              {notification.title}
            </h4>

            {/* Category tag with small border radius */}
            <span
              className={`text-[10px] font-semibold px-2 py-0.5 rounded-md border ${badge.bgClass} ${badge.textClass} ${badge.borderClass}`}
            >
              {badge.label}
            </span>

            {isUnread && (
              <span className="text-[10px] font-bold text-primary-lime uppercase tracking-wider">
                New
              </span>
            )}
          </div>

          <p className="text-xs text-slate-300 leading-relaxed line-clamp-2">
            {notification.message}
          </p>

          {/* Deep link CTA Button if target data exists */}
          {deepLink && (
            <div className="pt-1">
              <Link
                href={deepLink.url}
                onClick={handleDeepLinkClick}
                className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-[#041c2e] hover:bg-[#072d4c] border border-primary-lime/40 hover:border-primary-lime text-primary-lime text-xs font-semibold transition-all group"
              >
                <span>{deepLink.label}</span>
                <span className="text-[11px] group-hover:translate-x-0.5 transition-transform">
                  →
                </span>
              </Link>
            </div>
          )}
        </div>
      </div>

      {/* Right side: Timestamp & Delete action */}
      <div className="flex items-center justify-between sm:justify-end gap-3 shrink-0 pt-2 sm:pt-0 border-t sm:border-t-0 border-dark-borderLight/40">
        <Tooltip title={formatDateTime(notification.created_at)}>
          <span className="text-[11px] font-medium text-slate-400 whitespace-nowrap">
            {timeAgo(notification.created_at)}
          </span>
        </Tooltip>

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
              className="p-1.5 rounded-md text-slate-400 hover:text-[#ff5252] hover:bg-[#3d161a]/60 border border-transparent hover:border-[#ff5252]/40 transition-colors disabled:opacity-40"
            >
              <svg
                width="15"
                height="15"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <polyline points="3 6 5 6 21 6" />
                <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" />
              </svg>
            </button>
          </Tooltip>
        )}
      </div>
    </div>
  );
}
