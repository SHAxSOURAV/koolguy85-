"use client";

import React, { useState } from "react";
import { Table } from "antd";
import type { ColumnsType } from "antd/es/table";
import Link from "next/link";
import UserAvatar from "@/components/common/UserAvatar";
import StatusBadge from "@/components/common/StatusBadge";
import VerificationFilterHeader from "@/components/verification/VerificationFilterHeader";
import VerificationActionButtons from "@/components/verification/VerificationActionButtons";
import { WarningToaster } from "@/components/toaster";
import { VerificationItem } from "@/types";
import { MOCK_VERIFICATIONS } from "@/constants/mockData";

export default function VerificationPage() {
  const [verifications, setVerifications] = useState<VerificationItem[]>(MOCK_VERIFICATIONS);
  const [searchTerm, setSearchTerm] = useState("");
  const [statusFilter, setStatusFilter] = useState("all");
  const [toasterOpen, setToasterOpen] = useState(false);
  const [toasterConfig, setToasterConfig] = useState({ title: "", message: "" });
  const [actionTarget, setActionTarget] = useState<{ id: string; status: "Approved" | "Rejected" } | null>(null);

  const filteredItems = verifications.filter((item) => {
    const matchesSearch = item.name.toLowerCase().includes(searchTerm.toLowerCase()) || item.email.toLowerCase().includes(searchTerm.toLowerCase());
    const matchesStatus = statusFilter === "all" || item.status === statusFilter;
    return matchesSearch && matchesStatus;
  });

  const handleApprove = (id: string, name: string) => {
    setActionTarget({ id, status: "Approved" });
    setToasterConfig({ title: "Approve Verification !", message: `Are you sure you want to approve verification for ${name}?` });
    setToasterOpen(true);
  };

  const handleReject = (id: string, name: string) => {
    setActionTarget({ id, status: "Rejected" });
    setToasterConfig({ title: "Reject Verification !", message: `Are you sure you want to reject verification for ${name}?` });
    setToasterOpen(true);
  };

  const handleConfirmAction = () => {
    if (actionTarget) {
      setVerifications((prev) =>
        prev.map((v) => (v.id === actionTarget.id ? { ...v, status: actionTarget.status } : v))
      );
    }
    setToasterOpen(false);
  };

  const columns: ColumnsType<VerificationItem> = [
    {
      title: "User Name",
      dataIndex: "name",
      key: "name",
      render: (text, record) => (
        <Link href={`/verification/${record.id}`} className="flex items-center gap-3 group">
          <UserAvatar name={record.name} size="sm" />
          <span className="font-semibold text-white group-hover:text-primary-lime transition-colors">{text}</span>
        </Link>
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
      render: (status) => <StatusBadge status={status} />,
    },
    {
      title: "Actions",
      key: "actions",
      align: "right",
      render: (_, record) => (
        <VerificationActionButtons
          userId={record.id}
          onApprove={() => handleApprove(record.id, record.name)}
          onReject={() => handleReject(record.id, record.name)}
        />
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <VerificationFilterHeader
        searchTerm={searchTerm}
        onSearchChange={setSearchTerm}
        statusFilter={statusFilter}
        onStatusFilterChange={setStatusFilter}
      />

      <div className="bg-dark-card border border-dark-borderLight rounded-2xl p-5 shadow-none">
        <div className="overflow-x-auto">
          <Table
            columns={columns}
            dataSource={filteredItems}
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

      <WarningToaster
        isOpen={toasterOpen}
        onClose={() => setToasterOpen(false)}
        onConfirm={handleConfirmAction}
        title={toasterConfig.title}
        message={toasterConfig.message}
      />
    </div>
  );
}
