"use client";

import React, { useState } from "react";
import { Table } from "antd";
import type { ColumnsType } from "antd/es/table";
import Link from "next/link";
import UserAvatar from "@/components/common/UserAvatar";
import StatusBadge from "@/components/common/StatusBadge";
import UserActionButtons from "@/components/dashboard/UserActionButtons";
import UsersFilterHeader from "@/components/users/UsersFilterHeader";
import { WarningToaster } from "@/components/toaster";
import { DashboardUser } from "@/types";
import { MOCK_RECENT_USERS } from "@/constants/mockData";

export default function UsersPage() {
  const [users, setUsers] = useState<DashboardUser[]>(MOCK_RECENT_USERS);
  const [searchTerm, setSearchTerm] = useState("");
  const [statusFilter, setStatusFilter] = useState("all");
  const [selectedUser, setSelectedUser] = useState<DashboardUser | null>(null);
  const [toasterOpen, setToasterOpen] = useState(false);

  const filteredUsers = users.filter((u) => {
    const matchesSearch =
      u.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
      u.email.toLowerCase().includes(searchTerm.toLowerCase());
    const matchesStatus = statusFilter === "all" || u.status === statusFilter;
    return matchesSearch && matchesStatus;
  });

  const handleBlockClick = (user: DashboardUser) => {
    setSelectedUser(user);
    setToasterOpen(true);
  };

  const handleConfirmToggleBlock = () => {
    if (selectedUser) {
      setUsers((prev) =>
        prev.map((u) =>
          u.id === selectedUser.id
            ? { ...u, status: u.status === "Blocked" ? "Active" : "Blocked" }
            : u
        )
      );
    }
    setToasterOpen(false);
  };

  const columns: ColumnsType<DashboardUser> = [
    {
      title: "User Name",
      dataIndex: "name",
      key: "name",
      align: "start",
      render: (text, record) => (
        <Link href={`/users/${record.id}`} className="flex items-center gap-3 group">
          <UserAvatar name={record.name} size="sm" />
          <span className="font-semibold text-white group-hover:text-primary-lime transition-colors">
            {text}
          </span>
        </Link>
      ),
    },
    {
      title: "Email",
      dataIndex: "email",
      key: "email",
      align: "start",
      render: (text) => <span className="text-slate-300 text-xs">{text}</span>,
    },
    {
      title: "Joined On",
      dataIndex: "joinedOn",
      key: "joinedOn",
      align: "start",
      render: (text) => <span className="text-[#94a3b8] text-xs">{text}</span>,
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
      render: (_, record) => (
        <UserActionButtons
          userId={record.id}
          onBlock={() => handleBlockClick(record)}
        />
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <UsersFilterHeader
        searchTerm={searchTerm}
        onSearchChange={setSearchTerm}
        statusFilter={statusFilter}
        onStatusFilterChange={setStatusFilter}
      />

      <div className="bg-dark-card border border-dark-borderLight rounded-2xl p-5 shadow-none">
        <div className="overflow-x-auto">
          <Table
            columns={columns}
            dataSource={filteredUsers}
            rowKey="id"
            pagination={{
              pageSize: 9,
              position: ["bottomCenter"],
              showSizeChanger: false,
            }}
            className="table-border-dividers w-full min-w-[650px]"
          />
        </div>
      </div>

      <WarningToaster
        isOpen={toasterOpen}
        onClose={() => setToasterOpen(false)}
        onConfirm={handleConfirmToggleBlock}
        title={selectedUser?.status === "Blocked" ? "Unblock Account !" : "Block Account !"}
        message={
          selectedUser?.status === "Blocked"
            ? "Are you sure you want to unblock this account? The user will regain access to the platform."
            : "Are you sure you want to block this account? The user will no longer be able to log in or access the platform."
        }
      />
    </div>
  );
}
