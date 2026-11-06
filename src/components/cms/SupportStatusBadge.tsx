import React from "react";

/** Open/resolved pills, matching the palette the tickets table already used. */
export default function SupportStatusBadge({ status }: { status: string }) {
  const isResolved = status?.toLowerCase() === "resolved";

  return (
    <span
      className={`px-3 py-1 rounded-full text-xs font-semibold inline-block ${
        isResolved
          ? "bg-[#062e19] text-[#2ce67a] border border-[#2ce67a]/30"
          : "bg-[#2a2408] text-[#eab308] border border-[#eab308]/30"
      }`}
    >
      {isResolved ? "Resolved" : "Open"}
    </span>
  );
}
