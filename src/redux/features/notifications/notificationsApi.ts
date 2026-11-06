import { baseApi } from "@/redux/api/baseApi";
import { cleanParams } from "@/redux/api/queryParams";
import type { MessageResponse } from "@/types/auth";
import type {
  AdminNotification,
  NotificationListQuery,
  PaginatedNotifications,
} from "@/types/notification";

const LIST_TAG = { type: "Notification" as const, id: "LIST" };

export const notificationsApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    getNotifications: builder.query<PaginatedNotifications, NotificationListQuery | void>({
      query: (params) => ({
        url: "/admin/notifications",
        params: cleanParams({ page: 1, size: 10, ...(params ?? {}) }),
      }),
      providesTags: (result) => [
        LIST_TAG,
        ...(result?.items ?? []).map((item) => ({ type: "Notification" as const, id: item.id })),
      ],
    }),

    /**
     * Reading the detail marks it read server-side, so this query has a side
     * effect: refresh the list (and its unread_count) once it resolves.
     */
    getNotificationById: builder.query<AdminNotification, string>({
      query: (notificationId) => `/admin/notifications/${notificationId}`,
      providesTags: (_result, _error, notificationId) => [
        { type: "Notification", id: notificationId },
      ],
      async onQueryStarted(_id, { dispatch, queryFulfilled }) {
        try {
          await queryFulfilled;
          dispatch(baseApi.util.invalidateTags([LIST_TAG]));
        } catch {
          /* surfaced to the caller */
        }
      },
    }),

    markNotificationRead: builder.mutation<AdminNotification, string>({
      query: (notificationId) => ({
        url: `/admin/notifications/${notificationId}/read`,
        method: "PATCH",
      }),
      invalidatesTags: (_r, _e, notificationId) => [
        LIST_TAG,
        { type: "Notification", id: notificationId },
      ],
    }),

    markAllNotificationsRead: builder.mutation<MessageResponse, void>({
      query: () => ({
        url: "/admin/notifications/read-all",
        method: "PATCH",
      }),
      invalidatesTags: [LIST_TAG],
    }),

    deleteNotification: builder.mutation<MessageResponse, string>({
      query: (notificationId) => ({
        url: `/admin/notifications/${notificationId}`,
        method: "DELETE",
      }),
      invalidatesTags: (_r, _e, notificationId) => [
        LIST_TAG,
        { type: "Notification", id: notificationId },
      ],
    }),
  }),
});

export const {
  useGetNotificationsQuery,
  useGetNotificationByIdQuery,
  useLazyGetNotificationByIdQuery,
  useMarkNotificationReadMutation,
  useMarkAllNotificationsReadMutation,
  useDeleteNotificationMutation,
} = notificationsApi;
