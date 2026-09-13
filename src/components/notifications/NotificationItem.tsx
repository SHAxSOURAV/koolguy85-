"use client";

import React from "react";
import { Tooltip } from "antd";
import { NotifyIcon } from "@/components/icons/ActionIcons";
import type { AdminNotification } from "@/types/notification";
import { formatDateTime, timeAgo } from "@/utils/datetime";

interface NotificationItemProps {
  notification: AdminNotification;
  onOpen?: (notification: AdminNotification) => void;
  onDelete?: (notification: AdminNotification) => void;
  disabled?: boolean;
}

export default function NotificationItem({
  notification,
  onOpen,
  onDelete,
  disabled = false,
}: NotificationItemProps) {
  const isUnread = !notification.is_read;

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
      className={`rounded-2xl p-5 shadow-none flex items-start justify-between gap-4 transition-all ${
        onOpen ? "cursor-pointer" : ""
      } ${
        isUnread
          ? "bg-dark-card border border-primary-lime/40 hover:border-primary-lime/70"
          : "bg-dark-card/60 border border-dark-borderLight hover:border-dark-borderLight/80"
      }`}
    >
      <div className="flex items-start gap-4 min-w-0">
        <div
          className={`w-12 h-12 rounded-xl bg-[#082e4a] border flex items-center justify-center shrink-0 mt-0.5 ${
            isUnread ? "border-[#7ac925]/30" : "border-dark-borderLight"
          }`}
        >
          <NotifyIcon
            className={`w-5 h-5 ${isUnread ? "text-primary-lime" : "text-slate-400"}`}
            size={20}
          />
        </div>
        <div className="min-w-0">
          <h4 className="text-base font-bold text-white tracking-wide flex items-center gap-2">
            <span className="truncate">{notification.title}</span>
            {isUnread && (
              <span
                className="w-2 h-2 rounded-full bg-primary-lime shrink-0"
                aria-label="Unread"
              />
            )}
          </h4>
          <p className="text-xs text-slate-300 mt-1 leading-relaxed">
            {notification.message}
          </p>
        </div>
      </div>

      <div className="flex items-center gap-3 shrink-0">
        <Tooltip title={formatDateTime(notification.created_at)}>
          <span className="text-[11px] font-semibold text-slate-400 whitespace-nowrap">
            {timeAgo(notification.created_at)}
          </span>
        </Tooltip>

        {onDelete && (
          <Tooltip title="Delete notification">
            <button
              type="button"
              disabled={disabled}
              onClick={(event) => {
                // Never let the delete bubble up into the open handler.
                event.stopPropagation();
                onDelete(notification);
              }}
              aria-label="Delete notification"
              className="p-1.5 rounded-lg text-slate-500 hover:text-[#ff5252] hover:bg-[#3d161a]/60 transition-colors disabled:opacity-40"
            >
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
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
