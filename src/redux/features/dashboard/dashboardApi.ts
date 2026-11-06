import { baseApi } from "@/redux/api/baseApi";
import { cleanParams } from "@/redux/api/queryParams";
import type {
  ActivityPeriod,
  AdminUserListItem,
  DashboardActivities,
  DashboardStats,
  Paginated,
  UserListQuery,
} from "@/types/admin";

export const dashboardApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    getDashboardStats: builder.query<DashboardStats, void>({
      query: () => "/admin/dashboard/stats",
      providesTags: [{ type: "Dashboard", id: "STATS" }],
    }),

    getDashboardActivities: builder.query<DashboardActivities, ActivityPeriod | void>({
      query: (period) => ({
        url: "/admin/dashboard/activities",
        params: { period: period || "today" },
      }),
      providesTags: (_result, _error, period) => [
        { type: "Dashboard", id: `ACTIVITIES-${period || "today"}` },
      ],
    }),

    getRecentUsers: builder.query<Paginated<AdminUserListItem>, UserListQuery | void>({
      query: (params) => ({
        url: "/admin/dashboard/recent-users",
        params: cleanParams({ page: 1, size: 10, ...(params ?? {}) }),
      }),
      providesTags: (result) => [
        { type: "User" as const, id: "RECENT" },
        ...(result?.items ?? []).map((user) => ({ type: "User" as const, id: user.id })),
      ],
    }),
  }),
});

export const {
  useGetDashboardStatsQuery,
  useGetDashboardActivitiesQuery,
  useGetRecentUsersQuery,
} = dashboardApi;
