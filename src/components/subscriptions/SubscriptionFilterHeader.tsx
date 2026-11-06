"use client";

import React from "react";
import Image from "next/image";
import { useRouter } from "next/navigation";
import { Select, Input } from "antd";
import { SearchIcon } from "@/components/icons/HeaderIcons";
import CustomButton from "@/components/common/CustomButton";

export type SubscriptionStatusFilterType =
  | "all"
  | "active"
  | "trial"
  | "expired"
  | "refunded"
  | "lifetime"
  | "none";

const STATUS_OPTIONS: { value: SubscriptionStatusFilterType; label: string }[] = [
  { value: "all", label: "All Users" },
  { value: "active", label: "Active Subscribers" },
  { value: "trial", label: "14-Day Free Trial" },
  { value: "expired", label: "Expired / Past Due" },
  { value: "refunded", label: "Refunded Users" },
  { value: "lifetime", label: "Lifetime VIP" },
  { value: "none", label: "No Subscription" },
];

interface SubscriptionFilterHeaderProps {
  searchTerm: string;
  onSearchChange: (term: string) => void;
  statusFilter: SubscriptionStatusFilterType;
  onStatusFilterChange: (status: SubscriptionStatusFilterType) => void;
  onOpenGrantModal: () => void;
  onRefresh: () => void;
  isRefreshing?: boolean;
}

export default function SubscriptionFilterHeader({
  searchTerm,
  onSearchChange,
  statusFilter,
  onStatusFilterChange,
  onOpenGrantModal,
  onRefresh,
  isRefreshing,
}: SubscriptionFilterHeaderProps) {
  const router = useRouter();

  return (
    <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-6">
      {/* Back button & Page Title */}
      <button
        onClick={() => router.back()}
        className="flex items-center gap-2 text-xl font-bold text-white hover:text-primary-lime transition-colors"
      >
        <span className="flex items-center justify-center cursor-pointer hover:opacity-80 transition-opacity">
          <Image src="/back-array.svg" alt="Back" width={32} height={32} className="w-8 h-8" />
        </span>
        <span>Subscriptions</span>
      </button>

      {/* Filter, Search & Action Button */}
      <div className="flex items-center gap-3 flex-wrap">
        <Select<SubscriptionStatusFilterType>
          value={statusFilter}
          onChange={onStatusFilterChange}
          className="w-48 !h-10 !bg-[#021424] !border-[#0a3452] !rounded-full text-xs"
          popupClassName="!bg-[#041c2e] !border !border-dark-borderLight !rounded-xl"
          options={STATUS_OPTIONS}
        />

        <Input
          placeholder="Search by name, username or email"
          prefix={<SearchIcon className="w-4 h-4 text-slate-400 mr-2 shrink-0" />}
          value={searchTerm}
          onChange={(e) => onSearchChange(e.target.value)}
          allowClear
          className="w-72 !h-10 !bg-[#021424] !border-[#0a3452] !text-white !rounded-full px-4 placeholder:!text-slate-500 text-xs flex items-center"
        />

        <button
          onClick={onRefresh}
          disabled={isRefreshing}
          title="Refresh Data"
          className="w-10 h-10 rounded-full bg-[#021424] border border-[#0a3452] text-slate-300 hover:text-white hover:border-primary-lime transition-colors flex items-center justify-center shrink-0"
        >
          <svg
            className={`w-4 h-4 ${isRefreshing ? "animate-spin text-primary-lime" : ""}`}
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
          >
            <path d="M21.5 2v6h-6M21.34 15.57a10 10 0 1 1-.57-8.38l5.67-5.67" />
          </svg>
        </button>

        <CustomButton
          title="Grant VIP"
          function={onOpenGrantModal}
          variant="primary"
          className="!h-10 !py-2 !px-5 !rounded-full text-xs font-bold shrink-0"
        />
      </div>
    </div>
  );
}
