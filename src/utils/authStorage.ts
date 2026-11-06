import type { AuthUser } from "@/types/auth";

/**
 * Tokens live in cookies so `src/middleware.ts` (which runs on the server)
 * can read them and guard the dashboard routes.
 */
export const ACCESS_TOKEN_KEY = "accessToken";
export const REFRESH_TOKEN_KEY = "refreshToken";
export const USER_ROLE_KEY = "userRole";
export const USER_KEY = "authUser";

const isBrowser = () => typeof window !== "undefined";

/**
 * Validates whether a role string has admin rights.
 * Allows "Admin", "SuperAdmin", "super_admin", etc. case-insensitively.
 */
export function isAdminRole(role?: string | null): boolean {
  if (!role || typeof role !== "string") return false;
  const normalized = role.trim().toLowerCase();
  return (
    normalized === "admin" ||
    normalized === "superadmin" ||
    normalized === "super_admin"
  );
}

/**
 * Safely extracts the role claim from a JWT without external libraries.
 * Handles base64url decoding in both browser and server/edge environments.
 */
export function decodeJwtRole(token?: string | null): string | null {
  if (!token || typeof token !== "string") return null;
  try {
    const parts = token.split(".");
    if (parts.length < 2) return null;
    let base64 = parts[1].replace(/-/g, "+").replace(/_/g, "/");
    while (base64.length % 4) {
      base64 += "=";
    }
    const decoded =
      typeof atob === "function"
        ? decodeURIComponent(
            Array.prototype.map
              .call(atob(base64), (c: string) => "%" + ("00" + c.charCodeAt(0).toString(16)).slice(-2))
              .join("")
          )
        : Buffer.from(base64, "base64").toString("utf-8");
    const payload = JSON.parse(decoded);
    return payload?.role ?? null;
  } catch {
    return null;
  }
}

export function setCookie(name: string, value: string, maxAgeSeconds = 60 * 60 * 24 * 7) {
  if (!isBrowser()) return;
  const secure = window.location.protocol === "https:" ? "; secure" : "";
  document.cookie = `${name}=${encodeURIComponent(value)}; path=/; max-age=${maxAgeSeconds}; samesite=lax${secure}`;
}

export function getCookie(name: string): string | null {
  if (!isBrowser()) return null;
  const match = document.cookie.match(new RegExp(`(?:^|; )${name}=([^;]*)`));
  return match ? decodeURIComponent(match[1]) : null;
}

export function deleteCookie(name: string) {
  if (!isBrowser()) return;
  document.cookie = `${name}=; path=/; max-age=0; expires=Thu, 01 Jan 1970 00:00:00 GMT; samesite=lax`;
}

export function persistAuth(accessToken: string, refreshToken: string, user?: AuthUser | null) {
  const role = user?.role || decodeJwtRole(accessToken);
  setCookie(ACCESS_TOKEN_KEY, accessToken);
  setCookie(REFRESH_TOKEN_KEY, refreshToken, 60 * 60 * 24 * 30);
  if (role) {
    setCookie(USER_ROLE_KEY, role, 60 * 60 * 24 * 30);
  }
  if (user && isBrowser()) {
    try {
      localStorage.setItem(USER_KEY, JSON.stringify(user));
    } catch {
      /* storage unavailable — non fatal */
    }
  }
}

export function readPersistedUser(): AuthUser | null {
  if (!isBrowser()) return null;
  try {
    const raw = localStorage.getItem(USER_KEY);
    return raw ? (JSON.parse(raw) as AuthUser) : null;
  } catch {
    return null;
  }
}

export function clearAuth() {
  deleteCookie(ACCESS_TOKEN_KEY);
  deleteCookie(REFRESH_TOKEN_KEY);
  deleteCookie(USER_ROLE_KEY);
  // legacy cookie from the old mock login
  deleteCookie("token");
  if (isBrowser()) {
    try {
      localStorage.removeItem(USER_KEY);
    } catch {
      /* ignore */
    }
  }
}

