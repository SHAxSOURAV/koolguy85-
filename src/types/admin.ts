/** Shared envelope returned by every paginated admin list endpoint. */
export interface Paginated<T> {
  items: T[];
  total: number;
  page: number;
  size: number;
  offset: number;
  has_more: boolean;
}

/* ------------------------------------------------------------------ *
 * Dashboard
 * ------------------------------------------------------------------ */

export interface DashboardStats {
  total_users: number;
  verified_anglers: number;
  pending_verify: number;
  reported_posts: number;
  help_and_support: number;
}

export const ACTIVITY_PERIODS = [
  "today",
  "yesterday",
  "last_7_days",
  "last_30_days",
  "this_month",
] as const;

export type ActivityPeriod = (typeof ACTIVITY_PERIODS)[number];

export interface ActivityMetric {
  count: number;
  previous_count: number;
  percentage_change: number;
  /** "up" | "down" | "flat" — treated as an open string, the API owns the vocabulary. */
  trend: string;
  comparison_text: string;
}

export interface DashboardActivities {
  period: string;
  users_joined: ActivityMetric;
  new_verifications: ActivityMetric;
  new_help_and_support: ActivityMetric;
}

/* ------------------------------------------------------------------ *
 * Users
 * ------------------------------------------------------------------ */

export const USER_STATUS_FILTERS = ["active", "blocked", "hidden", "unverified"] as const;

export type UserStatusFilter = (typeof USER_STATUS_FILTERS)[number];

export interface AdminUserListItem {
  id: string;
  user_name?: string | null;
  full_name?: string | null;
  username?: string | null;
  email: string;
  profile_picture?: string | null;
  joined_on?: string | null;
  created_at?: string | null;
  status?: string | null;
  is_blocked?: boolean;
  blocked_reason?: string | null;
  is_hidden?: boolean;
  hidden_reason?: string | null;
  is_identity_verified?: boolean;
  is_verified?: boolean;
  is_onboarding_complete?: boolean;
}

export interface AdminUserDetails {
  user_id: string;
  email: string;
  role: string;
  is_verified: boolean;
  is_identity_verified: boolean;
  is_onboarding_complete: boolean;
  is_blocked: boolean;
  blocked_reason?: string | null;
  is_hidden?: boolean;
  hidden_reason?: string | null;
  created_at?: string | null;
  last_active_at?: string | null;
  /** Free-form profile bag — shape is owned by the backend. */
  user_details?: Record<string, unknown> | null;
  verification_info?: Record<string, unknown> | null;
  stats?: Record<string, number> | null;
}

/** Query params shared by /users, /users/hidden, /users/blocked and /dashboard/recent-users. */
export interface UserListQuery {
  page?: number;
  size?: number;
  offset?: number;
  search?: string;
  status_filter?: UserStatusFilter | "";
}

export interface UpdateUserStatusPayload {
  userId: string;
  is_blocked: boolean;
  reason?: string;
}

export interface UpdateUserVisibilityPayload {
  userId: string;
  is_hidden: boolean;
  reason?: string;
}

/* ------------------------------------------------------------------ *
 * Admin profile
 * ------------------------------------------------------------------ */

export interface AdminProfile {
  id: string;
  full_name?: string | null;
  username?: string | null;
  email: string;
  phone_number?: string | null;
  /** Two-letter avatar badge computed by the API. */
  initials?: string | null;
  profile_picture?: string | null;
  role?: string | null;
  created_at?: string | null;
  updated_at?: string | null;
}

export interface UpdateAdminProfilePayload {
  full_name?: string;
  phone_number?: string;
  email?: string;
  /** Optional new avatar — sent as multipart/form-data. */
  file?: File | null;
}

export interface UpdateAdminPasswordPayload {
  current_password: string;
  new_password: string;
  confirm_password: string;
}

export interface UpdateAdminPasswordResponse {
  message: string;
  profile: AdminProfile;
}
