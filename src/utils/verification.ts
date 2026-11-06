import type { UserStatus } from "@/types";
import type { VerificationRequest, VerificationUserDetails } from "@/types/verification";

/** Human label for each API status value. */
const STATUS_LABELS: Record<string, string> = {
  draft: "Without Selfie",
  pending_admin_approval: "Pending",
  approved: "Approved",
  rejected: "Rejected",
};

/** Colour key handed to StatusBadge — `draft` and `pending` share the amber look. */
const STATUS_TONES: Record<string, UserStatus> = {
  draft: "Pending",
  pending_admin_approval: "Pending",
  approved: "Approved",
  rejected: "Rejected",
};

export function verificationStatusLabel(status?: string | null): string {
  if (!status) return "Unknown";
  return STATUS_LABELS[status] ?? status.replace(/_/g, " ");
}

export function verificationStatusTone(status?: string | null): UserStatus {
  if (!status) return "Pending";
  return STATUS_TONES[status] ?? "Pending";
}

/** Only a request awaiting review can still be approved or rejected. */
export function isAwaitingReview(status?: string | null): boolean {
  return status === "pending_admin_approval" || status === "draft";
}

export function applicantName(details?: VerificationUserDetails | null): string {
  return (
    details?.full_name?.trim() ||
    details?.username?.replace(/^@/, "").trim() ||
    details?.email?.split("@")[0] ||
    "Unknown applicant"
  );
}

export function applicantAddress(details?: VerificationUserDetails | null): string {
  const parts = [details?.city, details?.state].filter(Boolean);
  return parts.length ? parts.join(", ") : "—";
}

/** Uppercases short document codes (nid, ssn) and title-cases longer ones. */
export function formatIdType(idType?: string | null): string {
  if (!idType) return "—";
  const clean = idType.replace(/_/g, " ").trim();
  if (clean.length <= 4) return clean.toUpperCase();
  return clean.charAt(0).toUpperCase() + clean.slice(1);
}

/** The reason worth surfacing on the detail screen, if any. */
export function verificationNote(request?: VerificationRequest | null): string | null {
  if (!request) return null;
  if (request.status === "rejected" && request.rejection_reason) {
    return `Rejection reason: ${request.rejection_reason}`;
  }
  if (request.is_hidden && request.hidden_reason) {
    return `Hidden reason: ${request.hidden_reason}`;
  }
  return null;
}
