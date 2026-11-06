import {
  createApi,
  fetchBaseQuery,
  type BaseQueryFn,
  type FetchArgs,
  type FetchBaseQueryError,
} from "@reduxjs/toolkit/query/react";
import type { RootState } from "@/redux/store";
import type { TokenResponse } from "@/types/auth";
import { logout, setCredentials } from "@/redux/features/auth/authSlice";
import { decodeJwtRole, isAdminRole } from "@/utils/authStorage";

/**
 * Upstream origin. Only `next.config.mjs` talks to it directly (server-side);
 * the browser never does — see the proxy note there.
 */
export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/$/, "") || "http://localhost:8000";

/**
 * Same-origin path handled by the rewrite in `next.config.mjs`. Keeping every
 * request on this app's own origin means no mixed-content block on HTTPS
 * deployments and no CORS preflights, in dev and in production alike.
 */
export const API_PROXY_PATH = "/api/proxy/v1";

const rawBaseQuery = fetchBaseQuery({
  baseUrl: API_PROXY_PATH,
  prepareHeaders: (headers, { getState }) => {
    const token = (getState() as RootState).auth.accessToken;
    if (token) headers.set("authorization", `Bearer ${token}`);
    return headers;
  },
});

/**
 * Wraps the base query: on a 401 it tries once to swap the refresh token for a
 * fresh access token, then replays the original request. Concurrent 401s wait
 * on the same refresh instead of firing one refresh each.
 */
let refreshPromise: Promise<TokenResponse | null> | null = null;

export const baseQueryWithReauth: BaseQueryFn<
  string | FetchArgs,
  unknown,
  FetchBaseQueryError
> = async (args, api, extraOptions) => {
  let result = await rawBaseQuery(args, api, extraOptions);

  if (result.error?.status !== 401) return result;

  const state = api.getState() as RootState;
  const refreshToken = state.auth.refreshToken;

  if (!refreshToken) {
    api.dispatch(logout());
    return result;
  }

  if (!refreshPromise) {
    refreshPromise = (async () => {
      const refreshResult = await rawBaseQuery(
        {
          url: "/auth/refresh",
          method: "POST",
          body: { refresh_token: refreshToken },
        },
        api,
        extraOptions
      );
      return (refreshResult.data as TokenResponse | undefined) ?? null;
    })().finally(() => {
      // release on the next tick so parallel callers share this same promise
      setTimeout(() => {
        refreshPromise = null;
      }, 0);
    });
  }

  const tokens = await refreshPromise;

  const role = tokens?.user?.role || decodeJwtRole(tokens?.access_token);
  if (!tokens?.access_token || !isAdminRole(role)) {
    api.dispatch(logout());
    if (typeof window !== "undefined" && !window.location.pathname.startsWith("/login")) {
      window.location.href = "/login";
    }
    return result;
  }

  api.dispatch(setCredentials(tokens));
  result = await rawBaseQuery(args, api, extraOptions);
  return result;
};

export const baseApi = createApi({
  reducerPath: "baseApi",
  baseQuery: baseQueryWithReauth,
  tagTypes: [
    "Auth",
    "Profile",
    "User",
    "Users",
    "Verification",
    "ReportedPost",
    "Post",
    "Trip",
    "Advertisement",
    "Notification",
    "Support",
    "Legal",
    "Dashboard",
    "Subscription",
  ],
  endpoints: () => ({}),
});
