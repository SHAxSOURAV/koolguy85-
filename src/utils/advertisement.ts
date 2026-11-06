/** Tailwind classes per campaign status badge. */
const AD_STATUS_TONES: Record<string, string> = {
  active: "bg-[#062e19] text-[#2ce67a] border border-[#2ce67a]/30",
  scheduled: "bg-[#2a2408] text-[#eab308] border border-[#eab308]/30",
  paused: "bg-[#1e293b] text-[#94a3b8] border border-[#334155]",
  expired: "bg-[#2a0c10] text-[#ef4444] border border-[#ef4444]/30",
};

export function adStatusTone(status?: string | null): string {
  return AD_STATUS_TONES[(status ?? "").toLowerCase()] ?? AD_STATUS_TONES.expired;
}

export function adStatusLabel(status?: string | null): string {
  if (!status) return "Unknown";
  return status.charAt(0).toUpperCase() + status.slice(1).toLowerCase();
}

/**
 * `<input type="date">` gives "YYYY-MM-DD"; the API wants an ISO timestamp.
 * Start of day for the start bound, end of day for the end bound.
 */
export function toIsoStart(date: string): string {
  return date ? `${date}T00:00:00Z` : "";
}

export function toIsoEnd(date: string): string {
  return date ? `${date}T23:59:59Z` : "";
}

/** Inverse: an ISO timestamp back into the value a date input expects. */
export function toDateInputValue(value?: string | null): string {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  return date.toISOString().slice(0, 10);
}

export function formatCount(value?: number | null): string {
  if (value === undefined || value === null) return "0";
  return value.toLocaleString("en-US");
}
