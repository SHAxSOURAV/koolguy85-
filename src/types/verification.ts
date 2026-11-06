export const VERIFICATION_STATUSES = [
  "draft",
  "pending_admin_approval",
  "approved",
  "rejected",
] as const;

export type VerificationStatus = (typeof VERIFICATION_STATUSES)[number];

export type VerificationStatusFilter = "all" | VerificationStatus | "hidden";

/** Applicant snapshot the API embeds on every verification record. */
export interface VerificationUserDetails {
  user_id?: string | null;
  full_name?: string | null;
  username?: string | null;
  email?: string | null;
  profile_picture?: string | null;
  city?: string | null;
  state?: string | null;
  is_blocked?: boolean;
}

export interface VerificationRequest {
  id: string;
  user_id?: string | null;
  /** The API documents the four values above, but treat it as open. */
  status: VerificationStatus | string;
  id_type?: string | null;
  id_front_url?: string | null;
  id_back_url?: string | null;
  selfie_url?: string | null;
  is_agree_accurate?: boolean;
  is_hidden?: boolean;
  rejection_reason?: string | null;
  hidden_reason?: string | null;
  created_at?: string | null;
  updated_at?: string | null;
  rejected_at?: string | null;
  files_purged?: boolean;
  files_purged_at?: string | null;
  user_details?: VerificationUserDetails | null;
}

export interface VerificationListQuery {
  page?: number;
  size?: number;
  offset?: number;
  status?: VerificationStatus | "";
  is_hidden?: boolean;
}

export interface RejectVerificationPayload {
  verificationId: string;
  rejection_reason: string;
}

export interface HideVerificationPayload {
  verificationId: string;
  is_hidden: boolean;
  reason?: string;
}

export interface BanVerificationPayload {
  verificationId: string;
  reason: string;
}

export interface SetVerificationStatusPayload {
  verificationId: string;
  status: Extract<VerificationStatus, "approved" | "rejected">;
}

export interface UserVerificationDetailResponse {
  has_verification: boolean;
  user_id: string;
  is_identity_verified: boolean;
  verification?: VerificationRequest | null;
  message?: string | null;
}

