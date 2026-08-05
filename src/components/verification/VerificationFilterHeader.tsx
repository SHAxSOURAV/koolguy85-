"use client";

import React from "react";
import Image from "next/image";
import { Select, Input } from "antd";
import { SearchIcon } from "@/components/icons/HeaderIcons";
import { useRouter } from "next/navigation";

interface VerificationFilterHeaderProps {
  searchTerm: string;
  onSearchChange: (term: string) => void;
  statusFilter: string;
  onStatusFilterChange: (status: string) => void;
}

export default function VerificationFilterHeader({
  searchTerm,
  onSearchChange,
  statusFilter,
  onStatusFilterChange,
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

      <div className="flex items-center gap-3">
        <Select
          value={statusFilter}
          onChange={onStatusFilterChange}
          className="w-44 !h-10 !bg-[#021424] !border-[#0a3452] !rounded-full text-xs"
          options={[
            { value: "all", label: "Filter by Status" },
            { value: "Approved", label: "Approved" },
            { value: "Rejected", label: "Rejected" },
            { value: "Pending", label: "Pending" },
            { value: "Active", label: "Active" },
          ]}
        />

        <Input
          placeholder="Search By Name"
          prefix={<SearchIcon className="w-4 h-4 text-slate-400 mr-2 shrink-0" />}
          value={searchTerm}
          onChange={(e) => onSearchChange(e.target.value)}
          className="w-56 !h-10 !bg-[#021424] !border-[#0a3452] !text-white !rounded-full px-4 placeholder:!text-slate-500 text-xs flex items-center"
        />
      </div>
    </div>
  );
}
