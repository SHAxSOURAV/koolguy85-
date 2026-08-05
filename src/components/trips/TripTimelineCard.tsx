import React from "react";

export default function TripTimelineCard() {
  const steps = [
    { label: "Trip Created", date: "20 Aug 2026", active: true },
    { label: "Registration Opened", date: "20 Aug 2026", active: true },
    { label: "Trip Started", date: "-", active: false },
    { label: "Trip Completed", date: "-", active: false },
  ];

  return (
    <div className="bg-dark-card border border-dark-borderLight rounded-2xl p-6 shadow-none  h-fit">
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
