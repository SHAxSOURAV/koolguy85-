"use client";

import React from "react";
import Link from "next/link";
import { Table } from "antd";
import type { ColumnsType } from "antd/es/table";
import { DashboardUser } from "@/types";
import { MOCK_RECENT_USERS } from "@/constants/mockData";
import UserAvatar from "@/components/common/UserAvatar";
import StatusBadge from "@/components/common/StatusBadge";
import UserActionButtons from "@/components/dashboard/UserActionButtons";

export default function RecentUsersTable() {
  const columns: ColumnsType<DashboardUser> = [
    {
      title: "User Name",
      dataIndex: "name",
      key: "name",
      align: "start",
      render: (text, record) => (
        <Link href={`/users/${record.id}`} className="flex items-center gap-3 hover:text-primary-lime transition-colors">
          <UserAvatar name={record.name} size="sm" />
          <span className="font-semibold text-white hover:text-primary-lime">{text}</span>
        </Link>
      ),
    },
    {
      title: "Email",
      dataIndex: "email",
      key: "email",
      align: "start",
      render: (text) => <span className="text-slate-300 text-sm">{text}</span>,
    },
    {
      title: "Joined On",
      dataIndex: "joinedOn",
      key: "joinedOn",
      align: "start",
      render: (text) => <span className="text-slate-400 text-sm">{text}</span>,
    },
    {
      title: "Status",
      dataIndex: "status",
      key: "status",
      align: "start",
      render: (status) => <StatusBadge status={status} />,
    },
    {
      title: "Actions",
      key: "actions",
      align: "start",
      width: 110,
      render: (_, record) => <UserActionButtons userId={record.id} />,
    },
  ];

  return (
    <div className="bg-dark-card border border-dark-borderLight rounded-2xl p-5  shadow-none">
      <div className="flex items-center justify-between pb-4 border-b border-dark-border/40 mb-4">
        <h3 className="text-base font-bold text-white tracking-wide">
          Recently joined users
        </h3>
        <Link
          href="/users"
          className="text-xs font-bold text-primary-lime hover:underline "
        >
          View All
        </Link>
      </div>

      <div className="overflow-x-auto">
        <Table
          columns={columns}
          dataSource={MOCK_RECENT_USERS}
          rowKey="id"
          pagination={false}
          className="table-border-dividers w-full min-w-[600px]"
        />
      </div>
    </div>
  );
}
