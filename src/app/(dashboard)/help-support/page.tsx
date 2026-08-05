"use client";

import React from "react";
import Image from "next/image";
import { Table } from "antd";
import type { ColumnsType } from "antd/es/table";
import Link from "next/link";
import UserAvatar from "@/components/common/UserAvatar";
import { SupportTicketItem } from "@/types";
import { MOCK_HELP_SUPPORT_TICKETS } from "@/constants/mockData";

export default function HelpSupportPage() {
  const columns: ColumnsType<SupportTicketItem> = [
    {
      title: "Users Info",
      key: "userInfo",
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
      align: "center",
      render: (text) => <span className="text-slate-300 text-xs">{text}</span>,
    },
    {
      title: "Submitted On",
      dataIndex: "submittedOn",
      key: "submittedOn",
      align: "center",
      render: (text) => <span className="text-slate-300 text-xs">{text}</span>,
    },
    {
      title: "Status",
      dataIndex: "status",
      key: "status",
      align: "center",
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
      align: "right",
      render: (_, record) => (
        <div className="flex items-center justify-end">
          <Link
            href={`/help-support/${record.id}`}
            className="w-8 h-8 rounded-lg bg-[#082e1d] border border-[#0e5c38] text-[#2ce67a] flex items-center justify-center hover:scale-105 transition-transform"
            title="View Details"
          >
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z" /><circle cx="12" cy="12" r="3" /></svg>
          </Link>
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-bold text-white flex items-center gap-2">
          <span className="flex items-center justify-center cursor-pointer hover:opacity-80 transition-opacity"><Image src="/back-array.svg" alt="Back" width={32} height={32} className="w-8 h-8" /></span> Help & support
        </h1>
      </div>

      <div className="bg-dark-card border border-dark-borderLight rounded-2xl p-5 shadow-none">
        <div className="overflow-x-auto">
          <Table
            columns={columns}
            dataSource={MOCK_HELP_SUPPORT_TICKETS}
            rowKey="id"
            pagination={{
              pageSize: 9,
              position: ["bottomCenter"],
              itemRender: (page, type, originalElement) => {
                if (type === "prev") return <button className="w-8 h-8 rounded-lg bg-[#2ce67a]/20 border border-[#2ce67a]/40 text-[#2ce67a] flex items-center justify-center font-bold">‹</button>;
                if (type === "next") return <button className="w-8 h-8 rounded-lg bg-[#009ce3]/20 border border-[#009ce3]/40 text-[#009ce3] flex items-center justify-center font-bold">›</button>;
                return originalElement;
              },
            }}
            className="w-full min-w-[650px]"
          />
        </div>
      </div>
    </div>
  );
}
