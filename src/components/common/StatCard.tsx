import React from "react";
import { MetricCardData } from "@/types";
import {
  UserSquareIcon,
  ClipboardCheckIcon,
  HourglassIcon,
  HelpSquareIcon,
  ReportIcon,
} from "@/components/icons/MetricIcons";

export default function StatCard({ data }: { data: MetricCardData }) {
  const renderIcon = () => {
    const iconType = data.iconType as string;

    switch (iconType) {
      case "users":
        return <UserSquareIcon className="w-5 h-5 text-primary-lime" />;
      case "anglers": 
        return <ClipboardCheckIcon className="w-5 h-5 text-primary-lime" />;
      case "pending":
        return <HourglassIcon className="w-5 h-5 text-[#ff5252]" />;
      case "reports":
          return <ReportIcon className="w-5 h-5 text-[#ff5252]" />;
      case "support":
        return <HelpSquareIcon className="w-5 h-5 text-primary-lime" />;
    }
  };

  return (
    <div className="relative bg-dark-card border border-primary-lime/30 hover:border-primary-lime/60 transition-all rounded-2xl p-5 shadow-none flex flex-col justify-between h-36 ">
      <h3 className="text-lg font-bold text-white tracking-wide">
        {data.title}
      </h3>
      <div className="flex items-end justify-between mt-auto">
        <span
          className="text-4xl font-extrabold tracking-tight"
          style={{ color: data.valueColor || "#7ac925" }}
        >
          {data.value}
        </span>
        <div className="w-10 h-10 rounded-xl bg-[#082e4a] border border-[#0d456f] flex items-center justify-center">
          {renderIcon()}
        </div>
      </div>
    </div>
  );
}
