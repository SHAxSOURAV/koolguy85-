"use client";

import React, { useState } from "react";
import Image from "next/image";
import { useRouter } from "next/navigation";
import { Select, Table } from "antd";
import type { ColumnsType } from "antd/es/table";
import Link from "next/link";
import UserAvatar from "@/components/common/UserAvatar";
import { SupportTicketItem } from "@/types";
import { MOCK_HELP_SUPPORT_TICKETS } from "@/constants/mockData";

export default function HelpSupportPage() {
  const router = useRouter();
  const [statusFilter, setStatusFilter] = useState("all");

  const filteredTickets = statusFilter === "all"
    ? MOCK_HELP_SUPPORT_TICKETS
    : MOCK_HELP_SUPPORT_TICKETS.filter((ticket) => ticket.status === statusFilter);

  const columns: ColumnsType<SupportTicketItem> = [
    {
      title: "Users Info",
      key: "userInfo",
      align: "start",
      render: (_, record) => (
        <div className="flex items-center gap-3">
          <UserAvatar name={record.name} size="sm" />
          <div className="flex flex-col">
            <span className="font-semibold text-white text-xs">{record.name}</span>
            <span className="text-slate-400 text-[11px]">{record.email}</span>
          </div>
        </div>
      ),
    },
    {
      title: "Contact Reason",
      dataIndex: "contactReason",
      key: "contactReason",
      align: "start",
      render: (text) => <span className="text-slate-300 text-xs">{text}</span>,
    },
    {
      title: "Submitted On",
      dataIndex: "submittedOn",
      key: "submittedOn",
      align: "start",
      render: (text) => <span className="text-slate-300 text-xs">{text}</span>,
    },
    {
      title: "Status",
      dataIndex: "status",
      key: "status",
      align: "start",
      render: (status) =>
        status === "Resolved" ? (
          <span className="px-3 py-1 rounded-full text-xs font-semibold bg-[#062e19] text-[#2ce67a] border border-[#2ce67a]/30">
            Resolved
          </span>
        ) : (
          <span className="px-3 py-1 rounded-full text-xs font-semibold bg-[#2a2408] text-[#eab308] border border-[#eab308]/30">
            To Do
          </span>
        ),
    },
    {
      title: "Actions",
      key: "actions",
      align: "start",
      width: 90,
      render: (_, record) => (
        <div className="flex items-center justify-start">
          <Link
            href={`/help-support/${record.id}`}
            className="table-eye-action w-9 h-9 text-[#2ce67a] flex items-center justify-center transition-colors"
            title="View Details"
          >
            <Image src="/eye.svg" alt="View Ticket" width={16} height={16} />
          </Link>
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-bold text-white flex items-center gap-2">
          <span onClick={() => router.back()} className="flex items-center justify-center cursor-pointer hover:opacity-80 transition-opacity"><Image src="/back-array.svg" alt="Back" width={32} height={32} className="w-8 h-8" /></span> Help & support
        </h1>
        <Select
          value={statusFilter}
          onChange={setStatusFilter}
          className="w-44 !h-10"
          options={[
            { value: "all", label: "Filter by Status" },
            { value: "To Do", label: "To Do" },
            { value: "Resolved", label: "Resolved" },
          ]}
        />
      </div>

      <div className="bg-dark-card border border-dark-borderLight rounded-2xl p-5 shadow-none">
        <div className="overflow-x-auto">
          <Table
            columns={columns}
            dataSource={filteredTickets}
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
    </div>
  );
}
