"use client";

import React from "react";
import Image from "next/image";
import { Segmented, Select, Input } from "antd";
import { useRouter } from "next/navigation";
import { SearchIcon } from "@/components/icons/HeaderIcons";
import type { VerificationStatus } from "@/types/verification";

/** "all" is UI-only; the rest are the API's documented status values. */
export type VerificationStatusFilter = "all" | VerificationStatus;

const STATUS_OPTIONS: { value: VerificationStatusFilter; label: string }[] = [
  { value: "all", label: "Filter by Status" },
  { value: "pending_admin_approval", label: "Pending Approval" },
  { value: "draft", label: "Draft" },
  { value: "approved", label: "Approved" },
  { value: "rejected", label: "Rejected" },
];

interface VerificationFilterHeaderProps {
  searchTerm: string;
  onSearchChange: (term: string) => void;
  statusFilter: VerificationStatusFilter;
  onStatusFilterChange: (status: VerificationStatusFilter) => void;
  showHidden: boolean;
  onShowHiddenChange: (showHidden: boolean) => void;
}

export default function VerificationFilterHeader({
  searchTerm,
  onSearchChange,
  statusFilter,
  onStatusFilterChange,
  showHidden,
  onShowHiddenChange,
}: VerificationFilterHeaderProps) {
  const router = useRouter();

  return (
    <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-6 ">
      <button
        onClick={() => router.back()}
        className="flex items-center gap-2 text-xl font-bold text-white hover:text-primary-lime transition-colors"
      >
        <span className="flex items-center justify-center cursor-pointer hover:opacity-80 transition-opacity">
          <Image src="/back-array.svg" alt="Back" width={32} height={32} className="w-8 h-8" />
        </span>
        <span>Verification</span>
      </button>

      <div className="flex flex-wrap items-center gap-3">
        <Segmented
          value={showHidden ? "hidden" : "active"}
          onChange={(value) => onShowHiddenChange(value === "hidden")}
          options={[
            { value: "active", label: "Review Queue" },
            { value: "hidden", label: "Hidden" },
          ]}
        />

        <Select<VerificationStatusFilter>
          value={statusFilter}
          onChange={onStatusFilterChange}
          className="w-44 !h-10 !bg-[#021424] !border-[#0a3452] !rounded-full text-xs"
          options={STATUS_OPTIONS}
        />

        <Input
          placeholder="Search this page"
          prefix={<SearchIcon className="w-4 h-4 text-slate-400 mr-2 shrink-0" />}
          value={searchTerm}
          onChange={(e) => onSearchChange(e.target.value)}
          allowClear
          className="w-56 !h-10 !bg-[#021424] !border-[#0a3452] !text-white !rounded-full px-4 placeholder:!text-slate-500 text-xs flex items-center"
        />
      </div>
    </div>
  );
}
