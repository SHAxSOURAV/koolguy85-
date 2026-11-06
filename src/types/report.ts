export const REPORT_STATUS_FILTERS = ["all", "pending", "resolved", "dismissed"] as const;

export type ReportStatusFilter = (typeof REPORT_STATUS_FILTERS)[number];

/**
 * The list and detail endpoints return the report status title-cased
 * ("Pending"), while the filter/update params take it lowercase ("pending").
 */
export interface ReportedPost {
  id: string;
  post_id?: string | null;
  status: string;
  report_type?: string | null;
  description?: string | null;
  reported_on?: string | null;
  created_at?: string | null;

  post_title?: string | null;
  post_image_url?: string | null;
  is_post_deleted?: boolean;
  is_post_hidden?: boolean;

  post_owner_id?: string | null;
  post_owner_name?: string | null;
  post_owner_username?: string | null;
  post_owner_avatar?: string | null;
  is_owner_blocked?: boolean;

  reporter_id?: string | null;
  reporter_name?: string | null;
  reporter_username?: string | null;
  reporter_avatar?: string | null;
}

export interface ReportedPostDetails {
  report: ReportedPost;
  /** Free-form post payload — the backend owns this shape. */
  post_details?: Record<string, unknown> | null;
  all_reports_on_post_count?: number;
}

export interface ReportListQuery {
  page?: number;
  size?: number;
  offset?: number;
  status?: ReportStatusFilter;
  search?: string;
}

export interface BanPostAuthorPayload {
  reportId: string;
  /** Omit or null for a permanent ban. */
  days?: number | null;
  reason: string;
}

export interface DeleteReportedPostPayload {
  reportId: string;
  reason: string;
}

export interface HideReportedPostPayload {
  reportId: string;
  is_hidden: boolean;
  reason?: string;
}

export interface UpdateReportStatusPayload {
  reportId: string;
  status: "resolved" | "dismissed";
  action_taken: string;
}
