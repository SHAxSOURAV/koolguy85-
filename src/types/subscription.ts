export type SubscriptionStatusType =
  | "all"
  | "active"
  | "trial"
  | "cancelled"
  | "expired"
  | "refunded"
  | "none"
  | "lifetime";

export interface AdminSubscriptionUserItem {
  user_id: string;
  email: string;
  full_name?: string | null;
  username?: string | null;
  profile_picture?: string | null;
  role: string;
  is_subscription_active: boolean;
  subscription_status: string;
  subscription_tier?: string | null;
  subscription_period_type?: string | null;
  subscription_product_id?: string | null;
  subscription_expires_at?: string | null;
  is_sandbox: boolean;
  registered_at: string;
  updated_at: string;
}

export interface AdminSubscriptionListResponse {
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  users: AdminSubscriptionUserItem[];
}

export interface AdminSubscriptionStats {
  total_users: number;
  active_subscriptions: number;
  active_trials: number;
  expired_subscriptions: number;
  refunded_subscriptions: number;
  unsubscribed_users: number;
  conversion_rate_percentage: number;
}

export interface AdminSubscriptionHistoryItem {
  id: string;
  user_id: string;
  source: string;
  previous_status?: string | null;
  new_status: string;
  is_active: boolean;
  tier?: string | null;
  period_type?: string | null;
  expires_at?: string | null;
  reason?: string | null;
  created_at: string;
}

export interface AdminSubscriptionQuery {
  page?: number;
  page_size?: number;
  status?: string;
  search?: string;
}

export interface AdminGrantSubscriptionPayload {
  user_id?: string;
  user_ids?: string[];
  days?: number;
  is_lifetime?: boolean;
  tier?: string;
  reason?: string;
}

export interface AdminRevokeSubscriptionPayload {
  user_id: string;
  reason?: string;
}

export interface SubscriptionPlanItem {
  id: string;
  name: string;
  price: number;
  price_formatted: string;
  currency: string;
  billing_period: string;
  trial_days: number;
  trial_description: string;
  savings_badge?: string | null;
  is_popular: boolean;
}

export interface SubscriptionPlansResponse {
  entitlement_id: string;
  trial_period_days: number;
  trial_policy_note: string;
  plans: SubscriptionPlanItem[];
}
