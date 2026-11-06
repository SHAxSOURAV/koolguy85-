export const AD_STATUS_FILTERS = ["All", "Active", "Scheduled", "Expired", "Paused"] as const;

export type AdStatusFilter = (typeof AD_STATUS_FILTERS)[number];

export interface Advertisement {
  id: string;
  serial_no?: string | null;
  title?: string | null;
  banner_url?: string | null;
  redirect_url: string;
  start_date?: string | null;
  end_date?: string | null;
  /** Pre-formatted range, e.g. "Jul 13, 2025 - Aug 13, 2025". */
  schedule?: string | null;
  status?: string | null;
  is_active?: boolean;
  impressions_count?: number;
  clicks_count?: number;
  created_at?: string | null;
  updated_at?: string | null;
}

export interface AdCreatorAdmin {
  admin_id?: string | null;
  full_name?: string | null;
  email?: string | null;
}

/** One entry of the campaign's recent click history — shape owned by the API. */
export interface AdClickEvent {
  clicked_at?: string | null;
  user_id?: string | null;
  user_name?: string | null;
  ip_address?: string | null;
  [key: string]: unknown;
}

export interface AdvertisementDetails extends Advertisement {
  unique_clicks_count?: number;
  ctr?: number;
  ctr_display?: string;
  days_total?: number;
  days_elapsed?: number;
  days_remaining?: number;
  created_by_admin?: AdCreatorAdmin | null;
  recent_clicks?: AdClickEvent[];
}

export interface AdListQuery {
  page?: number;
  size?: number;
  offset?: number;
  status?: AdStatusFilter;
  search?: string;
}

export interface CreateAdvertisementPayload {
  file: File;
  redirect_url: string;
  /** ISO date-time strings. */
  start_date: string;
  end_date: string;
  title?: string;
}

export interface UpdateAdvertisementPayload {
  adId: string;
  file?: File | null;
  redirect_url?: string;
  start_date?: string;
  end_date?: string;
  title?: string;
  is_active?: boolean;
}

export interface AdSettings {
  ad_feed_interval: number;
  is_ad_enabled: boolean;
  max_ads_per_page?: number | null;
  updated_at?: string | null;
}

export type AdSettingsPayload = {
  ad_feed_interval?: number;
  is_ad_enabled?: boolean;
  max_ads_per_page?: number | null;
};
