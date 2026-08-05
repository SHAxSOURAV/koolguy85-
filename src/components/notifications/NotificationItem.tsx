import React from "react";
import { AppNotification } from "@/types";
import { NotifyIcon } from "@/components/icons/ActionIcons";

export default function NotificationItem({
  notification,
}: {
  notification: AppNotification;
}) {
  return (
    <div className="bg-dark-card border border-primary-lime/40 hover:border-primary-lime/70 transition-all rounded-2xl p-5 shadow-none flex items-start justify-between gap-4 ">
      <div className="flex items-start gap-4">
        <div className="w-12 h-12 rounded-xl bg-[#082e4a] border border-[#7ac925]/30 flex items-center justify-center shrink-0 mt-0.5">
          <NotifyIcon className="w-5 h-5 text-primary-lime" size={20} />
        </div>
        <div>
          <h4 className="text-base font-bold text-white tracking-wide">
            {notification.title}
          </h4>
          <p className="text-xs text-slate-300 mt-1 leading-relaxed">
            {notification.description}
          </p>
        </div>
      </div>
      <span className="text-[11px] font-semibold text-slate-400 whitespace-nowrap shrink-0">
        {notification.timeAgo}
      </span>
    </div>
  );
}
