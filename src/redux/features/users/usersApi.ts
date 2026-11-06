import { baseApi } from "@/redux/api/baseApi";
import { cleanParams } from "@/redux/api/queryParams";
import type {
  AdminUserDetails,
  AdminUserListItem,
  Paginated,
  UpdateUserStatusPayload,
  UpdateUserVisibilityPayload,
  UserListQuery,
} from "@/types/admin";

const DEFAULT_QUERY: UserListQuery = { page: 1, size: 10 };

/** Every list cache entry, so a block/hide refreshes whichever list is on screen. */
const listTags = (result: Paginated<AdminUserListItem> | undefined, listId: string) => [
  { type: "User" as const, id: listId },
  ...(result?.items ?? []).map((user) => ({ type: "User" as const, id: user.id })),
];

export const usersApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    getUsers: builder.query<Paginated<AdminUserListItem>, UserListQuery | void>({
      query: (params) => ({
        url: "/admin/users",
        params: cleanParams({ ...DEFAULT_QUERY, ...(params ?? {}) }),
      }),
      providesTags: (result) => listTags(result, "LIST"),
    }),

    getHiddenUsers: builder.query<Paginated<AdminUserListItem>, UserListQuery | void>({
      query: (params) => ({
        url: "/admin/users/hidden",
        params: cleanParams({ ...DEFAULT_QUERY, ...(params ?? {}) }),
      }),
      providesTags: (result) => listTags(result, "HIDDEN"),
    }),

    getBlockedUsers: builder.query<Paginated<AdminUserListItem>, UserListQuery | void>({
      query: (params) => ({
        url: "/admin/users/blocked",
        params: cleanParams({ ...DEFAULT_QUERY, ...(params ?? {}) }),
      }),
      providesTags: (result) => listTags(result, "BLOCKED"),
    }),

    getUserById: builder.query<AdminUserDetails, string>({
      query: (userId) => `/admin/users/${userId}`,
      providesTags: (_result, _error, userId) => [{ type: "User", id: userId }],
    }),

    // The API answers these two PATCHes with a bare confirmation string.
    updateUserStatus: builder.mutation<string, UpdateUserStatusPayload>({
      query: ({ userId, ...body }) => ({
        url: `/admin/users/${userId}/status`,
        method: "PATCH",
        body,
      }),
      async onQueryStarted({ userId, is_blocked, reason }, { dispatch, queryFulfilled }) {
        // Flip the detail view immediately; roll back if the server disagrees.
        const patch = dispatch(
          usersApi.util.updateQueryData("getUserById", userId, (draft) => {
            draft.is_blocked = is_blocked;
            draft.blocked_reason = is_blocked ? reason ?? draft.blocked_reason : null;
          })
        );
        try {
          await queryFulfilled;
        } catch {
          patch.undo();
        }
      },
      invalidatesTags: (_result, _error, { userId }) => [
        { type: "User", id: userId },
        { type: "User", id: "LIST" },
        { type: "User", id: "BLOCKED" },
        { type: "User", id: "HIDDEN" },
        { type: "User", id: "RECENT" },
        { type: "Dashboard", id: "STATS" },
      ],
    }),

    updateUserVisibility: builder.mutation<string, UpdateUserVisibilityPayload>({
      query: ({ userId, ...body }) => ({
        url: `/admin/users/${userId}/hide`,
        method: "PATCH",
        body,
      }),
      async onQueryStarted({ userId, is_hidden, reason }, { dispatch, queryFulfilled }) {
        const patch = dispatch(
          usersApi.util.updateQueryData("getUserById", userId, (draft) => {
            draft.is_hidden = is_hidden;
            draft.hidden_reason = is_hidden ? reason ?? draft.hidden_reason : null;
          })
        );
        try {
          await queryFulfilled;
        } catch {
          patch.undo();
        }
      },
      invalidatesTags: (_result, _error, { userId }) => [
        { type: "User", id: userId },
        { type: "User", id: "LIST" },
        { type: "User", id: "BLOCKED" },
        { type: "User", id: "HIDDEN" },
        { type: "User", id: "RECENT" },
        { type: "Dashboard", id: "STATS" },
      ],
    }),
  }),
});

export const {
  useGetUsersQuery,
  useGetHiddenUsersQuery,
  useGetBlockedUsersQuery,
  useGetUserByIdQuery,
  useUpdateUserStatusMutation,
  useUpdateUserVisibilityMutation,
} = usersApi;
