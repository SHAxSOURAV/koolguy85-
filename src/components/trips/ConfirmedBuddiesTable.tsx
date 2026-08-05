"use client";

import React from "react";
import { Table } from "antd";
import type { ColumnsType } from "antd/es/table";
import UserAvatar from "@/components/common/UserAvatar";
import UserActionButtons from "@/components/dashboard/UserActionButtons";
import { DashboardUser } from "@/types";
import { MOCK_RECENT_USERS } from "@/constants/mockData";

export default function ConfirmedBuddiesTable() {
  const columns: ColumnsType<DashboardUser> = [
    {
      title: "User Name",
      dataIndex: "name",
      key: "name",
      render: (text, record) => (
        <div className="flex items-center gap-3">
          <UserAvatar name={record.name} size="sm" />
          <span className="font-semibold text-white text-xs">{text}</span>
        </div>
      ),
    },
    {
      title: "Email",
      dataIndex: "email",
      key: "email",
      align: "center",
      render: (text) => <span className="text-slate-300 text-xs">{text}</span>,
    },
    {
      title: "Joined On",
      dataIndex: "joinedOn",
      key: "joinedOn",
      align: "center",
      render: (text) => <span className="text-slate-400 text-xs">{text}</span>,
    },
    {
      title: "Status",
      key: "status",
      align: "center",
      render: () => (
        <span className="px-2 py-0.5 text-[10px] font-bold rounded-full bg-[#0c4728]/80 text-[#2ce67a] border border-[#16693d]">
          Verified
        </span>
      ),
    },
    {
      title: "Actions",
      key: "actions",
      align: "right",
      render: (_, record) => <UserActionButtons userId={record.id} />,
    },
  ];

  return (
    <div className="bg-dark-card border border-dark-borderLight rounded-2xl p-5  shadow-none overflow-x-auto">
      <h3 className="text-sm font-bold text-white mb-4 pb-3 border-b border-dark-border/60">
        Confirmed Buddies
      </h3>
      <Table
        columns={columns}
        dataSource={MOCK_RECENT_USERS}
        rowKey="id"
        pagination={false}
        className="w-full min-w-[650px]"
      />
    </div>
  );
}
