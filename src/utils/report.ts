/** The API returns "Pending"/"Resolved"/"Dismissed"; params take them lowercase. */
export function reportStatusLabel(status?: string | null): string {
  if (!status) return "Pending";
  const lower = status.toLowerCase();
  return lower.charAt(0).toUpperCase() + lower.slice(1);
}

export function isReportPending(status?: string | null): boolean {
  return (status ?? "pending").toLowerCase() === "pending";
}

/** Compact summary of what has already been done to the post/author. */
export function moderationSummary(report: {
  is_post_deleted?: boolean;
  is_post_hidden?: boolean;
  is_owner_blocked?: boolean;
}): string[] {
  const notes: string[] = [];
  if (report.is_post_deleted) notes.push("Post deleted");
  if (report.is_post_hidden) notes.push("Post hidden");
  if (report.is_owner_blocked) notes.push("Author blocked");
  return notes;
}
