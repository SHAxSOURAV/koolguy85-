import type { Paginated } from "@/types/admin";

/** Applicant/actor snapshot embedded on notifications that concern a user. */
export interface NotificationUserDetails {
  user_id?: string | null;
  full_name?: string | null;
  username?: string | null;
  profile_picture?: string | null;
  city?: string | null;
  state?: string | null;
  experience_label?: string | null;
}

export interface AdminNotification {
  id: string;
  title: string;
  message: string;
  /** e.g. USER_ONBOARDED, VERIFICATION_SUBMITTED, POST_REPORTED */
  type?: string | null;
  is_read: boolean;
  read_at?: string | null;
  user_id?: string | null;
  data?: Record<string, unknown> | null;
  deep_link?: string | null;
  user_details?: NotificationUserDetails | null;
  created_at?: string | null;
  updated_at?: string | null;
}

/** The list endpoint adds `unread_count` on top of the standard envelope. */
export type PaginatedNotifications = Paginated<AdminNotification> & {
  unread_count: number;
};

export interface NotificationListQuery {
  page?: number;
  size?: number;
  offset?: number;
  is_read?: boolean;
  type?: string;
}
