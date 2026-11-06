import React from "react";
import { formatDateTime } from "@/utils/datetime";

interface TripTimelineCardProps {
  createdAt?: string;
  tripDate?: string;
  completedAt?: string | null;
  status?: string;
}

export default function TripTimelineCard({
  createdAt,
  tripDate,
  completedAt,
  status = "upcoming",
}: TripTimelineCardProps) {
  const isCompleted = status.toLowerCase() === "completed";

  const steps = [
    {
      label: "Trip Created",
      date: createdAt ? formatDateTime(createdAt) : "—",
      active: Boolean(createdAt),
    },
    {
      label: "Trip Date",
      date: tripDate || "—",
      active: Boolean(tripDate),
    },
    {
      label: "Trip Completed",
      date: completedAt ? formatDateTime(completedAt) : isCompleted ? "Completed" : "Pending",
      active: isCompleted,
    },
  ];

  return (
    <div className="bg-dark-card border border-dark-borderLight rounded-2xl p-6 shadow-none h-fit">
      <h3 className="text-sm font-bold text-white mb-4 pb-2 border-b border-dark-border/60">
        Trip Timeline
      </h3>
      <div className="relative pl-6 space-y-6 before:absolute before:left-2 before:top-2 before:bottom-2 before:w-0.5 before:bg-dark-borderLight">
        {steps.map((step, idx) => (
          <div key={idx} className="relative">
            <span
              className={`absolute -left-[23px] top-1 w-3 h-3 rounded-full border-2 ${
                step.active
                  ? "bg-primary-lime border-primary-lime"
                  : "bg-dark-main border-slate-600"
              }`}
            />
            <span className="text-[11px] font-medium text-slate-400 block">
              {step.label}
            </span>
            <span className="text-xs font-semibold text-white">
              {step.date}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}
