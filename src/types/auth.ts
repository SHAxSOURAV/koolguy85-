export type UserRole = "User" | "Admin" | "SuperAdmin" | string;

export interface AuthUser {
  id: string;
  email: string;
  role: UserRole;
  is_blocked: boolean;
  is_verified: boolean;
  is_identity_verified: boolean;
  is_onboarding_complete: boolean;
  onesignal_id?: string | null;
  created_at?: string;
  updated_at?: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  user: AuthUser;
}

export interface MessageResponse<T = { email: string }> {
  data: T;
  message: string;
}

export interface SigninPayload {
  email: string;
  password: string;
  onesignal_id?: string;
}

export interface RefreshPayload {
  refresh_token: string;
}

export interface ForgotPasswordPayload {
  email: string;
}

export interface ResetPasswordPayload {
  email: string;
  otp: string;
  new_password: string;
  confirm_new_password: string;
}

export interface ChangePasswordPayload {
  old_password: string;
  new_password: string;
  confirm_new_password: string;
}

/** FastAPI 422 validation error shape */
export interface ValidationErrorItem {
  loc: (string | number)[];
  msg: string;
  type: string;
  input?: unknown;
  ctx?: Record<string, unknown>;
}

export interface ApiErrorBody {
  detail?: string | ValidationErrorItem[];
  message?: string;
}
