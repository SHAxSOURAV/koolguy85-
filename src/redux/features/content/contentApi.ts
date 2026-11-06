import { baseApi } from "@/redux/api/baseApi";
import { cleanParams } from "@/redux/api/queryParams";
import type {
  ContentDetailResponse,
  UserContentQuery,
  UserContentResponse,
  UserPostItem,
  UserTripItem,
} from "@/types/content";

export const contentApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    getUserContent: builder.query<
      UserContentResponse<UserPostItem | UserTripItem>,
      UserContentQuery
    >({
      query: ({ userId, type, page = 1, size = 10, offset }) => ({
        url: `/admin/users/${userId}/content`,
        params: cleanParams({ type, page, size, offset }),
      }),
      providesTags: (result, _error, { userId, type }) => [
        { type: type === "post" ? "Post" : "Trip", id: `${userId}-${type}` },
        ...(result?.items ?? []).map((item) => ({
          type: type === "post" ? ("Post" as const) : ("Trip" as const),
          id: (item as any).id || (item as any).post_id || (item as any).trip_id,
        })),
      ],
    }),

    getUserPosts: builder.query<
      UserContentResponse<UserPostItem>,
      { userId: string; page?: number; size?: number }
    >({
      query: ({ userId, page = 1, size = 10 }) => ({
        url: `/admin/users/${userId}/content`,
        params: cleanParams({ type: "post", page, size }),
      }),
      providesTags: (result, _error, { userId }) => [
        { type: "Post", id: `LIST-${userId}` },
        ...(result?.items ?? []).map((p) => ({ type: "Post" as const, id: p.id || p.post_id })),
      ],
    }),

    getUserTrips: builder.query<
      UserContentResponse<UserTripItem>,
      { userId: string; page?: number; size?: number }
    >({
      query: ({ userId, page = 1, size = 10 }) => ({
        url: `/admin/users/${userId}/content`,
        params: cleanParams({ type: "trip", page, size }),
      }),
      providesTags: (result, _error, { userId }) => [
        { type: "Trip", id: `LIST-${userId}` },
        ...(result?.items ?? []).map((t) => ({ type: "Trip" as const, id: t.id || t.trip_id })),
      ],
    }),

    getContentDetail: builder.query<ContentDetailResponse, string>({
      query: (itemId) => `/admin/content/${itemId}`,
      providesTags: (_result, _error, itemId) => [
        { type: "Post", id: itemId },
        { type: "Trip", id: itemId },
      ],
    }),
  }),
});

export const {
  useGetUserContentQuery,
  useGetUserPostsQuery,
  useGetUserTripsQuery,
  useGetContentDetailQuery,
} = contentApi;
