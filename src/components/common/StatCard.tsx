import React from "react";
import Link from "next/link";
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
        return <UserSquareIcon className="w-5 h-5 text-primary-lime group-hover:scale-110 transition-transform" />;
      case "anglers": 
        return <ClipboardCheckIcon className="w-5 h-5 text-primary-lime group-hover:scale-110 transition-transform" />;
      case "pending":
        return <HourglassIcon className="w-5 h-5 text-[#ff5252] group-hover:scale-110 transition-transform" />;
      case "reports":
        return <ReportIcon className="w-5 h-5 text-[#ff5252] group-hover:scale-110 transition-transform" />;
      case "support":
        return <HelpSquareIcon className="w-5 h-5 text-primary-lime group-hover:scale-110 transition-transform" />;
    }
  };

  const cardInner = (
    <div
      className={`relative bg-dark-card border border-primary-lime/30 transition-all duration-200 rounded-2xl p-5 shadow-none flex flex-col justify-between h-36 ${
        data.href
          ? "cursor-pointer group-hover:border-primary-lime group-hover:shadow-lg group-hover:shadow-primary-lime/10 group-hover:-translate-y-0.5 active:scale-[0.98]"
          : "hover:border-primary-lime/60"
      }`}
    >
      <h3 className="text-lg font-bold text-white tracking-wide group-hover:text-primary-lime transition-colors">
        {data.title}
      </h3>
      <div className="flex items-end justify-between mt-auto">
        <span
          className="text-4xl font-extrabold tracking-tight"
          style={{ color: data.valueColor || "#7ac925" }}
        >
          {data.value}
        </span>
        <div className="w-10 h-10 rounded-xl bg-[#082e4a] border border-[#0d456f] group-hover:border-primary-lime/50 flex items-center justify-center transition-colors">
          {renderIcon()}
        </div>
      </div>
    </div>
  );

  if (data.href) {
    return (
      <Link
        href={data.href}
        className="group block rounded-2xl focus:outline-none focus-visible:ring-2 focus-visible:ring-primary-lime"
      >
        {cardInner}
      </Link>
    );
  }

  return cardInner;
}
