"use client";

import React, { useState } from "react";
import { Table } from "antd";
import type { ColumnsType } from "antd/es/table";
import Link from "next/link";
import Image from "next/image";
import { WarningToaster } from "@/components/toaster";
import { AdvertisementItem } from "@/types";
import { MOCK_ADVERTISEMENTS } from "@/constants/mockData";

export default function AdvertisementPage() {
  const [advertisements, setAdvertisements] = useState<AdvertisementItem[]>(MOCK_ADVERTISEMENTS);
  const [toasterOpen, setToasterOpen] = useState(false);
  const [selectedAdId, setSelectedAdId] = useState("");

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
    { title: "Sl", dataIndex: "sl", key: "sl", render: (text) => <span className="font-bold text-white text-xs">{text}</span> },
    {
      title: "Banner",
      dataIndex: "bannerUrl",
      key: "banner",
      align: "center",
      render: (url) => (
        <div className="w-14 h-9 rounded-lg border border-dark-borderLight overflow-hidden relative bg-[#09263e] mx-auto">
          <Image src={url} alt="Ad Banner" fill className="object-cover" />
        </div>
      ),
    },
    { title: "Schedule", dataIndex: "schedule", key: "schedule", align: "center", render: (text) => <span className="text-slate-300 text-xs">{text}</span> },
    { title: "Status", dataIndex: "status", key: "status", align: "center", render: (status) => renderStatusBadge(status) },
    {
      title: "Actions",
      key: "actions",
      align: "right",
      render: (_, record) => (
        <div className="flex items-center justify-end gap-2">
          <Link href={`/advertisement/${record.id}`} className="w-8 h-8 rounded-lg bg-[#082e1d] border border-[#0e5c38] text-[#2ce67a] flex items-center justify-center hover:scale-105 transition-transform" title="View Details">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z" /><circle cx="12" cy="12" r="3" /></svg>
          </Link>
          <Link href={`/advertisement/edit/${record.id}`} className="w-8 h-8 rounded-lg bg-[#082a44] border border-[#0d4773] text-[#38bdf8] flex items-center justify-center hover:scale-105 transition-transform" title="Edit Advertisement">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7" /><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z" /></svg>
          </Link>
          <button onClick={() => handleDeleteClick(record.id)} className="w-8 h-8 rounded-lg bg-[#380d16] border border-[#631422] text-[#ef4444] flex items-center justify-center hover:scale-105 transition-transform cursor-pointer" title="Delete Advertisement">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><polyline points="3 6 5 6 21 6" /><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" /></svg>
          </button>
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-bold text-white flex items-center gap-2">
          <span className="flex items-center justify-center cursor-pointer hover:opacity-80 transition-opacity"><Image src="/back-array.svg" alt="Back" width={32} height={32} className="w-8 h-8" /></span> Advertisement
        </h1>
      </div>
      <div className="bg-dark-card border border-dark-borderLight rounded-2xl p-5 shadow-none">
        <div className="overflow-x-auto">
          <Table
            columns={columns}
            dataSource={advertisements}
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
        onConfirm={handleConfirmDelete}
        title="Delete Advertisement !"
        message="Are you sure you want to delete this advertisement? This action is permanent and cannot be undone."
      />
    </div>
  );
}
