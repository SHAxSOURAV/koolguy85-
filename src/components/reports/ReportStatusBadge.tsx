import React from "react";
import { reportStatusLabel } from "@/utils/report";

const TONES: Record<string, string> = {
  resolved: "bg-[#07472c] text-[#2ce67a]",
  dismissed: "bg-[#1e293b] text-[#94a3b8]",
  pending: "bg-[#59420a] text-[#f4b719]",
};

export default function ReportStatusBadge({ status }: { status?: string | null }) {
  const tone = TONES[(status ?? "pending").toLowerCase()] ?? TONES.pending;

  return (
    <span
      className={`inline-flex min-w-[76px] justify-center rounded-full px-3 py-1 text-[11px] font-semibold ${tone}`}
    >
      {reportStatusLabel(status)}
    </span>
  );
}
