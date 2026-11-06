import { baseApi } from "@/redux/api/baseApi";
import { cleanParams } from "@/redux/api/queryParams";
import type { Paginated } from "@/types/admin";
import type {
  BanVerificationPayload,
  HideVerificationPayload,
  RejectVerificationPayload,
  SetVerificationStatusPayload,
  UserVerificationDetailResponse,
  VerificationListQuery,
  VerificationRequest,
} from "@/types/verification";

/**
 * Every mutation here answers with the full updated record, so each one writes
 * that record straight into the detail cache and then invalidates the lists.
 */
const invalidateAll = (verificationId: string) => [
  { type: "Verification" as const, id: verificationId },
  { type: "Verification" as const, id: "LIST" },
  { type: "Verification" as const, id: "HIDDEN" },
  // Approving/rejecting flips is_identity_verified on the user record.
  { type: "User" as const, id: "LIST" },
  { type: "User" as const, id: "RECENT" },
  { type: "Dashboard" as const, id: "STATS" },
];

const listTags = (result: Paginated<VerificationRequest> | undefined, listId: string) => [
  { type: "Verification" as const, id: listId },
  ...(result?.items ?? []).map((item) => ({ type: "Verification" as const, id: item.id })),
];

export const verificationsApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    getVerifications: builder.query<Paginated<VerificationRequest>, VerificationListQuery | void>({
      query: (params) => ({
        url: "/admin/verifications",
        params: cleanParams({ page: 1, size: 10, is_hidden: false, ...(params ?? {}) }),
      }),
      providesTags: (result) => listTags(result, "LIST"),
    }),

    getHiddenVerifications: builder.query<Paginated<VerificationRequest>, VerificationListQuery | void>({
      query: (params) => ({
        url: "/admin/verifications/hidden",
        params: cleanParams({ page: 1, size: 10, ...(params ?? {}) }),
      }),
      providesTags: (result) => listTags(result, "HIDDEN"),
    }),

    getVerificationById: builder.query<VerificationRequest, string>({
      query: (verificationId) => `/admin/verifications/${verificationId}`,
      providesTags: (_result, _error, verificationId) => [
        { type: "Verification", id: verificationId },
      ],
    }),

    getUserVerification: builder.query<UserVerificationDetailResponse, string>({
      query: (userId) => `/admin/users/${userId}/verification`,
      providesTags: (_result, _error, userId) => [
        { type: "Verification", id: `USER_${userId}` },
        { type: "User", id: userId },
      ],
    }),

    approveVerification: builder.mutation<VerificationRequest, string>({
      query: (verificationId) => ({
        url: `/admin/verifications/${verificationId}/approve`,
        method: "PATCH",
      }),
      async onQueryStarted(verificationId, { dispatch, queryFulfilled }) {
        try {
          const { data } = await queryFulfilled;
          dispatch(
            verificationsApi.util.updateQueryData("getVerificationById", verificationId, () => data)
          );
        } catch {
          /* surfaced to the caller */
        }
      },
      invalidatesTags: (_r, _e, verificationId) => invalidateAll(verificationId),
    }),

    rejectVerification: builder.mutation<VerificationRequest, RejectVerificationPayload>({
      query: ({ verificationId, ...body }) => ({
        url: `/admin/verifications/${verificationId}/reject`,
        method: "PATCH",
        body,
      }),
      async onQueryStarted({ verificationId }, { dispatch, queryFulfilled }) {
        try {
          const { data } = await queryFulfilled;
          dispatch(
            verificationsApi.util.updateQueryData("getVerificationById", verificationId, () => data)
          );
        } catch {
          /* surfaced to the caller */
        }
      },
      invalidatesTags: (_r, _e, { verificationId }) => invalidateAll(verificationId),
    }),

    /** Combined approve/reject endpoint — kept for callers that only have a status. */
    setVerificationStatus: builder.mutation<VerificationRequest, SetVerificationStatusPayload>({
      query: ({ verificationId, status }) => ({
        url: `/admin/verifications/${verificationId}/status`,
        method: "PATCH",
        body: { status },
      }),
      invalidatesTags: (_r, _e, { verificationId }) => invalidateAll(verificationId),
    }),

    hideVerification: builder.mutation<VerificationRequest, HideVerificationPayload>({
      query: ({ verificationId, ...body }) => ({
        url: `/admin/verifications/${verificationId}/hide`,
        method: "PATCH",
        body,
      }),
      async onQueryStarted({ verificationId }, { dispatch, queryFulfilled }) {
        try {
          const { data } = await queryFulfilled;
          dispatch(
            verificationsApi.util.updateQueryData("getVerificationById", verificationId, () => data)
          );
        } catch {
          /* surfaced to the caller */
        }
      },
      invalidatesTags: (_r, _e, { verificationId }) => invalidateAll(verificationId),
    }),

    banVerificationApplicant: builder.mutation<VerificationRequest, BanVerificationPayload>({
      query: ({ verificationId, ...body }) => ({
        url: `/admin/verifications/${verificationId}/ban`,
        method: "PATCH",
        body,
      }),
      async onQueryStarted({ verificationId }, { dispatch, queryFulfilled }) {
        try {
          const { data } = await queryFulfilled;
          dispatch(
            verificationsApi.util.updateQueryData("getVerificationById", verificationId, () => data)
          );
        } catch {
          /* surfaced to the caller */
        }
      },
      invalidatesTags: (_r, _e, { verificationId }) => invalidateAll(verificationId),
    }),

    deleteVerificationDocuments: builder.mutation<VerificationRequest, string>({
      query: (verificationId) => ({
        url: `/admin/verifications/${verificationId}/id-documents`,
        method: "DELETE",
      }),
      async onQueryStarted(verificationId, { dispatch, queryFulfilled }) {
        try {
          const { data } = await queryFulfilled;
          dispatch(
            verificationsApi.util.updateQueryData("getVerificationById", verificationId, () => data)
          );
        } catch {
          /* surfaced to the caller */
        }
      },
      invalidatesTags: (_r, _e, verificationId) => invalidateAll(verificationId),
    }),
  }),
});

export const {
  useGetVerificationsQuery,
  useGetHiddenVerificationsQuery,
  useGetVerificationByIdQuery,
  useGetUserVerificationQuery,
  useApproveVerificationMutation,
  useRejectVerificationMutation,
  useSetVerificationStatusMutation,
  useHideVerificationMutation,
  useBanVerificationApplicantMutation,
  useDeleteVerificationDocumentsMutation,
} = verificationsApi;
