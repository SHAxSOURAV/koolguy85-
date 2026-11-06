"use client";

import React from "react";
import Link from "next/link";
import type { ColumnsType } from "antd/es/table";
import UserAvatar from "@/components/common/UserAvatar";
import StatusBadge from "@/components/common/StatusBadge";
import UserActionButtons from "@/components/dashboard/UserActionButtons";
import type { AdminUserListItem } from "@/types/admin";
import { formatJoinedOn, getUserDisplayName, getUserHandle, toUserStatus } from "@/utils/user";

interface BuildColumnsOptions {
  onToggleBlock?: (user: AdminUserListItem) => void;
  onToggleHidden?: (user: AdminUserListItem) => void;
  busyUserId?: string | null;
}

/**
 * Single source of truth for the user table shape — shared by the dashboard
 * widget and the full user-management page so they can never drift apart.
 */
export function buildUserColumns({
  onToggleBlock,
  onToggleHidden,
  busyUserId,
}: BuildColumnsOptions = {}): ColumnsType<AdminUserListItem> {
  return [
    {
      title: "User Name",
      dataIndex: "full_name",
      key: "name",
      align: "start",
      render: (_value, record) => {
        const name = getUserDisplayName(record);
        const handle = getUserHandle(record);
        return (
          <Link href={`/users/${record.id}`} className="flex items-center gap-3 group">
            <UserAvatar name={name} size="sm" src={record.profile_picture || undefined} />
            <div className="flex flex-col min-w-0">
              <span className="font-semibold text-white group-hover:text-primary-lime transition-colors leading-tight truncate">
                {name}
              </span>
              {handle && handle !== "—" && (
                <span className="text-xs text-slate-400 group-hover:text-slate-300 transition-colors leading-tight truncate">
                  {handle}
                </span>
              )}
            </div>
          </Link>
        );
      },
    },
    {
      title: "Email",
      dataIndex: "email",
      key: "email",
      align: "start",
      render: (text: string) => <span className="text-slate-300 text-xs">{text}</span>,
    },
    {
      title: "Joined On",
      key: "joinedOn",
      align: "start",
      render: (_value, record) => (
        <span className="text-[#94a3b8] text-xs">{formatJoinedOn(record)}</span>
      ),
    },
    {
      title: "Status",
      key: "status",
      align: "start",
      render: (_value, record) => <StatusBadge status={toUserStatus(record)} />,
    },
    {
      title: "Actions",
      key: "actions",
      align: "start",
      width: 150,
      render: (_value, record) => (
        <UserActionButtons
          userId={record.id}
          isBlocked={Boolean(record.is_blocked)}
          isHidden={Boolean(record.is_hidden)}
          disabled={busyUserId === record.id}
          onBlock={onToggleBlock ? () => onToggleBlock(record) : undefined}
          onToggleHidden={onToggleHidden ? () => onToggleHidden(record) : undefined}
        />
      ),
    },
  ];
}
