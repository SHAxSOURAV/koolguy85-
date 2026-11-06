import { baseApi } from "@/redux/api/baseApi";
import { cleanParams } from "@/redux/api/queryParams";
import type { Paginated } from "@/types/admin";
import type {
  BanPostAuthorPayload,
  DeleteReportedPostPayload,
  HideReportedPostPayload,
  ReportedPost,
  ReportedPostDetails,
  ReportListQuery,
  UpdateReportStatusPayload,
} from "@/types/report";

/**
 * Every moderation action resolves the report and can change the author's
 * account or the post's visibility, so they all invalidate the same set.
 */
const invalidateAll = (reportId: string) => [
  { type: "ReportedPost" as const, id: reportId },
  { type: "ReportedPost" as const, id: "LIST" },
  { type: "User" as const, id: "LIST" },
  { type: "User" as const, id: "RECENT" },
  { type: "Dashboard" as const, id: "STATS" },
];

export const reportsApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    getReportedPosts: builder.query<Paginated<ReportedPost>, ReportListQuery | void>({
      query: (params) => ({
        url: "/admin/posts/reported",
        params: cleanParams({ page: 1, size: 10, status: "all", ...(params ?? {}) }),
      }),
      providesTags: (result) => [
        { type: "ReportedPost", id: "LIST" },
        ...(result?.items ?? []).map((item) => ({ type: "ReportedPost" as const, id: item.id })),
      ],
    }),

    getReportedPostById: builder.query<ReportedPostDetails, string>({
      query: (reportId) => `/admin/posts/reported/${reportId}`,
      providesTags: (_result, _error, reportId) => [{ type: "ReportedPost", id: reportId }],
    }),

    // The four moderation actions all answer with a bare confirmation string.
    banPostAuthor: builder.mutation<string, BanPostAuthorPayload>({
      query: ({ reportId, days, reason }) => ({
        url: `/admin/posts/reported/${reportId}/ban-user`,
        method: "PATCH",
        // `days: null` is meaningful here — it means a permanent ban.
        body: { days: days ?? null, reason },
      }),
      invalidatesTags: (_r, _e, { reportId }) => invalidateAll(reportId),
    }),

    deleteReportedPost: builder.mutation<string, DeleteReportedPostPayload>({
      query: ({ reportId, reason }) => ({
        url: `/admin/posts/reported/${reportId}/delete-post`,
        method: "PATCH",
        body: { reason },
      }),
      invalidatesTags: (_r, _e, { reportId }) => invalidateAll(reportId),
    }),

    hideReportedPost: builder.mutation<string, HideReportedPostPayload>({
      query: ({ reportId, ...body }) => ({
        url: `/admin/posts/reported/${reportId}/hide-post`,
        method: "PATCH",
        body,
      }),
      invalidatesTags: (_r, _e, { reportId }) => invalidateAll(reportId),
    }),

    updateReportStatus: builder.mutation<string, UpdateReportStatusPayload>({
      query: ({ reportId, ...body }) => ({
        url: `/admin/posts/reported/${reportId}/status`,
        method: "PATCH",
        body,
      }),
      invalidatesTags: (_r, _e, { reportId }) => invalidateAll(reportId),
    }),
  }),
});

export const {
  useGetReportedPostsQuery,
  useGetReportedPostByIdQuery,
  useBanPostAuthorMutation,
  useDeleteReportedPostMutation,
  useHideReportedPostMutation,
  useUpdateReportStatusMutation,
} = reportsApi;
