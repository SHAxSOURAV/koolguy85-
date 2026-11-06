"use client";

import React from "react";
import { Table } from "antd";
import type { ColumnsType } from "antd/es/table";
import UserAvatar from "@/components/common/UserAvatar";
import UserActionButtons from "@/components/dashboard/UserActionButtons";
import type { TripJoinedMember } from "@/types/content";
import { formatDateTime } from "@/utils/datetime";

interface ConfirmedBuddiesTableProps {
  joinedMembers?: TripJoinedMember[];
}

export default function ConfirmedBuddiesTable({
  joinedMembers = [],
}: ConfirmedBuddiesTableProps) {
  const columns: ColumnsType<TripJoinedMember> = [
    {
      title: "User Name",
      key: "name",
      render: (_, record) => {
        const name = record.name || record.username || "Angler";
        return (
          <div className="flex items-center gap-3">
            <UserAvatar name={name} size="sm" src={record.profile_picture} />
            <span className="font-semibold text-white text-xs">{name}</span>
          </div>
        );
      },
    },
    {
      title: "Joined On",
      key: "joinedOn",
      align: "start",
      render: (_, record) => (
        <span className="text-slate-400 text-xs">
          {record.joined_at ? formatDateTime(record.joined_at) : "—"}
        </span>
      ),
    },
    {
      title: "Status",
      key: "status",
      align: "start",
      render: (_, record) => {
        const status = record.status || "Joined";
        return (
          <span className="px-2 py-0.5 text-[10px] font-bold rounded-full bg-[#0c4728]/80 text-[#2ce67a] border border-[#16693d] uppercase tracking-wider">
            {status}
          </span>
        );
      },
    },
    {
      title: "Actions",
      key: "actions",
      align: "start",
      render: (_, record) => <UserActionButtons userId={record.user_id} />,
    },
  ];

  return (
    <div className="bg-dark-card border border-dark-borderLight rounded-2xl p-5 shadow-none overflow-x-auto">
      <h3 className="text-sm font-bold text-white mb-4 pb-3 border-b border-dark-border/60">
        Confirmed Buddies ({joinedMembers.length})
      </h3>
      <Table
        columns={columns}
        dataSource={joinedMembers}
        rowKey={(record) => record.user_id}
        pagination={false}
        locale={{
          emptyText: (
            <div className="py-6 text-center text-slate-400 text-xs">
              No confirmed buddies have joined this trip yet.
            </div>
          ),
        }}
        className="w-full min-w-[500px]"
      />
    </div>
  );
}
