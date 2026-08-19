"use client";

import React, { useState } from "react";
import { Select, Table } from "antd";
import type { ColumnsType } from "antd/es/table";
import Image from "next/image";
import { useRouter } from "next/navigation";
import { WarningToaster } from "@/components/toaster";
import { AdvertisementItem } from "@/types";
import { MOCK_ADVERTISEMENTS } from "@/constants/mockData";
import AdvertisementActionButtons from "@/components/advertisement/AdvertisementActionButtons";
import CustomButton from "@/components/common/CustomButton";

export default function AdvertisementPage() {
  const router = useRouter();
  const [advertisements, setAdvertisements] = useState<AdvertisementItem[]>(MOCK_ADVERTISEMENTS);
  const [toasterOpen, setToasterOpen] = useState(false);
  const [selectedAdId, setSelectedAdId] = useState("");
  const [statusFilter, setStatusFilter] = useState("all");

  const filteredAdvertisements = statusFilter === "all"
    ? advertisements
    : advertisements.filter((item) => item.status === statusFilter);

  const handleDeleteClick = (id: string) => {
    setSelectedAdId(id);
    setToasterOpen(true);
  };

  const handleConfirmDelete = () => {
    setAdvertisements((prev) => prev.filter((item) => item.id !== selectedAdId));
    setToasterOpen(false);
  };

  const renderStatusBadge = (status: string) => {
    if (status === "Scheduled" || status === "To Do") {
      return <span className="px-3 py-1 rounded-full text-xs font-semibold bg-[#2a2408] text-[#eab308] border border-[#eab308]/30">Scheduled</span>;
    }
    if (status === "Active") {
      return <span className="px-3 py-1 rounded-full text-xs font-semibold bg-[#062e19] text-[#2ce67a] border border-[#2ce67a]/30">Active</span>;
    }
    return <span className="px-3 py-1 rounded-full text-xs font-semibold bg-[#2a0c10] text-[#ef4444] border border-[#ef4444]/30">Expired</span>;
  };

  const columns: ColumnsType<AdvertisementItem> = [
    { title: "Sl", dataIndex: "sl", key: "sl", align: "start", render: (text) => <span className="font-bold text-white text-xs">{text}</span> },
    {
      title: "Banner",
      dataIndex: "bannerUrl",
      key: "banner",
      align: "start",
      render: (url) => (
        <div className="w-14 h-9 rounded-lg border border-dark-borderLight overflow-hidden relative bg-[#09263e]">
          <Image src={url} alt="Ad Banner" fill className="object-cover" />
        </div>
      ),
    },
    { title: "Schedule", dataIndex: "schedule", key: "schedule", align: "start", render: (text) => <span className="text-slate-300 text-xs">{text}</span> },
    { title: "Status", dataIndex: "status", key: "status", align: "start", render: (status) => renderStatusBadge(status) },
    {
      title: "Actions",
      key: "actions",
      align: "start",
      width: 150,
      render: (_, record) => (
        <AdvertisementActionButtons advertisementId={record.id} onDelete={handleDeleteClick} />
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-bold text-white flex items-center gap-2">
          <span onClick={() => router.back()} className="flex items-center justify-center cursor-pointer hover:opacity-80 transition-opacity"><Image src="/back-array.svg" alt="Back" width={32} height={32} className="w-8 h-8" /></span> Advertisement
        </h1>
        <div className="flex items-center gap-4">
          <Select
            value={statusFilter}
            onChange={setStatusFilter}
            className="w-44 !h-10"
            options={[
              { value: "all", label: "Filter by Status" },
              { value: "Scheduled", label: "Scheduled" },
              { value: "Active", label: "Active" },
              { value: "Expired", label: "Expired" },
            ]}
          />
          <CustomButton
            title="Add New"
            href="/advertisement/create"
            variant="primary"
            icon={
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <circle cx="12" cy="12" r="9" />
                <path d="M12 8v8M8 12h8" />
              </svg>
            }
            className="!h-10 !py-0 !px-6 font-bold"
          />
        </div>
      </div>
      <div className="bg-dark-card border border-dark-borderLight rounded-2xl overflow-hidden shadow-none">
        <div className="overflow-x-auto">
          <Table
            columns={columns}
            dataSource={filteredAdvertisements}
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
        onConfirm={handleConfirmDelete}
        title="Delete Advertisement !"
        message="Are you sure you want to delete this advertisement? This action is permanent and cannot be undone."
      />
    </div>
  );
}
