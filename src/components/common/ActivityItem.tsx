import React from "react";
import { ActivityData } from "@/types";
import { UserSquareIcon, ClipboardCheckIcon, HelpSquareIcon } from "@/components/icons/MetricIcons";
import { TrendUpIcon, TrendDownIcon } from "@/components/icons/ActionIcons";

export default function ActivityItem({ data }: { data: ActivityData }) {
  const renderIcon = () => {
    switch (data.iconType) {
      case "users":
        return <UserSquareIcon className="w-5 h-5 text-primary-lime" />;
      case "verification":
        return <UserSquareIcon className="w-5 h-5 text-primary-lime" />;
      case "support":
        return <HelpSquareIcon className="w-5 h-5 text-primary-lime" />;
    }
  };

  return (
    <div className="flex items-center justify-between py-3 px-2 border-b border-dark-border/40 last:border-b-0 hover:bg-dark-hover/50 rounded-xl transition-all">
      <div className="flex items-center gap-4">
        <div className="w-11 h-11 rounded-xl bg-[#082e4a] border border-[#0d456f] flex items-center justify-center shrink-0">
          {renderIcon()}
        </div>
        <div>
          <h4 className="text-xs font-semibold text-slate-300">
            {data.title}
          </h4>
          <span className="text-base font-extrabold text-primary-lime">
            {data.count}
          </span>
        </div>
      </div>
      <div className="flex items-center gap-1.5 text-xs font-semibold">
        {data.isFlat ? (
          <span className="text-slate-400">
            {data.comparisonText || "No change from the previous period"}
          </span>
        ) : data.isHigher ? (
          <>
            <TrendUpIcon className="w-4 h-4" />
            <span className="text-[#2ce67a]">
              {data.comparisonText || `${data.percentage} Higher Than Yesterday`}
            </span>
          </>
        ) : (
          <>
            <TrendDownIcon className="w-4 h-4" />
            <span className="text-[#ff5252]">
              {data.comparisonText || `${data.percentage} Lower Than Yesterday`}
            </span>
          </>
        )}
      </div>
    </div>
  );
}
