import { baseApi } from "@/redux/api/baseApi";
import { cleanParams } from "@/redux/api/queryParams";
import type {
  AdminGrantSubscriptionPayload,
  AdminRevokeSubscriptionPayload,
  AdminSubscriptionHistoryItem,
  AdminSubscriptionListResponse,
  AdminSubscriptionQuery,
  AdminSubscriptionStats,
  SubscriptionPlansResponse,
} from "@/types/subscription";

const DEFAULT_QUERY: AdminSubscriptionQuery = { page: 1, page_size: 10 };

export const subscriptionApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    getSubscriptionStats: builder.query<AdminSubscriptionStats, void>({
      query: () => "/admin/subscriptions/stats",
      providesTags: [{ type: "Subscription", id: "STATS" }],
    }),

    getSubscriptionUsers: builder.query<AdminSubscriptionListResponse, AdminSubscriptionQuery | void>({
      query: (params) => ({
        url: "/admin/subscriptions/users",
        params: cleanParams({ ...DEFAULT_QUERY, ...(params ?? {}) }),
      }),
      providesTags: (result) => [
        { type: "Subscription", id: "LIST" },
        ...(result?.users ?? []).map((u) => ({ type: "Subscription" as const, id: u.user_id })),
      ],
    }),

    getUserSubscriptionHistory: builder.query<AdminSubscriptionHistoryItem[], string>({
      query: (userId) => `/admin/subscriptions/users/${userId}/history`,
      providesTags: (_result, _error, userId) => [
        { type: "Subscription", id: `HISTORY_${userId}` },
      ],
    }),

    getSubscriptionPlans: builder.query<SubscriptionPlansResponse, void>({
      query: () => "/subscriptions/plans",
      providesTags: [{ type: "Subscription", id: "PLANS" }],
    }),

    grantSubscription: builder.mutation<{ message: string; user_id: string }, AdminGrantSubscriptionPayload>({
      query: (body) => ({
        url: "/admin/subscriptions/grant",
        method: "POST",
        body,
      }),
      invalidatesTags: [
        { type: "Subscription", id: "STATS" },
        { type: "Subscription", id: "LIST" },
        { type: "User", id: "LIST" },
      ],
    }),

    revokeSubscription: builder.mutation<{ message: string; user_id: string }, AdminRevokeSubscriptionPayload>({
      query: (body) => ({
        url: "/admin/subscriptions/revoke",
        method: "POST",
        body,
      }),
      invalidatesTags: [
        { type: "Subscription", id: "STATS" },
        { type: "Subscription", id: "LIST" },
        { type: "User", id: "LIST" },
      ],
    }),
  }),
});

export const {
  useGetSubscriptionStatsQuery,
  useGetSubscriptionUsersQuery,
  useGetUserSubscriptionHistoryQuery,
  useGetSubscriptionPlansQuery,
  useGrantSubscriptionMutation,
  useRevokeSubscriptionMutation,
} = subscriptionApi;
