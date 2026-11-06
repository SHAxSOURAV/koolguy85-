import React from "react";
import { UserStatus } from "@/types";

interface StatusBadgeProps {
  status: UserStatus;
  className?: string;
  /** Overrides the visible text while keeping `status` as the colour key. */
  label?: string;
}

export default function StatusBadge({ status, className = "", label }: StatusBadgeProps) {
  const getBadgeStyle = () => {
    switch (status) {
      case "Active":
      case "Approved":
        return "bg-[#0c4728]/70 text-[#2ce67a] border border-[#16693d]";
      case "Blocked":
      case "Rejected":
        return "bg-[#3d161a]/70 text-[#ff5252] border border-[#7a2228]";
      case "Pending":
        return "bg-[#42330b]/70 text-[#eab308] border border-[#71540f]";
      default:
        return "bg-dark-hover text-white border border-dark-borderLight";
    }
  };

  return (
    <span
      className={`inline-flex items-center justify-center px-3 py-1 text-xs font-semibold rounded-full shadow-none ${getBadgeStyle()} ${className}`}
    >
      {label ?? status}
    </span>
  );
}
